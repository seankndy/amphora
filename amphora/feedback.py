"""Wording for the confirmations shown before negative song feedback.

Kept free of GTK imports so it can be unit-tested anywhere; the dialog itself
is built in :mod:`amphora.ui.confirm`.
"""

from __future__ import annotations

from dataclasses import dataclass

from .pandora import Song

BAN = "ban"
TIRED = "tired"


@dataclass(frozen=True, slots=True)
class Confirmation:
    heading: str
    body: str
    confirm_label: str
    destructive: bool


def _describe(song: Song) -> str:
    title = song.title.strip()
    artist = song.artist.strip()
    if title and artist:
        return f"“{title}” by {artist}"
    if title:
        return f"“{title}”"
    return "This song"


def confirmation_for(kind: str, song: Song) -> Confirmation:
    """Return the dialog text for confirming *kind* (``BAN`` or ``TIRED``)."""
    who = _describe(song)
    if kind == BAN:
        return Confirmation(
            heading="Ban This Song?",
            body=f"{who} will be skipped and never played on this station again.",
            confirm_label="_Ban",
            destructive=True,
        )
    if kind == TIRED:
        return Confirmation(
            heading="Tired of This Song?",
            body=f"{who} will be skipped and won’t play for about a month.",
            confirm_label="_Tired of It",
            destructive=False,
        )
    raise ValueError(f"unknown feedback kind: {kind!r}")
