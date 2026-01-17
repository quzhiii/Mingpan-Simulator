"""Path configuration - Independent of cwd

Phase 1.5+ Specification:
- DATA_DIR: Package installation path (read-only data files)
- SAVES_DIR: User home directory (writable save files)
"""

from pathlib import Path
import platform
import os
from typing import Optional


def get_package_data_dir() -> Path:
    """
    Get package data directory (read-only)

    Priority:
    1. Dev environment: data/ under project root
    2. Installation environment: data/ under package path
    """
    # Try dev environment first (find project root from current file)
    current_file = Path(__file__).resolve()
    project_root = current_file.parent.parent.parent.parent  # src/xianxia/cli -> project root
    dev_data_dir = project_root / "data"

    if dev_data_dir.exists():
        return dev_data_dir

    # Production environment: use package installation path
    # src/xianxia -> data
    package_dir = current_file.parent.parent.parent  # src/xianxia
    pkg_data_dir = package_dir / "data"

    if pkg_data_dir.exists():
        return pkg_data_dir

    # Fallback: return data under project root (even if not exists)
    return dev_data_dir


def get_user_saves_dir() -> Path:
    """
    Get user save directory (writable)

    Cross-platform paths:
    - Windows: USERPROFILE/xianxia/saves/
    - macOS: ~/Library/Application Support/xianxia/saves/
    - Linux: ~/.local/share/xianxia/saves/
    """
    system = platform.system()

    if system == "Windows":
        base = Path(os.path.expandvars("%USERPROFILE%"))
        saves_dir = base / "xianxia" / "saves"
    elif system == "Darwin":  # macOS
        base = Path.home()
        saves_dir = base / "Library" / "Application Support" / "xianxia" / "saves"
    else:  # Linux and others
        base = Path.home()
        saves_dir = base / ".local" / "share" / "xianxia" / "saves"

    # Ensure directory exists
    saves_dir.mkdir(parents=True, exist_ok=True)
    return saves_dir


def get_cities_csv_path() -> Path:
    """Get cities data file path"""
    return get_package_data_dir() / "cities_latlon.csv"


# Global path constants (lazy initialization)
_DATA_DIR: Optional[Path] = None
_SAVES_DIR: Optional[Path] = None


def get_data_dir() -> Path:
    """Get data directory (cached version)"""
    global _DATA_DIR
    if _DATA_DIR is None:
        _DATA_DIR = get_package_data_dir()
    return _DATA_DIR


def get_saves_dir() -> Path:
    """Get saves directory (cached version)"""
    global _SAVES_DIR
    if _SAVES_DIR is None:
        _SAVES_DIR = get_user_saves_dir()
    return _SAVES_DIR
