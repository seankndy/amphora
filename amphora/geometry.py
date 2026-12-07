"""Window sizes for the full and mini player, and restoring saved ones.

GTK-free so it can be unit-tested anywhere.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

# Saved sizes beyond this are treated as corrupt rather than honoured.
MAX_SIZE = 10000


@dataclass(frozen=True, slots=True)
class Geometry:
    default_width: int
    default_height: int
    min_width: int
    min_height: int


NORMAL = Geometry(420, 720, 360, 520)
# The mini minimum is kept large enough that the controls never clip — the
# overlaid chrome doesn't contribute to the window's own size request.
MINI = Geometry(300, 300, 260, 240)

LAYOUTS = {"normal": NORMAL, "mini": MINI}


def restore_size(saved: Any, geom: Geometry) -> tuple[int, int]:
    """The size to open *geom*'s layout at, given the saved ``[w, h]`` value.

    Falls back to the layout's default for anything missing or malformed, and
    clamps to the layout's minimum (and :data:`MAX_SIZE`).
    """
    default = (geom.default_width, geom.default_height)
    if not isinstance(saved, (list, tuple)) or len(saved) != 2:
        return default
    try:
        w, h = int(saved[0]), int(saved[1])
    except (TypeError, ValueError):
        return default
    if isinstance(saved[0], bool) or isinstance(saved[1], bool):
        return default
    if w <= 0 or h <= 0 or w > MAX_SIZE or h > MAX_SIZE:
        return default
    return max(w, geom.min_width), max(h, geom.min_height)
