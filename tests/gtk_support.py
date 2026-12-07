"""Shared gate for tests that need a real GTK 4 / libadwaita display."""

import os

import pytest


def require_adw():
    """Return ``Adw`` (initialised), or skip the test if GTK can't run."""
    # Touching GTK without a display can segfault, so check first.
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        pytest.skip("no display")
    try:
        import gi

        gi.require_version("Gtk", "4.0")
        gi.require_version("Adw", "1")
        from gi.repository import Adw, Gtk
    except (ValueError, ImportError):
        pytest.skip("GTK 4 / libadwaita not available")
    if (Adw.get_major_version(), Adw.get_minor_version()) < (1, 5):
        pytest.skip("needs libadwaita 1.5")
    if not Gtk.init_check():
        pytest.skip("display not usable")
    Adw.init()
    return Adw
