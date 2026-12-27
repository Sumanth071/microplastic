from typing import Dict, List, Tuple

# Microplastic morphological classes (strictly matching specification)
PARTICLE_CLASSES: List[str] = ["Sphere", "Fragment", "Fibre", "Film", "Foam"]

CLASS_ID_TO_NAME: Dict[int, str] = {
    0: "Background",
    1: "Sphere",
    2: "Fragment",
    3: "Fibre",
    4: "Film",
    5: "Foam",
}

CLASS_NAME_TO_ID: Dict[str, int] = {v: k for k, v in CLASS_ID_TO_NAME.items()}

# Consistent visualization colors (RGB and Hex)
CLASS_COLORS_RGB: Dict[str, Tuple[int, int, int]] = {
    "Background": (0, 0, 0),
    "Sphere": (239, 68, 68),       # Red
    "Fragment": (59, 130, 246),    # Blue
    "Fibre": (234, 179, 8),        # Yellow
    "Film": (34, 197, 94),         # Green
    "Foam": (168, 85, 247),        # Purple
}

CLASS_COLORS_HEX: Dict[str, str] = {
    "Background": "#000000",
    "Sphere": "#EF4444",
    "Fragment": "#3B82F6",
    "Fibre": "#EAB308",
    "Film": "#22C55E",
    "Foam": "#A855F7",
}

# Roles
ROLE_SUPER_ADMIN = "SUPER_ADMIN"
ROLE_LAB_ADMIN = "LABORATORY_ADMIN"
ROLE_RESEARCHER = "RESEARCHER"
ROLE_LAB_TECHNICIAN = "LAB_TECHNICIAN"
ROLE_VIEWER = "VIEWER"

ALL_ROLES = [
    ROLE_SUPER_ADMIN,
    ROLE_LAB_ADMIN,
    ROLE_RESEARCHER,
    ROLE_LAB_TECHNICIAN,
    ROLE_VIEWER,
]

# Granular permission codes
PERMISSIONS: List[Tuple[str, str]] = [
    ("users:read", "View user accounts"),
    ("users:write", "Create, update, deactivate users"),
    ("users:delete", "Delete user accounts"),
    ("labs:read", "View laboratories"),
    ("labs:write", "Manage laboratories"),
    ("projects:read", "View research projects"),
    ("projects:write", "Create and update research projects"),
    ("projects:delete", "Delete research projects"),
    ("samples:read", "View microscopic samples"),
    ("samples:write", "Register and update samples"),
    ("samples:delete", "Delete samples"),
    ("images:read", "View uploaded microscopic images"),
    ("images:upload", "Upload microscopic images"),
    ("images:delete", "Delete uploaded images"),
    ("analysis:read", "View analysis results"),
    ("analysis:run", "Execute live or demo image analysis"),
    ("analysis:delete", "Delete analysis records"),
    ("models:read", "View AI model configurations and evaluations"),
    ("models:write", "Manage AI model configurations"),
    ("demo:read", "View and run demo datasets"),
    ("demo:manage", "Create, edit, delete, and reset demo datasets"),
    ("reports:read", "View and download reports"),
    ("reports:generate", "Generate scientific PDF and CSV reports"),
    ("reports:delete", "Delete reports"),
    ("analytics:read", "View dashboard and analytics"),
    ("audit:read", "View system audit logs"),
    ("settings:manage", "Manage application settings"),
]

ROLE_PERMISSION_MAP: Dict[str, List[str]] = {
    ROLE_SUPER_ADMIN: [code for code, _ in PERMISSIONS],
    ROLE_LAB_ADMIN: [
        "users:read",
        "users:write",
        "labs:read",
        "projects:read",
        "projects:write",
        "projects:delete",
        "samples:read",
        "samples:write",
        "samples:delete",
        "images:read",
        "images:upload",
        "images:delete",
        "analysis:read",
        "analysis:run",
        "analysis:delete",
        "models:read",
        "demo:read",
        "reports:read",
        "reports:generate",
        "reports:delete",
        "analytics:read",
    ],
    ROLE_RESEARCHER: [
        "labs:read",
        "projects:read",
        "projects:write",
        "projects:delete",
        "samples:read",
        "samples:write",
        "images:read",
        "images:upload",
        "images:delete",
        "analysis:read",
        "analysis:run",
        "models:read",
        "demo:read",
        "reports:read",
        "reports:generate",
        "analytics:read",
    ],
    ROLE_LAB_TECHNICIAN: [
        "labs:read",
        "projects:read",
        "samples:read",
        "samples:write",
        "images:read",
        "images:upload",
        "analysis:read",
        "analysis:run",
        "demo:read",
        "reports:read",
        "reports:generate",
        "analytics:read",
    ],
    ROLE_VIEWER: [
        "labs:read",
        "projects:read",
        "samples:read",
        "images:read",
        "analysis:read",
        "models:read",
        "demo:read",
        "reports:read",
        "analytics:read",
    ],
}

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".tif", ".tiff"}
ALLOWED_IMAGE_MIME_TYPES = {
    "image/jpeg",
    "image/png",
    "image/tiff",
    "image/x-tiff",
    "application/octet-stream",
}
