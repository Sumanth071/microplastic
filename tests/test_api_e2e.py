"""End-to-end backend API & ML pipeline test suite.

Tests authentication, 5-role RBAC enforcement, full CRUD persistence, image upload,
honest Live Mode behavior (MODEL NOT CONFIGURED), Quick Demo Mode separation,
real ReportLab PDF & CSV exports, analytics APIs, and ground-truth evaluator logic.
"""
import io
import sys
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402
from app.ml.evaluation.evaluator import evaluate_detection, evaluate_segmentation  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _login(client: TestClient, email: str, password: str) -> dict:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}: {res.text}"
    data = res.json()
    return {"Authorization": f"Bearer {data['access_token']}"}, data["user"]


def test_health_and_root(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_auth_login_invalid_and_me(client: TestClient):
    bad = client.post("/api/auth/login", json={"email": "admin@microplastic.lab", "password": "wrong"})
    assert bad.status_code == 401

    unauth = client.get("/api/auth/me")
    assert unauth.status_code == 401

    headers, user = _login(client, "admin@microplastic.lab", "AdminLab@2026!")
    assert user["role"] == "SUPER_ADMIN"
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "admin@microplastic.lab"


def test_rbac_all_five_roles(client: TestClient):
    admin_h, _ = _login(client, "admin@microplastic.lab", "AdminLab@2026!")
    lab_h, _ = _login(client, "labadmin@microplastic.lab", "LabAdmin@2026!")
    res_h, _ = _login(client, "researcher@microplastic.lab", "Research@2026!")
    tech_h, _ = _login(client, "technician@microplastic.lab", "TechLab@2026!")
    view_h, _ = _login(client, "viewer@microplastic.lab", "Viewer@2026!")

    # Viewer cannot create projects or read audit logs
    assert client.post("/api/projects", headers=view_h, json={"title": "Blocked"}).status_code == 403
    assert client.get("/api/audit-logs", headers=view_h).status_code == 403
    assert client.get("/api/projects", headers=view_h).status_code == 200

    # Technician can read samples/projects, cannot create projects or delete samples
    assert client.post("/api/projects", headers=tech_h, json={"title": "Blocked Tech"}).status_code == 403
    assert client.get("/api/samples", headers=tech_h).status_code == 200

    # Researcher cannot manage users or view audit logs
    assert client.get("/api/users", headers=res_h).status_code == 403
    assert client.get("/api/audit-logs", headers=res_h).status_code == 403

    # Lab Admin can read users, cannot view system audit logs
    assert client.get("/api/users", headers=lab_h).status_code == 200
    assert client.get("/api/audit-logs", headers=lab_h).status_code == 403

    # Super Admin has full access including audit logs
    assert client.get("/api/audit-logs", headers=admin_h).status_code == 200


def test_full_crud_projects_samples_images_and_live_mode_honesty(client: TestClient):
    admin_h, _ = _login(client, "admin@microplastic.lab", "AdminLab@2026!")

    # Create Project
    p_res = client.post(
        "/api/projects",
        headers=admin_h,
        json={"title": "Pytest Microplastic Survey", "water_body_type": "Freshwater", "study_area": "Test Basin"},
    )
    assert p_res.status_code == 201
    proj_id = p_res.json()["id"]

    # Update Project
    u_res = client.put(f"/api/projects/{proj_id}", headers=admin_h, json={"title": "Pytest Survey Updated"})
    assert u_res.status_code == 200
    assert u_res.json()["title"] == "Pytest Survey Updated"

    # Create Sample
    s_res = client.post(
        "/api/samples",
        headers=admin_h,
        json={"name": "Test Sample Alpha", "project_id": proj_id, "source_type": "Freshwater"},
    )
    assert s_res.status_code == 201
    samp_id = s_res.json()["id"]

    # Upload a real PNG microscopic image containing a bead, a fragment, and a thin fibre
    buf = io.BytesIO()
    arr = np.full((320, 420, 3), 232, dtype=np.uint8)
    import cv2
    cv2.circle(arr, (95, 110), 26, (180, 60, 60), -1)                 # Sphere candidate
    cv2.line(arr, (200, 70), (355, 115), (40, 120, 160), 6)           # Fibre candidate
    poly = np.array([[150, 200], [230, 190], [260, 260], [180, 285]], dtype=np.int32)
    cv2.fillPoly(arr, [poly], (60, 70, 140))                          # Fragment candidate
    Image.fromarray(arr).save(buf, format="PNG")
    buf.seek(0)
    up_res = client.post(
        "/api/images/upload",
        headers=admin_h,
        data={"sample_id": str(samp_id), "magnification": "40x", "scale_um_per_px": "1.25"},
        files=[("files", ("test_capture.png", buf, "image/png"))],
    )
    assert up_res.status_code == 201
    img_id = up_res.json()["items"][0]["id"]

    # Retrieve uploaded image bytes
    img_file = client.get(f"/api/images/{img_id}/file")
    assert img_file.status_code == 200
    assert img_file.content.startswith(b"\x89PNG")

    # LIVE TRAINED MODE HONESTY: engine='trained' without trained weights MUST return model_not_configured!
    det_res = client.post(
        "/api/analysis/detect",
        headers=admin_h,
        json={"image_id": img_id, "conf_threshold": 0.25, "iou_threshold": 0.45, "engine": "trained", "run_inline": True},
    )
    assert det_res.status_code == 202
    assert det_res.json()["status"] == "model_not_configured"
    assert det_res.json()["total_particles"] == 0
    assert "MODEL NOT CONFIGURED" in (det_res.json()["error_message"] or "")

    seg_res = client.post(
        "/api/analysis/segment",
        headers=admin_h,
        json={"image_id": img_id, "engine": "trained", "run_inline": True},
    )
    assert seg_res.status_code == 202
    assert seg_res.json()["status"] == "model_not_configured"

    # CLASSICAL CV ENGINE (Auto / OpenCV): genuinely processes the real uploaded image!
    comb_res = client.post(
        "/api/analysis/combined",
        headers=admin_h,
        json={"image_id": img_id, "conf_threshold": 0.25, "iou_threshold": 0.45, "engine": "auto", "run_inline": True},
    )
    assert comb_res.status_code == 202
    comb = comb_res.json()
    assert comb["status"] == "completed"
    assert comb["total_particles"] >= 2
    assert comb["detection"]["weights_path"] == "builtin:opencv-morphometrics"
    assert comb["segmentation"]["total_foreground_pixels"] > 0
    assert client.get(f"/api/analysis/{comb['id']}/file/detection").content.startswith(b"\x89PNG")
    assert client.get(f"/api/analysis/{comb['id']}/file/mask").content.startswith(b"\x89PNG")
    assert client.get(f"/api/analysis/{comb['id']}/file/combined").content.startswith(b"\x89PNG")

    # Cleanup
    assert client.delete(f"/api/analysis/{comb['id']}", headers=admin_h).status_code == 200
    assert client.delete(f"/api/images/{img_id}", headers=admin_h).status_code == 200
    assert client.delete(f"/api/samples/{samp_id}", headers=admin_h).status_code == 200
    assert client.delete(f"/api/projects/{proj_id}", headers=admin_h).status_code == 200


def test_quick_demo_mode_and_pdf_csv_reports(client: TestClient):
    res_h, _ = _login(client, "researcher@microplastic.lab", "Research@2026!")

    # Verify >= 10 demo datasets exist and are labeled DEMO DATA
    ds_res = client.get("/api/demo/samples", headers=res_h)
    assert ds_res.status_code == 200
    samples = ds_res.json()["items"]
    assert len(samples) >= 10
    assert all(s["source_label"] == "DEMO DATA" for s in samples)

    # Verify demo asset image is served
    asset = client.get(f"/api/demo/datasets/{samples[0]['id']}/asset/original")
    assert asset.status_code == 200
    assert asset.content.startswith(b"\x89PNG")

    # Run Quick Demo Analysis
    run_res = client.post("/api/demo/run", headers=res_h, json={"demo_dataset_id": samples[0]["id"]})
    assert run_res.status_code == 201
    demo_run = run_res.json()
    assert demo_run["data_label"] == "DEMO DATA"
    assert demo_run["total_particles"] > 0

    # Generate PDF report from Demo Result
    pdf_res = client.post(
        "/api/reports/generate",
        headers=res_h,
        json={
            "title": "Pytest Demo Scientific Report",
            "report_type": "pdf",
            "data_mode": "demo",
            "demo_result_id": demo_run["id"],
        },
    )
    assert pdf_res.status_code == 201
    pdf_id = pdf_res.json()["id"]
    dl_pdf = client.get(f"/api/reports/{pdf_id}/download")
    assert dl_pdf.status_code == 200
    assert dl_pdf.content.startswith(b"%PDF-")

    # Generate CSV export from Demo Result
    csv_res = client.post(
        "/api/reports/generate",
        headers=res_h,
        json={
            "title": "Pytest Demo CSV Export",
            "report_type": "csv",
            "data_mode": "demo",
            "demo_result_id": demo_run["id"],
        },
    )
    assert csv_res.status_code == 201
    dl_csv = client.get(f"/api/reports/{csv_res.json()['id']}/download")
    assert dl_csv.status_code == 200
    assert b"DEMO DATA" in dl_csv.content


def test_analytics_and_honest_evaluation(client: TestClient):
    admin_h, _ = _login(client, "admin@microplastic.lab", "AdminLab@2026!")

    dash_live = client.get("/api/analytics/dashboard?mode=live", headers=admin_h)
    assert dash_live.status_code == 200
    assert dash_live.json()["data_label"] == "LIVE AI ANALYSIS"
    assert dash_live.json()["charts"]["segmentation_accuracy"]["evaluation_status"] == "NOT_EVALUATED"

    dash_demo = client.get("/api/analytics/dashboard?mode=demo", headers=admin_h)
    assert dash_demo.status_code == 200
    assert dash_demo.json()["data_label"] == "DEMO DATA"
    assert dash_demo.json()["kpis"]["total_detected_particles"] > 0

    # Unit tests for real evaluator math
    assert evaluate_detection(None, [])["evaluation_status"] == "NOT_EVALUATED"
    ev_det = evaluate_detection(
        [{"class_name": "Sphere", "x1": 10, "y1": 10, "x2": 50, "y2": 50}],
        [{"class_name": "Sphere", "confidence": 0.92, "x1": 12, "y1": 11, "x2": 49, "y2": 50}],
    )
    assert ev_det["evaluation_status"] == "EVALUATED"
    assert ev_det["precision"] == 1.0
    assert ev_det["recall"] == 1.0
    assert ev_det["f1_score"] == 1.0

    gt_mask = np.zeros((64, 64), dtype=np.uint8)
    gt_mask[10:30, 10:30] = 1
    pr_mask = np.zeros((64, 64), dtype=np.uint8)
    pr_mask[10:30, 12:32] = 1
    ev_seg = evaluate_segmentation(gt_mask, pr_mask)
    assert ev_seg["evaluation_status"] == "EVALUATED"
    assert 0.8 <= ev_seg["miou"] <= 0.85
    assert evaluate_segmentation(None, pr_mask)["evaluation_status"] == "NOT_EVALUATED"
