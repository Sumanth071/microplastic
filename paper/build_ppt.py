"""Generate the project PowerPoint presentation (Microplastic_Project_Presentation.pptx).

Matches the institutional template style (dark navy #0D3057, teal #0E868C,
light ice-blue cards #EFF5FA) and incorporates verified architecture, figures,
and test results from the Microplastic repository.
"""

from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "paper" / "_assets15"
OUT_PPTX = ROOT / "Microplastic_Project_Presentation.pptx"

# Color palette matching the attached college PPT
NAVY = RGBColor(0x0D, 0x30, 0x57)
DARK_TEXT = RGBColor(0x1E, 0x29, 0x3B)
MUTED_TEXT = RGBColor(0x47, 0x55, 0x69)
TEAL = RGBColor(0x0E, 0x86, 0x8C)
TEAL_LIGHT = RGBColor(0xCC, 0xF1, 0xEE)
CARD_BG = RGBColor(0xEF, 0xF5, 0xFA)
CARD_BORDER = RGBColor(0xCB, 0xD5, 0xE1)
AMBER_BORDER = RGBColor(0xD9, 0x77, 0x06)
AMBER_BG = RGBColor(0xFF, 0xFB, 0xEB)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SLATE_LIGHT = RGBColor(0xF8, 0xFA, 0xFC)
GREEN_BADGE = RGBColor(0x15, 0x80, 0x3D)
GREEN_BG = RGBColor(0xDC, 0xFC, 0xE7)

FONT_NAME = "Calibri"
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)


def set_slide_bg(slide, color=WHITE):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, title_text: str, page_num: int):
    """Add dark navy top bar + white slide title + subtle footer."""
    bar = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), SLIDE_W, Inches(0.88)
    )
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    tf = bar.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.55)
    tf.margin_top = Inches(0.16)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.text = title_text
    p.font.name = FONT_NAME
    p.font.size = Pt(26)
    p.font.bold = True
    p.font.color.rgb = WHITE

    # Subtle teal accent strip under header
    strip = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0), Inches(0.88), SLIDE_W, Inches(0.05)
    )
    strip.fill.solid()
    strip.fill.fore_color.rgb = TEAL
    strip.line.fill.background()

    # Footer
    foot = slide.shapes.add_textbox(Inches(0.55), Inches(7.12), Inches(12.2), Inches(0.3))
    ftf = foot.text_frame
    fp = ftf.paragraphs[0]
    fp.text = (
        f"SRGEC · Dept. of AI & DS  |  Deep Learning Based Microplastic Detection & "
        f"Classification  |  Slide {page_num}"
    )
    fp.font.name = FONT_NAME
    fp.font.size = Pt(10)
    fp.font.color.rgb = MUTED_TEXT
    fp.alignment = PP_ALIGN.RIGHT


def add_card(
    slide,
    left,
    top,
    width,
    height,
    fill_color=CARD_BG,
    border_color=CARD_BORDER,
    border_pt=1.0,
    rounded=True,
):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    card = slide.shapes.add_shape(shape_type, left, top, width, height)
    if rounded:
        card.adjustments[0] = 0.04
    card.fill.solid()
    card.fill.fore_color.rgb = fill_color
    if border_color is not None:
        card.line.color.rgb = border_color
        card.line.width = Pt(border_pt)
    else:
        card.line.fill.background()
    return card


def add_textbox(
    slide,
    left,
    top,
    width,
    height,
    text="",
    font_size=14,
    bold=False,
    color=DARK_TEXT,
    align=PP_ALIGN.LEFT,
):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]
    p.text = text
    p.font.name = FONT_NAME
    p.font.size = Pt(font_size)
    p.font.bold = bold
    p.font.color.rgb = color
    p.alignment = align
    return tb


def add_bullets(
    slide,
    left,
    top,
    width,
    height,
    items,
    font_size=14,
    color=DARK_TEXT,
    space_after=6,
    bullet_char="• ",
):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    for idx, item in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        if isinstance(item, tuple):
            lead, rest = item
            r1 = p.add_run()
            r1.text = f"{bullet_char}{lead}: "
            r1.font.name = FONT_NAME
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = NAVY
            r2 = p.add_run()
            r2.text = rest
            r2.font.name = FONT_NAME
            r2.font.size = Pt(font_size)
            r2.font.color.rgb = color
        else:
            p.text = f"{bullet_char}{item}"
            p.font.name = FONT_NAME
            p.font.size = Pt(font_size)
            p.font.color.rgb = color
    return tb


def add_picture_fit(slide, img_path: Path, left, top, max_w, max_h):
    """Insert image preserving aspect ratio, centered inside (max_w, max_h)."""
    with Image.open(img_path) as im:
        iw, ih = im.size
    scale = min(max_w / iw, max_h / ih)
    w = int(iw * scale)
    h = int(ih * scale)
    x = int(left + (max_w - w) / 2)
    y = int(top + (max_h - h) / 2)
    return slide.shapes.add_picture(str(img_path), x, y, width=w, height=h)


