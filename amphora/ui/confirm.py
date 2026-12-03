"""Confirmation dialog for banning a song or marking it "Tired"."""

from __future__ import annotations

import gi

gi.require_version("Adw", "1")
from gi.repository import Adw  # noqa: E402

from ..feedback import confirmation_for
from ..pandora import Song

CONFIRM_RESPONSE = "confirm"
CANCEL_RESPONSE = "cancel"


def build_feedback_dialog(kind: str, song: Song) -> Adw.AlertDialog:
    """An alert asking the user to confirm *kind* feedback for *song*.

    Emits ``response`` with ``CONFIRM_RESPONSE`` or ``CANCEL_RESPONSE``
    (Escape / closing counts as cancel).
    """
    text = confirmation_for(kind, song)
    dialog = Adw.AlertDialog(heading=text.heading, body=text.body)
    dialog.add_response(CANCEL_RESPONSE, "_Cancel")
    dialog.add_response(CONFIRM_RESPONSE, text.confirm_label)
    dialog.set_response_appearance(
        CONFIRM_RESPONSE,
        Adw.ResponseAppearance.DESTRUCTIVE
        if text.destructive
        else Adw.ResponseAppearance.SUGGESTED,
    )
    # Enter confirms "Tired", but never the destructive "Ban".
    dialog.set_default_response(
        CANCEL_RESPONSE if text.destructive else CONFIRM_RESPONSE
    )
    dialog.set_close_response(CANCEL_RESPONSE)
    return dialog
