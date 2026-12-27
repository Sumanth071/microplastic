"""Idempotent database seed service for roles, permissions, labs, demo users,
model configurations, initial research projects/samples, and Quick Demo assets.
"""
from datetime import date
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.constants import (
    ALL_ROLES,
    PERMISSIONS,
    ROLE_LAB_ADMIN,
    ROLE_LAB_TECHNICIAN,
    ROLE_PERMISSION_MAP,
    ROLE_RESEARCHER,
    ROLE_SUPER_ADMIN,
    ROLE_VIEWER,
)
from app.core.security import hash_password
from app.models.analysis import ModelConfiguration
from app.models.auth import Laboratory, Permission, Role, User
from app.models.research import ResearchProject, Sample
from app.models.system import AuditLog, DemoDataset, DemoResult
from app.services.demo_service import execute_demo_analysis, seed_demo_datasets

ROLE_META = {
    ROLE_SUPER_ADMIN: ("Super Admin", "Full system administration, model configuration, audit logs, and user governance."),
    ROLE_LAB_ADMIN: ("Laboratory Admin", "Manage laboratory users, projects, samples, analyses, and scientific reports."),
    ROLE_RESEARCHER: ("Researcher", "Create projects, upload images, run detection/segmentation, compare samples, and export reports."),
    ROLE_LAB_TECHNICIAN: ("Lab Technician", "Register samples, upload microscopic images, and execute analysis workflows."),
    ROLE_VIEWER: ("Viewer", "Read-only access to assigned projects, analysis results, analytics, and reports."),
}