def build_slide_1(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, WHITE)

    # Top accent bar
    top_bar = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), SLIDE_W, Inches(0.14)
    )
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = NAVY
    top_bar.line.fill.background()

    add_textbox(
        slide,
        Inches(0.6),
        Inches(0.45),
        Inches(12.1),
        Inches(0.55),
        "SESHADRI RAO GUDLAVALLERU ENGINEERING COLLEGE",
        font_size=24,
        bold=True,
        color=NAVY,
        align=PP_ALIGN.CENTER,
    )
    add_textbox(
        slide,
        Inches(0.6),
        Inches(0.98),
        Inches(12.1),
        Inches(0.35),
        "(An Autonomous Institute with Permanent Affiliation to JNTUK, Kakinada)",
        font_size=14,
        bold=False,
        color=DARK_TEXT,
        align=PP_ALIGN.CENTER,
    )
    add_textbox(
        slide,
        Inches(0.6),
        Inches(1.35),
        Inches(12.1),
        Inches(0.4),
        "SESHADRIRAO KNOWLEDGE VILLAGE, GUDLAVALLERU – 521356",
        font_size=15,
        bold=True,
        color=NAVY,
        align=PP_ALIGN.CENTER,
    )
    add_textbox(
        slide,
        Inches(0.6),
        Inches(1.78),
        Inches(12.1),
        Inches(0.4),
        "Department of Artificial Intelligence And Data Science",
        font_size=16,
        bold=True,
        color=TEAL,
        align=PP_ALIGN.CENTER,
    )

    # Title card
    card = add_card(
        slide,
        Inches(0.9),
        Inches(2.45),
        Inches(11.53),
        Inches(2.05),
        fill_color=CARD_BG,
        border_color=TEAL,
        border_pt=1.5,
    )
    tf = card.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.4)
    tf.margin_right = Inches(0.4)

    p1 = tf.paragraphs[0]
    p1.text = "Deep Learning Based Microplastic Detection and\nClassification in Microscopic Images"
    p1.font.name = FONT_NAME
    p1.font.size = Pt(29)
    p1.font.bold = True
    p1.font.color.rgb = NAVY
    p1.alignment = PP_ALIGN.CENTER
    p1.space_after = Pt(10)

    p2 = tf.add_paragraph()
    p2.text = (
        "Enhanced Object Detection (YOLO) & Multi-Scale Boundary-Aware Semantic "
        "Segmentation (MNv4-Conv-M-FPN) with Full-Stack Laboratory Platform"
    )
    p2.font.name = FONT_NAME
    p2.font.size = Pt(14)
    p2.font.color.rgb = MUTED_TEXT
    p2.alignment = PP_ALIGN.CENTER

    # Team Members & Project Guide
    add_textbox(
        slide,
        Inches(0.9),
        Inches(4.95),
        Inches(4.5),
        Inches(0.4),
        "Team Members:",
        font_size=16,
        bold=True,
        color=NAVY,
    )
    add_bullets(
        slide,
        Inches(0.9),
        Inches(5.38),
        Inches(5.2),
        Inches(1.6),
        [
            "K. Purandesh (23481A5485)",
            "T. Lekhya Sai Sri (23481A5495)",
            "K. Priya Naga Sri (24485A5409)",
            "N. Sruthi (23481A54C3)",
        ],
        font_size=15,
        color=DARK_TEXT,
        space_after=4,
        bullet_char="",
    )

    add_textbox(
        slide,
        Inches(8.5),
        Inches(4.95),
        Inches(3.9),
        Inches(0.4),
        "Project Guide:",
        font_size=16,
        bold=True,
        color=NAVY,
        align=PP_ALIGN.RIGHT,
    )
    add_textbox(
        slide,
        Inches(8.1),
        Inches(5.38),
        Inches(4.3),
        Inches(0.4),
        "Dr. G. Bharathi, M.Tech, Ph.D.",
        font_size=16,
        bold=True,
        color=DARK_TEXT,
        align=PP_ALIGN.RIGHT,
    )
    add_textbox(
        slide,
        Inches(8.1),
        Inches(5.78),
        Inches(4.3),
        Inches(0.35),
        "Associate Professor",
        font_size=14,
        bold=False,
        color=MUTED_TEXT,
        align=PP_ALIGN.RIGHT,
    )

    bot_bar = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0), Inches(7.36), SLIDE_W, Inches(0.14)
    )
    bot_bar.fill.solid()
    bot_bar.fill.fore_color.rgb = TEAL
    bot_bar.line.fill.background()


