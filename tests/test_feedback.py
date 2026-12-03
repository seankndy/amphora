"""Tests for the Ban / Tired confirmation dialogs."""

import os

import pytest

from amphora.feedback import BAN, TIRED, confirmation_for
from amphora.pandora import Song


def _song(title="Hey Jude", artist="The Beatles") -> Song:
    return Song(
        track_token="t", title=title, artist=artist, album="1", audio_url="u"
    )


def test_ban_wording_names_song_and_is_destructive():
    c = confirmation_for(BAN, _song())
    assert c.heading == "Ban This Song?"
    assert "“Hey Jude” by The Beatles" in c.body
    assert "never" in c.body and "station" in c.body
    assert c.destructive is True


def test_tired_wording_names_song_and_is_not_destructive():
    c = confirmation_for(TIRED, _song())
    assert c.heading == "Tired of This Song?"
    assert "“Hey Jude” by The Beatles" in c.body
    assert "month" in c.body
    assert c.destructive is False


def test_wording_without_artist_or_title():
    assert confirmation_for(TIRED, _song(artist="")).body.startswith("“Hey Jude” will")
    assert confirmation_for(BAN, _song(title=" ", artist="")).body.startswith(
        "This song will"
    )


def test_unknown_kind_rejected():
    with pytest.raises(ValueError):
        confirmation_for("love", _song())


# --- the real Adw.AlertDialog (needs PyGObject + libadwaita >= 1.5) ---------


def _adw():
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
        pytest.skip("Adw.AlertDialog needs libadwaita 1.5")
    if not Gtk.init_check():
        pytest.skip("display not usable")
    Adw.init()
    return Adw


@pytest.mark.parametrize("kind", [BAN, TIRED])
def test_dialog_has_cancel_and_confirm(kind):
    Adw = _adw()
    from amphora.ui.confirm import (
        CANCEL_RESPONSE,
        CONFIRM_RESPONSE,
        build_feedback_dialog,
    )

    text = confirmation_for(kind, _song())
    dialog = build_feedback_dialog(kind, _song())
    assert dialog.get_heading() == text.heading
    assert dialog.get_body() == text.body
    assert dialog.has_response(CANCEL_RESPONSE)
    assert dialog.has_response(CONFIRM_RESPONSE)
    assert dialog.get_response_label(CONFIRM_RESPONSE) == text.confirm_label
    assert dialog.get_close_response() == CANCEL_RESPONSE
    if kind == BAN:
        assert (
            dialog.get_response_appearance(CONFIRM_RESPONSE)
            == Adw.ResponseAppearance.DESTRUCTIVE
        )
        # Enter must not ban.
        assert dialog.get_default_response() == CANCEL_RESPONSE
    else:
        assert (
            dialog.get_response_appearance(CONFIRM_RESPONSE)
            == Adw.ResponseAppearance.SUGGESTED
        )
        assert dialog.get_default_response() == CONFIRM_RESPONSE


# --- window wiring: confirm sends, cancel doesn't, skip only the same song ---


class _FakeDialog:
    def __init__(self, kind, song):
        self.kind, self.song, self.handler = kind, song, None

    def connect(self, _signal, handler):
        self.handler = handler

    def present(self, _parent):
        pass


class _FakeWindow:
    """Stands in for AmphoraWindow; borrows its real feedback methods."""

    def __init__(self, song, station):
        self._current = song
        self._current_station = station
        self.sent, self.skips = [], 0

    def _send_rating(self, song, station, positive):
        self.sent.append(("ban", song, station, positive))

    def _send_tired(self, song):
        self.sent.append(("tired", song))

    def _skip(self):
        self.skips += 1

    def _on_api_error(self, exc):
        raise exc

    def _toast(self, message):
        pass


def _window_module(monkeypatch):
    _adw()
    from amphora.ui import window

    dialogs = []

    def fake_build(kind, song):
        dialogs.append(_FakeDialog(kind, song))
        return dialogs[-1]

    monkeypatch.setattr(window, "build_feedback_dialog", fake_build)
    return window, dialogs


@pytest.mark.parametrize("kind", [BAN, TIRED])
def test_window_cancel_sends_nothing(monkeypatch, kind):
    window, dialogs = _window_module(monkeypatch)
    w = _FakeWindow(_song(), object())
    window.AmphoraWindow._confirm_feedback(w, kind)
    assert len(dialogs) == 1 and dialogs[0].kind == kind
    dialogs[0].handler(dialogs[0], "cancel")
    assert w.sent == []


def test_window_confirm_ban_and_tired(monkeypatch):
    window, dialogs = _window_module(monkeypatch)
    song, station = _song(), object()
    w = _FakeWindow(song, station)
    window.AmphoraWindow._confirm_feedback(w, BAN)
    dialogs[-1].handler(dialogs[-1], "confirm")
    window.AmphoraWindow._confirm_feedback(w, TIRED)
    dialogs[-1].handler(dialogs[-1], "confirm")
    assert w.sent == [("ban", song, station, False), ("tired", song)]


def test_window_confirm_applies_to_song_shown_when_pressed(monkeypatch):
    window, dialogs = _window_module(monkeypatch)
    first, second = _song("First"), _song("Second")
    w = _FakeWindow(first, object())
    window.AmphoraWindow._confirm_feedback(w, TIRED)
    w._current = second  # playback moved on while the dialog was open
    dialogs[-1].handler(dialogs[-1], "confirm")
    assert w.sent == [("tired", first)]


def test_send_skips_only_if_song_still_playing(monkeypatch):
    window, _ = _window_module(monkeypatch)
    monkeypatch.setattr(window, "run_async", lambda *a, **k: None)
    first, second = _song("First"), _song("Second")
    w = _FakeWindow(second, object())
    window.AmphoraWindow._send_tired(w, first)
    window.AmphoraWindow._send_rating(w, first, object(), False)
    assert w.skips == 0
    window.AmphoraWindow._send_tired(w, second)
    window.AmphoraWindow._send_rating(w, second, object(), False)
    assert w.skips == 2


def test_no_dialog_without_a_song(monkeypatch):
    window, dialogs = _window_module(monkeypatch)
    window.AmphoraWindow._confirm_feedback(_FakeWindow(None, object()), TIRED)
    window.AmphoraWindow._confirm_feedback(_FakeWindow(_song(), None), BAN)
    assert dialogs == []