def seed_database(db: Session) -> None:
    # 1. Permissions
    existing_perms = {p.code: p for p in db.query(Permission).all()}
    for code, desc in PERMISSIONS:
        if code not in existing_perms:
            p = Permission(code=code, description=desc)
            db.add(p)
            db.flush()
            existing_perms[code] = p

    # 2. Roles & Role-Permissions
    existing_roles = {r.name: r for r in db.query(Role).all()}
    for role_name in ALL_ROLES:
        display, desc = ROLE_META[role_name]
        role = existing_roles.get(role_name)
        if not role:
            role = Role(name=role_name, display_name=display, description=desc)
            db.add(role)
            db.flush()
            existing_roles[role_name] = role
        target_perms = [existing_perms[c] for c in ROLE_PERMISSION_MAP[role_name] if c in existing_perms]
        role.permissions = target_perms
    db.commit()

    # 3. Laboratories
    lab1 = db.query(Laboratory).filter(Laboratory.code == "LAB-MARINE-01").first()
    if not lab1:
        lab1 = Laboratory(
            name="Marine Optics & Microplastics Lab",
            code="LAB-MARINE-01",
            institution="Department of Environmental Engineering",
            location="Block C, Research Wing — Room 304",
            contact_email="marine.lab@microplastic.lab",
            description="Primary laboratory for coastal surface water and sediment microplastic microscopy.",
        )
        db.add(lab1)
        db.flush()

    lab2 = db.query(Laboratory).filter(Laboratory.code == "LAB-FRESH-02").first()
    if not lab2:
        lab2 = Laboratory(
            name="Freshwater Ecology Research Lab",
            code="LAB-FRESH-02",
            institution="Institute of Water Sciences",
            location="Block A, Analytical Floor — Room 112",
            contact_email="freshwater.lab@microplastic.lab",
            description="Dedicated to riverine, tap water, and wastewater effluent microplastic characterization.",
        )
        db.add(lab2)
        db.flush()
    db.commit()

    # 4. Seed Default Users (one for each of the 5 RBAC roles)
    if settings.SEED_DEFAULT_DATA:
        default_users = [
            {
                "email": settings.DEFAULT_ADMIN_EMAIL,
                "full_name": "Dr. Sumanth Kumar (Super Admin)",
                "password": settings.DEFAULT_ADMIN_PASSWORD,
                "role_name": ROLE_SUPER_ADMIN,
                "lab_id": lab1.id,
                "department": "AI & Environmental Research",
            },
            {
                "email": "labadmin@microplastic.lab",
                "full_name": "Dr. Meera Nair",
                "password": "LabAdmin@2026!",
                "role_name": ROLE_LAB_ADMIN,
                "lab_id": lab1.id,
                "department": "Marine Optics Lab",
            },
            {
                "email": "researcher@microplastic.lab",
                "full_name": "Arjun Rao",
                "password": "Research@2026!",
                "role_name": ROLE_RESEARCHER,
                "lab_id": lab1.id,
                "department": "Polymer Characterization",
            },
            {
                "email": "technician@microplastic.lab",
                "full_name": "Priya Menon",
                "password": "TechLab@2026!",
                "role_name": ROLE_LAB_TECHNICIAN,
                "lab_id": lab1.id,
                "department": "Sample Prep & Microscopy",
            },
            {
                "email": "viewer@microplastic.lab",
                "full_name": "Prof. Kavita Sharma",
                "password": "Viewer@2026!",
                "role_name": ROLE_VIEWER,
                "lab_id": lab1.id,
                "department": "Academic Review Committee",
            },
        ]
        for u in default_users:
            if not db.query(User).filter(User.email == u["email"]).first():
                db.add(
                    User(
                        email=u["email"],
                        full_name=u["full_name"],
                        hashed_password=hash_password(u["password"]),
                        department=u["department"],
                        role_id=existing_roles[u["role_name"]].id,
                        laboratory_id=u["lab_id"],
                        is_active=True,
                    )
                )
        db.commit()

    admin_user = db.query(User).filter(User.email == settings.DEFAULT_ADMIN_EMAIL).first()
    researcher_user = db.query(User).filter(User.email == "researcher@microplastic.lab").first() or admin_user

    # 5. Model Configurations (modular paths pointing to ml_models/)
    if db.query(ModelConfiguration).count() == 0:
        db.add_all(
            [
                ModelConfiguration(
                    name="YOLOv8 Microplastic Detector",
                    task_type="detection",
                    architecture="Ultralytics YOLO (5-class: Sphere, Fragment, Fibre, Film, Foam)",
                    version="1.0.0",
                    weights_path=settings.YOLO_MODEL_PATH,
                    input_size=640,
                    conf_threshold=settings.DEFAULT_CONF_THRESHOLD,
                    iou_threshold=settings.DEFAULT_IOU_THRESHOLD,
                    is_active=True,
                    description="Primary object detection model for microplastic localization. Place trained .pt weights at the configured path to enable Live AI inference.",
                    hyperparameters_json={"classes": ["Sphere", "Fragment", "Fibre", "Film", "Foam"], "imgsz": 640},
                ),
                ModelConfiguration(
                    name="MNv4-Conv-M-FPN Boundary-Aware Segmenter",
                    task_type="segmentation",
                    architecture="MNv4-Conv-M-FPN (P2 High-Res + Boundary-Aware Head)",
                    version="1.0.0",
                    weights_path=settings.SEGMENTATION_MODEL_PATH,
                    input_size=512,
                    conf_threshold=None,
                    iou_threshold=None,
                    is_active=True,
                    description="Enhanced MobileNetV4-Conv-M FPN semantic segmentation framework with P2 high-resolution feature fusion, boundary-aware auxiliary loss, and class-aware augmentation.",
                    hyperparameters_json={
                        "num_classes": 6,
                        "fpn_dim": 128,
                        "p2_high_res": True,
                        "boundary_aware_loss": True,
                        "class_aware_augmentation": True,
                    },
                ),
            ]
        )
        db.commit()

    # 6. Initial Research Projects & Samples (realistic academic metadata)
    if admin_user and db.query(ResearchProject).count() == 0:
        p1 = ResearchProject(
            project_code="PRJ-COAST-2026",
            title="Coastal Surface Water Microplastic Survey",
            description="Multi-season microscopic quantification of spheres, fragments, fibres, films, and foams along estuarine and nearshore transects.",
            study_area="Arabian Sea Nearshore Transect",
            water_body_type="Marine Water",
            status="active",
            start_date=date(2026, 8, 1),
            laboratory_id=lab1.id,
            owner_id=researcher_user.id,
        )
        p2 = ResearchProject(
            project_code="PRJ-WWTP-2026",
            title="Wastewater Effluent Fibre Retention Study",
            description="Evaluation of synthetic textile fibre morphology and boundary-aware segmentation accuracy across tertiary treatment filters.",
            study_area="Municipal WWTP Outfall Zone",
            water_body_type="Wastewater Effluent",
            status="active",
            start_date=date(2026, 9, 15),
            laboratory_id=lab1.id,
            owner_id=admin_user.id,
        )
        p3 = ResearchProject(
            project_code="PRJ-SED-2026",
            title="River Delta Sediment Characterization",
            description="Baseline morphological distribution of secondary fragments and expanded polystyrene foams in benthic sediment cores.",
            study_area="Netravati Estuary Delta",
            water_body_type="Sediment",
            status="active",
            start_date=date(2026, 10, 10),
            laboratory_id=lab2.id,
            owner_id=admin_user.id,
        )
        db.add_all([p1, p2, p3])
        db.flush()

        samples = [
            Sample(
                sample_code="SMP-CSW-001",
                name="Station A Surface Tow",
                description="Manta trawl surface water sample filtered on 0.45 µm gridded nitrocellulose membrane.",
                source_type="Marine Water",
                collection_location="12.9141 N, 74.8260 E",
                collection_date=date(2026, 11, 2),
                depth_meters=0.5,
                volume_liters=10.0,
                filter_pore_size_um=0.45,
                preservation_method="30% H2O2 Digestion",
                status="registered",
                project_id=p1.id,
                laboratory_id=lab1.id,
                created_by_id=researcher_user.id,
            ),
            Sample(
                sample_code="SMP-CSW-002",
                name="Station B Harbour Mouth",
                description="High-turbidity harbour inlet water processed via density separation (NaCl).",
                source_type="Marine Water",
                collection_location="12.9212 N, 74.8195 E",
                collection_date=date(2026, 11, 5),
                depth_meters=1.0,
                volume_liters=5.0,
                filter_pore_size_um=0.45,
                preservation_method="Density Separation + H2O2",
                status="registered",
                project_id=p1.id,
                laboratory_id=lab1.id,
                created_by_id=researcher_user.id,
            ),
            Sample(
                sample_code="SMP-WW-001",
                name="Secondary Clarifier Grab",
                description="Grab sample prior to UV disinfection stage targeting thin synthetic microfibres.",
                source_type="Wastewater Effluent",
                collection_location="Plant B — Basin 2",
                collection_date=date(2026, 11, 14),
                depth_meters=0.2,
                volume_liters=2.0,
                filter_pore_size_um=0.22,
                preservation_method="Fenton Oxidation",
                status="registered",
                project_id=p2.id,
                laboratory_id=lab1.id,
                created_by_id=admin_user.id,
            ),
            Sample(
                sample_code="SMP-SED-001",
                name="Delta Core 0–5 cm",
                description="Intertidal sediment fraction sieved to 50 µm–5 mm before ZnCl2 flotation.",
                source_type="Sediment",
                collection_location="Estuary Bank Sector 3",
                collection_date=date(2026, 11, 20),
                depth_meters=0.05,
                volume_liters=1.5,
                filter_pore_size_um=50.0,
                preservation_method="ZnCl2 Flotation",
                status="registered",
                project_id=p3.id,
                laboratory_id=lab2.id,
                created_by_id=admin_user.id,
            ),
        ]
        db.add_all(samples)
        db.commit()

    # 7. Seed 12 Quick Demo Datasets (and ensure images exist on disk)
    seed_demo_datasets(db, force_reset=False)

    # Seed 3 initial Quick Demo execution records so Demo Analytics & Reports have immediate data
    if admin_user and db.query(DemoResult).count() == 0:
        for code in ("DEMO-MIX-007", "DEMO-SPH-001", "DEMO-FIB-003"):
            ds = db.query(DemoDataset).filter(DemoDataset.sample_code == code).first()
            if ds:
                execute_demo_analysis(
                    db,
                    ds,
                    admin_user,
                    notes="Initial seeded demonstration record (DEMO DATA).",
                )

    # 8. Initial Audit Entry
    if db.query(AuditLog).count() == 0:
        db.add(
            AuditLog(
                user_id=admin_user.id if admin_user else None,
                user_email=admin_user.email if admin_user else "system",
                action="SYSTEM_INITIALIZED",
                resource_type="system",
                details_json={"message": "Database initialized with RBAC roles, labs, model configurations, and 12 Quick Demo datasets."},
                status="success",
            )
        )
        db.commit()