def build_slide_2(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide)
    add_header(slide, "Problem Statement", 2)

    add_textbox(
        slide,
        Inches(0.65),
        Inches(1.18),
        Inches(12.0),
        Inches(0.4),
        "Background of the Problem",
        font_size=18,
        bold=True,
        color=NAVY,
    )
    add_textbox(
        slide,
        Inches(0.65),
        Inches(1.62),
        Inches(12.0),
        Inches(0.75),
        "Environmental microplastics (< 5 mm) are pervasive across marine, freshwater, wastewater, "
        "and sediment samples. Manual brightfield microscopic inspection is labor-intensive, "
        "subjective, and prone to fatigue-induced misclassification—especially for thin elongated "
        "fibres and translucent polymer films.",
        font_size=15,
        color=DARK_TEXT,
    )

    add_textbox(
        slide,
        Inches(0.65),
        Inches(2.5),
        Inches(12.0),
        Inches(0.4),
        "Key Challenges",
        font_size=18,
        bold=True,
        color=NAVY,
    )

    add_card(slide, Inches(0.65), Inches(2.98), Inches(12.0), Inches(2.75))
    add_bullets(
        slide,
        Inches(0.9),
        Inches(3.15),
        Inches(11.5),
        Inches(2.45),
        [
            ("High Morphological Diversity", "Particles vary widely in size, shape, and optical contrast across Spheres, Fragments, Fibres, Films, and Foams."),
            ("Boundary Ambiguity", "Thin fibres and semi-transparent films blend into noisy microscopy backgrounds."),
            ("Pixel-to-Physical Calibration", "Quantitative reporting (µm² area, equivalent diameter) requires strict optical scale calibration."),
            ("Fragmented Workflows", "Research labs often rely on disconnected scripts and manual spreadsheets without auditability or RBAC."),
            ("Scientific Integrity", "Unverified tools risk fabricating metrics or silently mixing synthetic demo outputs with real lab data."),
        ],
        font_size=14,
        space_after=8,
    )

    goal_card = add_card(
        slide,
        Inches(0.65),
        Inches(5.98),
        Inches(12.0),
        Inches(0.85),
        fill_color=WHITE,
        border_color=TEAL,
        border_pt=1.75,
    )
    tf = goal_card.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.text = (
        "Project Goal: Deliver an end-to-end, scientifically honest platform to automatically "
        "detect, segment, classify, and measure microplastic particles in microscopic images."
    )
    p.font.name = FONT_NAME
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = TEAL
    p.alignment = PP_ALIGN.CENTER


def build_slide_3(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide)
    add_header(slide, "Existing System & Literature Context", 3)

    add_textbox(
        slide,
        Inches(0.65),
        Inches(1.2),
        Inches(12.0),
        Inches(0.45),
        '“Deep Classification of Microplastics Through Image Fusion Techniques”',
        font_size=20,
        bold=True,
        color=NAVY,
    )
    add_textbox(
        slide,
        Inches(0.65),
        Inches(1.68),
        Inches(12.0),
        Inches(0.35),
        "Paolo Russo and Fabiana Di Ciacco · IEEE Access (2024)",
        font_size=14,
        color=MUTED_TEXT,
    )

    # 5-step pipeline boxes
    steps = [
        ("Amplitude Image", "Holographic input", CARD_BG, CARD_BORDER, DARK_TEXT),
        ("Phase Image", "Holographic input", CARD_BG, CARD_BORDER, DARK_TEXT),
        ("HSL Image Fusion", "Combine signals", TEAL, TEAL, WHITE),
        ("Deep Learning Model", "Learn image features", CARD_BG, CARD_BORDER, DARK_TEXT),
        ("Binary Label", "Microplastic / non-microplastic", NAVY, NAVY, WHITE),
    ]
    x = 0.65
    box_w = 2.1
    for i, (title, sub, bg, border, fg) in enumerate(steps):
        c = add_card(slide, Inches(x), Inches(2.35), Inches(box_w), Inches(1.4), fill_color=bg, border_color=border)
        tf = c.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = Inches(0.14)
        tf.margin_right = Inches(0.14)
        p1 = tf.paragraphs[0]
        p1.text = title
        p1.font.name = FONT_NAME
        p1.font.size = Pt(15)
        p1.font.bold = True
        p1.font.color.rgb = fg if bg != CARD_BG else NAVY
        p1.space_after = Pt(6)
        p2 = tf.add_paragraph()
        p2.text = sub
        p2.font.name = FONT_NAME
        p2.font.size = Pt(12)
        p2.font.color.rgb = fg if bg != CARD_BG else MUTED_TEXT

        if i < len(steps) - 1:
            add_textbox(
                slide,
                Inches(x + box_w),
                Inches(2.85),
                Inches(0.38),
                Inches(0.4),
                "→",
                font_size=18,
                bold=True,
                color=TEAL,
                align=PP_ALIGN.CENTER,
            )
        x += box_w + 0.38

    # Bottom two cards
    c_left = add_card(slide, Inches(0.65), Inches(4.25), Inches(5.8), Inches(2.25))
    add_textbox(slide, Inches(0.9), Inches(4.45), Inches(5.3), Inches(0.4), "What the Existing System Focuses On", font_size=16, bold=True, color=NAVY)
    add_bullets(
        slide,
        Inches(0.9),
        Inches(4.92),
        Inches(5.3),
        Inches(1.4),
        [
            "Binary classification using fused holographic amplitude + phase information.",
            "Designed for specialized digital holographic microscopy hardware.",
        ],
        font_size=14,
        space_after=8,
    )

    c_right = add_card(
        slide,
        Inches(6.85),
        Inches(4.25),
        Inches(5.8),
        Inches(2.25),
        fill_color=AMBER_BG,
        border_color=AMBER_BORDER,
        border_pt=1.5,
    )
    add_textbox(slide, Inches(7.1), Inches(4.45), Inches(5.3), Inches(0.4), "Main Limitations", font_size=16, bold=True, color=NAVY)
    add_bullets(
        slide,
        Inches(7.1),
        Inches(4.92),
        Inches(5.3),
        Inches(1.4),
        [
            "Produces only a sample-level yes/no result—cannot locate, outline, or categorize individual particles.",
            "No multi-class morphological breakdown (Sphere, Fragment, Fibre, Film, Foam) or calibrated µm² morphometrics.",
            "No full-stack laboratory database, RBAC, or automated scientific reporting.",
        ],
        font_size=13.5,
        space_after=6,
    )


