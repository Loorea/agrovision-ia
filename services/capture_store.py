import os
from typing import List

from services.config import CAPTURES_DIR


def list_captures(limit: int = 20) -> List[str]:
    """Return URL paths of the most recent capture images."""
    if not os.path.exists(CAPTURES_DIR):
        return []
    files = sorted(
        [f for f in os.listdir(CAPTURES_DIR) if f.lower().endswith((".jpg", ".jpeg", ".png"))],
        reverse=True,
    )
    return [f"/static/captures/{f}" for f in files[:limit]]
