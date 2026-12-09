"""Classifying playback errors (kept free of GStreamer so it can be unit-tested)."""

from __future__ import annotations


def is_forbidden_text(message: str | None, debug: str | None) -> bool:
    """Whether a GStreamer error's text says the server refused the stream.

    souphttpsrc reports HTTP 401/403 as "Forbidden"/"Unauthorized" (and
    "403" in the debug string); its error code varies between versions.
    """
    text = f"{message or ''} {debug or ''}".lower()
    return any(
        word in text for word in ("forbidden", "unauthorized", "not authorized", " 403", "(403")
    )