def build_slide_4(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide)
    add_header(slide, "Research Gap & Proposed Solution", 4)

    rows = [
        ("Aspect", "Existing Solution", "Proposed Framework"),
        ("Input Data", "Paired holographic amplitude & phase images", "Standard brightfield microscopic images + optional µm/px scale"),
        ("Main Prediction", "Sample-level binary classification", "5-class object detection + P2 boundary-aware segmentation"),
        ("Output Granularity", "Microplastic / non-microplastic label", "Bounding boxes, 6-class pixel masks, calibrated µm² area & d_eq"),
        ("Operational Modes", "Single offline research script", "Strict separation: Live AI vs. Classical CV (OpenCV) vs. Quick Demo"),
        ("Platform & Governance", "No database or user management", "18-table DB, 5-role RBAC, Celery/ThreadPool jobs, ReportLab PDF/CSV"),
        ("Evaluation Integrity", "Classifier accuracy only", "Ground-truth-only metrics (mAP, mIoU, Dice, Boundary F1); never fabricated"),
    ]

    top = 1.2
    row_h = 0.75
    col_ws = [2.3, 4.4, 5.3]
    col_xs = [0.65, 3.05, 7.55]

    for r_idx, (a, e, p) in enumerate(rows):
        is_hdr = r_idx == 0
        y = top + r_idx * (row_h + 0.08)
        bg_cols = [NAVY, NAVY, TEAL] if is_hdr else [NAVY, CARD_BG, TEAL_LIGHT]
        fg_cols = [WHITE, WHITE, WHITE] if is_hdr else [WHITE, DARK_TEXT, DARK_TEXT]
        for c_idx, txt in enumerate((a, e, p)):
            c = add_card(
                slide,
                Inches(col_xs[c_idx]),
                Inches(y),
                Inches(col_ws[c_idx]),
                Inches(row_h),
                fill_color=bg_cols[c_idx],
                border_color=None,
            )
            tf = c.text_frame
            tf.word_wrap = True
            tf.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf.margin_left = Inches(0.16)
            tf.margin_right = Inches(0.12)
            par = tf.paragraphs[0]
            par.text = txt
            par.font.name = FONT_NAME
            par.font.size = Pt(15 if is_hdr else 13.5)
            par.font.bold = is_hdr or c_idx in (0, 2)
            par.font.color.rgb = fg_cols[c_idx]


def build_slide_5(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide)
    add_header(slide, "Project Objectives", 5)

    objectives = [
        ("01", "Multi-Class Detection", "Locate and classify 5 canonical microplastic morphologies (Spheres, Fragments, Fibres, Films, Foams) using a modular Ultralytics YOLO adapter."),
        ("02", "Boundary-Aware Segmentation", "Generate 6-class pixel-level masks via MNv4-Conv-M-FPN with high-resolution P2 (stride 4) fusion and an auxiliary edge-supervision head."),
        ("03", "Calibration-Safe Morphometrics", "Associate boxes with masks to compute area (µm²) and equivalent diameter strictly when optical scale (µm/px) is supplied."),
        ("04", "Explicit Multi-Mode Separation", "Separate Live Trained AI, deterministic Classical CV (OpenCV Morphometrics), and 12-sample Quick Demo mode with clear UI/report badges."),
        ("05", "Full-Stack Laboratory Platform", "Provide an 18-table SQLAlchemy/PostgreSQL schema, 5-role JWT RBAC, async job runner, and React/TypeScript analytics dashboard."),
        ("06", "Honest Evaluation & Reporting", "Enforce ground-truth-only metric calculation (NOT EVALUATED until trained) and automated ReportLab PDF + CSV exports."),
    ]

    for idx, (num, title, desc) in enumerate(objectives):
        col = idx % 2
        row = idx // 2
        x = 0.65 + col * 6.15
        y = 1.28 + row * 1.85
        add_card(slide, Inches(x), Inches(y), Inches(5.85), Inches(1.62))

        badge = add_card(
            slide,
            Inches(x + 0.22),
            Inches(y + 0.36),
            Inches(0.75),
            Inches(0.75),
            fill_color=TEAL,
            border_color=None,
        )
        btf = badge.text_frame
        btf.vertical_anchor = MSO_ANCHOR.MIDDLE
        bp = btf.paragraphs[0]
        bp.text = num
        bp.font.name = FONT_NAME
        bp.font.size = Pt(20)
        bp.font.bold = True
        bp.font.color.rgb = WHITE
        bp.alignment = PP_ALIGN.CENTER

        add_textbox(
            slide,
            Inches(x + 1.12),
            Inches(y + 0.22),
            Inches(4.5),
            Inches(0.38),
            title,
            font_size=16,
            bold=True,
            color=NAVY,
        )
        add_textbox(
            slide,
            Inches(x + 1.12),
            Inches(y + 0.62),
            Inches(4.5),
            Inches(0.88),
            desc,
            font_size=13,
            color=DARK_TEXT,
        )


