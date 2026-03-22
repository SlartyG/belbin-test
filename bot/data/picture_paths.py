"""Пути к изображениям в папке `pictures/` в корне проекта."""

from __future__ import annotations

from pathlib import Path

# Корень проекта: родитель пакета `bot`
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
PICTURES_DIR = PROJECT_ROOT / "pictures"

IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp")


def _first_existing(paths: list[Path]) -> Path | None:
    for path in paths:
        if path.is_file():
            return path
    return None


def find_cover_image() -> Path | None:
    """Обложка теста: ищем типичные имена в `pictures/`."""
    names = [
        "cover",
        "belbin_cover",
        "oblozhka",
        "обложка",
    ]
    candidates: list[Path] = []
    for name in names:
        for ext in IMAGE_EXTENSIONS:
            candidates.append(PICTURES_DIR / f"{name}{ext}")
    return _first_existing(candidates)


def find_role_image(role_code: str) -> Path | None:
    """
    Картинка результата по коду роли (I, P, F, M, R, O, K, D).
    Ищем файлы вида `I.png`, `role_I.jpg`, `belbin_K.png` и т.п.
    """
    code = role_code.strip().upper()
    base_names = [
        code,
        f"role_{code}",
        f"belbin_{code}",
        f"роль_{code}",
    ]
    candidates: list[Path] = []
    for name in base_names:
        for ext in IMAGE_EXTENSIONS:
            candidates.append(PICTURES_DIR / f"{name}{ext}")
    return _first_existing(candidates)
