from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BACKEND = REPO / "backend"
ASSISTANT_SRC = BACKEND / "kobi" / "src" / "kobi"
PORTAL_SRC = BACKEND / "portal" / "src" / "kobi_portal"
FOUNDATION_SRC = BACKEND / "foundation" / "src" / "kobi_foundation"