def build_slide_6(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide)
    add_header(slide, "End-to-End System Architecture", 6)

    add_card(slide, Inches(0.55), Inches(1.12), Inches(12.23), Inches(4.45), fill_color=WHITE, border_color=CARD_BORDER)
    add_picture_fit(slide, ASSETS / "fig1_sysarch.png", Inches(0.65), Inches(1.18), Inches(12.03), Inches(4.32))

    highlights = [
        ("Frontend (React 18 + TS)", "14 RBAC-aware modules, Recharts analytics, WebSocket job updates, Live vs. Quick Demo switcher."),
        ("Backend (FastAPI + SQLAlchemy 2.0)", "Pydantic v2 validation, 18 normalized tables (PostgreSQL 16 / SQLite fallback), Alembic migrations."),
        ("Inference & Reporting", "Celery + Redis (ThreadPool fallback), YOLO + MNv4-FPN + OpenCV CV engine, ReportLab PDF & CSV."),
    ]
    for i, (t, d) in enumerate(highlights):
        x = 0.55 + i * 4.13
        add_card(slide, Inches(x), Inches(5.72), Inches(3.96), Inches(1.25))
        add_textbox(slide, Inches(x + 0.16), Inches(5.82), Inches(3.64), Inches(0.32), t, font_size=14, bold=True, color=NAVY)
        add_textbox(slide, Inches(x + 0.16), Inches(6.16), Inches(3.64), Inches(0.74), d, font_size=12.5, color=DARK_TEXT)


def build_slide_7(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide)
    add_header(slide, "Morphological Taxonomy & Calibration-Safe Morphometrics", 7)

    # Left: 6-class canonical palette
    add_textbox(slide, Inches(0.65), Inches(1.15), Inches(5.8), Inches(0.4), "Canonical 6-Class Segmentation Palette", font_size=17, bold=True, color=NAVY)

    classes = [
        ("0", "Background", "Black", "#000000", RGBColor(0x00, 0x00, 0x00)),
        ("1", "Sphere", "Red", "#EF4444", RGBColor(0xEF, 0x44, 0x44)),
        ("2", "Fragment", "Blue", "#3B82F6", RGBColor(0x3B, 0x82, 0xF6)),
        ("3", "Fibre", "Yellow", "#EAB308", RGBColor(0xEA, 0xB3, 0x08)),
        ("4", "Film", "Green", "#22C55E", RGBColor(0x22, 0xC5, 0x5E)),
        ("5", "Foam", "Purple", "#A855F7", RGBColor(0xA8, 0x55, 0xF7)),
    ]
    for idx, (cid, name, cname, hex_c, rgb) in enumerate(classes):
        y = 1.65 + idx * 0.85
        add_card(slide, Inches(0.65), Inches(y), Inches(5.8), Inches(0.72))
        swatch = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.82), Inches(y + 0.14), Inches(0.44), Inches(0.44))
        swatch.fill.solid()
        swatch.fill.fore_color.rgb = rgb
        swatch.line.color.rgb = CARD_BORDER

        add_textbox(slide, Inches(1.42), Inches(y + 0.17), Inches(1.8), Inches(0.38), f"ID {cid}: {name}", font_size=14.5, bold=True, color=NAVY)
        add_textbox(slide, Inches(3.5), Inches(y + 0.17), Inches(2.7), Inches(0.38), f"{cname} ({hex_c})", font_size=13.5, color=MUTED_TEXT, align=PP_ALIGN.RIGHT)

    # Right: Calibration-safe morphometrics
    add_textbox(slide, Inches(6.85), Inches(1.15), Inches(5.8), Inches(0.4), "Calibration-Safe Morphometric Pipeline", font_size=17, bold=True, color=NAVY)
    add_card(slide, Inches(6.85), Inches(1.65), Inches(5.8), Inches(2.75))
    add_bullets(
        slide,
        Inches(7.08),
        Inches(1.82),
        Inches(5.35),
        Inches(2.45),
        [
            ("Mask-Box Association", "Each detected bounding box is paired with its overlapping segmentation mask region to extract pixel area A_px."),
            ("Physical Area (when s > 0 µm/px)", "A_µm² = A_px × s²"),
            ("Equivalent Diameter", "d_eq = √(4 × A_µm² / π)"),
            ("Strict Null Policy", "When calibration s is absent, physical metrics remain null and reports display pixel area (px²)."),
        ],
        font_size=13.5,
        space_after=8,
    )

    add_card(slide, Inches(6.85), Inches(4.65), Inches(5.8), Inches(2.05), fill_color=TEAL_LIGHT, border_color=TEAL)
    add_textbox(slide, Inches(7.08), Inches(4.82), Inches(5.35), Inches(0.38), "Combined Particle Outputs", font_size=15.5, bold=True, color=NAVY)
    add_bullets(
        slide,
        Inches(7.08),
        Inches(5.22),
        Inches(5.35),
        Inches(1.35),
        [
            "Per-particle bounding box, class label, confidence, pixel area, calibrated µm² area, and equivalent diameter.",
            "Class distribution counts, percentages, and 2×2 visual comparison overlays.",
        ],
        font_size=13.5,
        space_after=6,
    )


