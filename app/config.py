"""Application configuration."""

from pathlib import Path

# Base paths
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
STORES_DIR = DATA_DIR / "stores"
VIEWS_DIR = DATA_DIR / "views"


def ensure_directories() -> None:
    """Ensure all required directories exist."""
    STORES_DIR.mkdir(parents=True, exist_ok=True)
    VIEWS_DIR.mkdir(parents=True, exist_ok=True)