def build_slide_8(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide)
    add_header(slide, "Deep Learning Methodology: MNv4-Conv-M-FPN & YOLO", 8)

    add_card(slide, Inches(0.55), Inches(1.12), Inches(12.23), Inches(3.25), fill_color=WHITE, border_color=CARD_BORDER)
    add_picture_fit(slide, ASSETS / "fig2_mnv4.png", Inches(0.65), Inches(1.18), Inches(12.03), Inches(3.12))

    cols = [
        (
            "Encoder & P2 FPN Fusion",
            [
                "MobileNetV4-inspired UIB backbone (Stem → C2..C5).",
                "Retains stride-4 P2 grid (128 ch) fused with P3–P5 (512 → 128 ch) to preserve thin fibres and small spheres.",
            ],
        ),
        (
            "Boundary Head & Composite Loss",
            [
                "Auxiliary 3×3→1×1 boundary head predicts edge map A_b = σ(Z_b) concatenated with fused features.",
                "L = L_CE + 1.0·L_Dice + 0.5·L_BCE(Z_b, B).",
            ],
        ),
        (
            "YOLO + Class-Aware Augmentation",
            [
                "Modular Ultralytics YOLO 5-class detector (best.pt).",
                "Rare morphologies (Fibre, Film, Foam) receive elevated flip/90°-rot (p=0.85) & illumination jitter (p=0.65).",
            ],
        ),
    ]
    for i, (t, bullets) in enumerate(cols):
        x = 0.55 + i * 4.13
        add_card(slide, Inches(x), Inches(4.55), Inches(3.96), Inches(2.42))
        add_textbox(slide, Inches(x + 0.16), Inches(4.68), Inches(3.64), Inches(0.35), t, font_size=14.5, bold=True, color=NAVY)
        add_bullets(slide, Inches(x + 0.16), Inches(5.08), Inches(3.64), Inches(1.8), bullets, font_size=12.5, space_after=6)


def build_slide_9(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide)
    add_header(slide, "Classical CV Fallback & Multi-Mode Isolation", 9)

    add_card(slide, Inches(0.55), Inches(1.12), Inches(12.23), Inches(2.65), fill_color=WHITE, border_color=CARD_BORDER)
    add_picture_fit(slide, ASSETS / "fig4_cv_stages.png", Inches(0.65), Inches(1.18), Inches(12.03), Inches(2.52))

    modes = [
        (
            "1. Live Trained AI (engine=trained)",
            NAVY,
            [
                "Runs Ultralytics YOLO + PyTorch MNv4-Conv-M-FPN using user-supplied weights.",
                "If weights are missing, strictly returns MODEL NOT CONFIGURED (0 fake boxes).",
            ],
        ),
        (
            "2. Classical CV Fallback (OpenCV)",
            TEAL,
            [
                "Flat-field background subtraction, HSV saturation boost, Otsu thresholding & contour geometry.",
                "Analyzes real uploads immediately; every output & PDF banner is labeled CLASSICAL CV — OpenCV.",
            ],
        ),
        (
            "3. Quick Demo Mode (DEMO DATA)",
            AMBER_BORDER,
            [
                "12 precomputed synthetic samples (60 PNGs) isolated in demo_datasets / demo_results.",
                "Never mixes with live laboratory records; unmistakably tagged DEMO DATA.",
            ],
        ),
    ]
    for i, (t, border_c, bullets) in enumerate(modes):
        x = 0.55 + i * 4.13
        add_card(slide, Inches(x), Inches(3.98), Inches(3.96), Inches(2.98), border_color=border_c, border_pt=1.5)
        add_textbox(slide, Inches(x + 0.16), Inches(4.14), Inches(3.64), Inches(0.38), t, font_size=14, bold=True, color=NAVY)
        add_bullets(slide, Inches(x + 0.16), Inches(4.62), Inches(3.64), Inches(2.2), bullets, font_size=12.5, space_after=8)


def build_slide_10(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide)
    add_header(slide, "Quick Demo Pipeline & Synthetic Particle Distribution", 10)

    add_card(slide, Inches(0.55), Inches(1.12), Inches(6.25), Inches(5.82), fill_color=WHITE, border_color=CARD_BORDER)
    add_picture_fit(slide, ASSETS / "fig5_demo4.png", Inches(0.65), Inches(1.2), Inches(6.05), Inches(5.25))
    add_textbox(
        slide,
        Inches(0.65),
        Inches(6.52),
        Inches(6.05),
        Inches(0.35),
        "2×2 Visual Output Grid: Original, Detection Boxes, 6-Class Mask, Combined Overlay",
        font_size=12,
        bold=True,
        color=MUTED_TEXT,
        align=PP_ALIGN.CENTER,
    )

    add_card(slide, Inches(7.0), Inches(1.12), Inches(5.78), Inches(3.35), fill_color=WHITE, border_color=CARD_BORDER)
    add_picture_fit(slide, ASSETS / "fig7_demodist.png", Inches(7.1), Inches(1.18), Inches(5.58), Inches(3.2))

    add_card(slide, Inches(7.0), Inches(4.65), Inches(5.78), Inches(2.29))
    add_textbox(slide, Inches(7.2), Inches(4.78), Inches(5.4), Inches(0.35), "Quick Demo Dataset Summary (12 Samples)", font_size=15, bold=True, color=NAVY)
    add_bullets(
        slide,
        Inches(7.2),
        Inches(5.18),
        Inches(5.4),
        Inches(1.65),
        [
            "108 total synthetic particles: 29 Sphere (26.9%), 26 Fibre (24.1%), 25 Fragment (23.1%), 15 Film (13.9%), 13 Foam (12.0%).",
            "60 precomputed PNG assets + instant ReportLab PDF & CSV export.",
        ],
        font_size=13,
        space_after=6,
    )


def build_slide_11(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide)
    add_header(slide, "Technology Stack & Full-Stack Laboratory Platform", 11)

    stack = [
        ("Frontend UI", "React 18, TypeScript, Vite, Tailwind CSS, Recharts, React Router v6, Axios, Lucide Icons"),
        ("Backend API", "Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.0, PyJWT (HS256), bcrypt (12 rounds), WebSockets"),
        ("Database Layer", "PostgreSQL 16 (prod) / SQLite fallback (local dev), Alembic migrations, 18 normalized domain tables"),
        ("Deep Learning & CV", "PyTorch, torchvision, Ultralytics YOLO, OpenCV, NumPy, Pillow, scikit-learn"),
        ("Async Jobs & Reports", "Celery + Redis broker (ThreadPoolExecutor fallback), ReportLab PDF + Matplotlib charts + CSV"),
        ("Security & Deployment", "5-Role RBAC (27 permissions), Audit Logs, Docker Compose (Postgres, Redis, FastAPI, Celery, Nginx)"),
    ]

    for idx, (title, desc) in enumerate(stack):
        col = idx % 2
        row = idx // 2
        x = 0.65 + col * 6.15
        y = 1.25 + row * 1.85
        add_card(slide, Inches(x), Inches(y), Inches(5.85), Inches(1.62))
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(0.14), Inches(1.62))
        bar.fill.solid()
        bar.fill.fore_color.rgb = TEAL if col == 0 else NAVY
        bar.line.fill.background()

        add_textbox(slide, Inches(x + 0.3), Inches(y + 0.2), Inches(5.35), Inches(0.38), title, font_size=16.5, bold=True, color=NAVY)
        add_textbox(slide, Inches(x + 0.3), Inches(y + 0.65), Inches(5.35), Inches(0.85), desc, font_size=13.5, color=DARK_TEXT)


def build_slide_12(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide)
    add_header(slide, "Verified System & Automated Test Results", 12)

    # Left: Verified checks
    add_textbox(slide, Inches(0.65), Inches(1.15), Inches(7.1), Inches(0.4), "Observed End-to-End Verification Results", font_size=17, bold=True, color=NAVY)
    checks = [
        ("Alembic Schema Migration", "Passed — 18 domain tables + alembic_version"),
        ("End-to-End pytest Suite", "6 / 6 passed (16.36s)"),
        ("5-Role RBAC Enforcement", "Unauthorized API calls returned HTTP 403"),
        ("engine=trained Honesty Check", "Returned model_not_configured (0 fake boxes)"),
        ("engine=auto OpenCV CV Check", "Processed real PNG, detected ≥ 2 particles + masks"),
        ("PDF & CSV Export Verification", "Valid %PDF- stream & labeled CSV verified"),
        ("Evaluator Math Unit Tests", "Det. F1 = 1.0, Seg. mIoU ∈ [0.80, 0.85]"),
        ("Frontend Production Build", "Vite + TS passed (2,079 modules, 4.96s, 0 errors)"),
    ]
    for i, (k, v) in enumerate(checks):
        y = 1.62 + i * 0.66
        add_card(slide, Inches(0.65), Inches(y), Inches(7.15), Inches(0.56))
        add_textbox(slide, Inches(0.82), Inches(y + 0.12), Inches(3.1), Inches(0.32), k, font_size=12.5, bold=True, color=NAVY)
        add_textbox(slide, Inches(3.85), Inches(y + 0.12), Inches(3.82), Inches(0.32), v, font_size=12.5, bold=True, color=GREEN_BADGE, align=PP_ALIGN.RIGHT)

    # Right: Honest DL Benchmark Status
    add_textbox(slide, Inches(8.1), Inches(1.15), Inches(4.55), Inches(0.4), "Deep-Learning Benchmark Status", font_size=17, bold=True, color=NAVY)
    add_card(slide, Inches(8.1), Inches(1.62), Inches(4.55), Inches(3.45), fill_color=AMBER_BG, border_color=AMBER_BORDER, border_pt=1.5)
    add_textbox(slide, Inches(8.32), Inches(1.8), Inches(4.1), Inches(0.38), "NOT EVALUATED (Honest Reporting)", font_size=14.5, bold=True, color=AMBER_BORDER)
    add_bullets(
        slide,
        Inches(8.32),
        Inches(2.28),
        Inches(4.1),
        Inches(2.6),
        [
            "YOLO: Precision, Recall, F1, mAP@0.5, mAP@0.5:0.95 → TBD",
            "MNv4-Conv-M-FPN: mIoU, Dice, Boundary F1 (2 px tol.) → TBD",
            "No artificial accuracy percentages are fabricated.",
        ],
        font_size=13,
        space_after=8,
    )

    add_card(slide, Inches(8.1), Inches(5.25), Inches(4.55), Inches(1.62), fill_color=GREEN_BG, border_color=GREEN_BADGE, border_pt=1.2)
    add_textbox(slide, Inches(8.32), Inches(5.4), Inches(4.1), Inches(0.35), "Training Ready", font_size=14.5, bold=True, color=GREEN_BADGE)
    add_textbox(
        slide,
        Inches(8.32),
        Inches(5.8),
        Inches(4.1),
        Inches(0.95),
        "Run train_yolo.py and train_mnv4_fpn.py on annotated ground-truth datasets to populate benchmark metrics.",
        font_size=12.5,
        color=DARK_TEXT,
    )


def build_slide_13(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide)
    add_header(slide, "Potential Applications, Limitations & Future Work", 13)

    add_card(slide, Inches(0.65), Inches(1.25), Inches(5.85), Inches(5.55))
    add_textbox(slide, Inches(0.9), Inches(1.45), Inches(5.35), Inches(0.4), "Potential Applications", font_size=18, bold=True, color=NAVY)
    add_bullets(
        slide,
        Inches(0.9),
        Inches(2.0),
        Inches(5.35),
        Inches(4.5),
        [
            ("Environmental Monitoring", "Automated microscopic screening of marine, freshwater, and sediment samples."),
            ("Water-Quality Research", "Consistent morphological profiling (Spheres, Fragments, Fibres, Films, Foams) across labs."),
            ("Laboratory Workflows", "Eliminates repetitive manual counting with auditable RBAC, job tracking, and PDF/CSV reports."),
            ("Academic Benchmarking", "Reproducible testbed for comparing YOLO + FPN segmentation architectures."),
        ],
        font_size=14,
        space_after=14,
    )

    add_card(slide, Inches(6.85), Inches(1.25), Inches(5.85), Inches(5.55), fill_color=WHITE, border_color=TEAL, border_pt=1.5)
    add_textbox(slide, Inches(7.1), Inches(1.45), Inches(5.35), Inches(0.4), "Limitations & Future Scope", font_size=18, bold=True, color=TEAL)
    add_bullets(
        slide,
        Inches(7.1),
        Inches(2.0),
        Inches(5.35),
        Inches(4.5),
        [
            ("Ground-Truth Training & Ablations", "Train on large annotated microplastic datasets and run ablations on P2 fusion, boundary loss, and class-aware augmentation."),
            ("Classical CV Boundaries", "Heuristic OpenCV classification is sensitive to overlapping particles and organic clutter compared to trained neural models."),
            ("Spectroscopic Confirmation", "Couple visual morphology with µ-FTIR or Raman spectra for polymer-type identification (PE, PP, PET, PS)."),
        ],
        font_size=14,
        space_after=14,
    )


def build_slide_14(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, WHITE)

    top_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), SLIDE_W, Inches(0.18))
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = NAVY
    top_bar.line.fill.background()

    add_textbox(
        slide,
        Inches(1.0),
        Inches(2.4),
        Inches(11.33),
        Inches(1.1),
        "Thank You!",
        font_size=48,
        bold=True,
        color=NAVY,
        align=PP_ALIGN.CENTER,
    )
    add_textbox(
        slide,
        Inches(1.0),
        Inches(3.6),
        Inches(11.33),
        Inches(0.6),
        "Any Queries?",
        font_size=22,
        bold=False,
        color=TEAL,
        align=PP_ALIGN.CENTER,
    )

    info = add_card(slide, Inches(2.6), Inches(4.65), Inches(8.13), Inches(1.45), fill_color=CARD_BG, border_color=CARD_BORDER)
    tf = info.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p1 = tf.paragraphs[0]
    p1.text = "Department of Artificial Intelligence And Data Science · SRGEC, Gudlavalleru"
    p1.font.name = FONT_NAME
    p1.font.size = Pt(14)
    p1.font.bold = True
    p1.font.color.rgb = NAVY
    p1.alignment = PP_ALIGN.CENTER
    p1.space_after = Pt(6)

    p2 = tf.add_paragraph()
    p2.text = "Repository: https://github.com/Sumanth071/microplastic"
    p2.font.name = FONT_NAME
    p2.font.size = Pt(13)
    p2.font.color.rgb = MUTED_TEXT
    p2.alignment = PP_ALIGN.CENTER

    bot_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(7.32), SLIDE_W, Inches(0.18))
    bot_bar.fill.solid()
    bot_bar.fill.fore_color.rgb = TEAL
    bot_bar.line.fill.background()


def main():
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    build_slide_1(prs)
    build_slide_2(prs)
    build_slide_3(prs)
    build_slide_4(prs)
    build_slide_5(prs)
    build_slide_6(prs)
    build_slide_7(prs)
    build_slide_8(prs)
    build_slide_9(prs)
    build_slide_10(prs)
    build_slide_11(prs)
    build_slide_12(prs)
    build_slide_13(prs)
    build_slide_14(prs)

    prs.save(str(OUT_PPTX))
    print(f"Saved {len(prs.slides)} slides to {OUT_PPTX}")


if __name__ == "__main__":
    main()
