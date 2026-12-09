"""Recovering from expired Pandora stream URLs (the "Forbidden" skip loop)."""

import http.server
import threading
import time

import pytest

from amphora.pandora import Song
from amphora.pandora.client import PandoraClient
from amphora.pandora.models import SONG_URL_LIFETIME

from .gtk_support import require_adw

# --- Song expiry and playlist timestamps (no GTK) -----------------------------


def _song(title="S", fetched_at=None):
    return Song(
        track_token=title, title=title, artist="A", album="B",
        audio_url=f"http://example.invalid/{title}",
        fetched_at=time.time() if fetched_at is None else fetched_at,
    )


def test_song_expiry():
    now = 1_000_000.0
    assert not _song(fetched_at=now).is_expired(now)
    assert not _song(fetched_at=now - SONG_URL_LIFETIME + 1).is_expired(now)
    assert _song(fetched_at=now - SONG_URL_LIFETIME).is_expired(now)
    # Songs without a fetch time (built elsewhere) are never considered stale.
    assert not _song(fetched_at=0.0).is_expired(now)


def test_get_playlist_stamps_fetch_time(monkeypatch):
    client = PandoraClient()
    item = {
        "songName": "Song", "artistName": "Artist", "albumName": "Album",
        "trackToken": "tok",
        "audioUrlMap": {"highQuality": {"audioUrl": "http://x/a", "bitrate": "64", "encoding": "aacplus"}},
    }
    monkeypatch.setattr(client, "_request", lambda *_a, **_k: {"items": [item, {"adToken": "ad"}]})
    before = time.time()
    songs = client.get_playlist("station")
    assert len(songs) == 1
    assert before <= songs[0].fetched_at <= time.time()


def test_forbidden_text_detection():
    from amphora.stream_errors import is_forbidden_text

    assert is_forbidden_text("Forbidden", None)
    assert is_forbidden_text("Not Authorized", "")
    assert is_forbidden_text("Could not read", "... (403), URL: http://...")
    assert not is_forbidden_text("Not Found", "(404)")
    assert not is_forbidden_text("Internal data stream error.", None)


# --- the real GStreamer player against an HTTP server that answers 403 --------


@pytest.mark.parametrize("status,forbidden", [(403, True), (404, False)])
def test_player_reports_http_403_as_forbidden(status, forbidden):
    require_adw()
    from gi.repository import GLib

    from amphora.player import Player

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_error(status)

        def log_message(self, *_args):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        player = Player()
        errors = []
        loop = GLib.MainLoop()
        player.connect("error", lambda _p, msg, fb: (errors.append((msg, fb)), loop.quit()))
        GLib.timeout_add_seconds(10, loop.quit)
        player.load(f"http://127.0.0.1:{server.server_port}/song.mp3")
        loop.run()
        player.stop()
    finally:
        server.shutdown()
    assert errors, "no error emitted"
    assert errors[0][1] is forbidden, errors


# --- window recovery logic ----------------------------------------------------


class _Player:
    def __init__(self):
        self.state, self.loaded = "stopped", []

    @property
    def is_playing(self):
        return self.state == "playing"

    def load(self, uri, autoplay=True):
        self.loaded.append(uri)
        self.state = "playing"

    def play(self):
        self.state = "playing"

    def pause(self):
        self.state = "paused"

    def stop(self):
        self.state = "stopped"


class _View:
    def __getattr__(self, _name):
        return lambda *a, **k: None


def _window(monkeypatch):
    require_adw()
    from amphora.ui import window

    fetches = []  # (fetch_fn, done, failed) awaiting completion
    monkeypatch.setattr(
        window, "run_async",
        lambda fn, *args, on_success=None, on_error=None: fetches.append((fn, args, on_success, on_error)),
    )
    timeouts = []
    monkeypatch.setattr(window.GLib, "timeout_add", lambda _ms, fn, *a: timeouts.append((fn, a)))

    W = window.AmphoraWindow
    names = ["_refill_queue", "_drop_expired", "_play_next", "_play_pause",
             "_resume", "_on_player_error", "_advance_after_error", "_skip"]

    class Fake:
        pass

    for n in names:
        setattr(Fake, n, getattr(W, n))
    w = Fake()
    w._queue, w._current = [], None
    w._current_station = type("St", (), {"token": "st1"})()
    w._refilling = w._play_after_refill = w._stalled = False
    w._error_streak = 0
    w.player = _Player()
    w._player_view = w._mini_view = _View()
    w._mpris = None
    w._notify_now_playing = w._load_art = lambda *a: None
    w.toasts = []
    w._toast = w.toasts.append
    w.config = type("C", (), {"get": staticmethod(lambda k: "high")})()
    w._with_relogin = lambda f, *a: f(*a)
    w.client = None
    w._on_api_error = lambda exc: (_ for _ in ()).throw(exc)
    w.fetches, w.timeouts = fetches, timeouts
    return w


def _deliver(w, songs):
    """Complete the oldest pending playlist fetch with ``songs``."""
    _fn, _args, done, _failed = w.fetches.pop(0)
    done(songs)


def _error(w, message, forbidden):
    """Simulate a GStreamer error: the real Player stops itself, then emits."""
    w.player.stop()
    w._on_player_error(None, message, forbidden)


def _fire_timeouts(w):
    while w.timeouts:
        fn, args = w.timeouts.pop(0)
        fn(*args)


def test_forbidden_error_fetches_fresh_songs_instead_of_looping(monkeypatch):
    w = _window(monkeypatch)
    old = time.time() - 100  # not yet "expired" by age: only the 403 says so
    w._queue = [_song(f"old{i}", old) for i in range(4)]
    w._play_next()
    assert w._current.title == "old0"
    w.fetches.clear()  # (the low-queue refill isn't relevant here)
    w._refilling = False

    _error(w, "Forbidden", True)
    assert w._queue == []  # the whole stale batch is dropped, not tried one by one
    assert w.toasts == ["Song link expired — loading fresh songs."]
    _fire_timeouts(w)
    assert len(w.fetches) == 1  # one fresh playlist fetch
    fresh = [_song("new0"), _song("new1"), _song("new2"), _song("new3")]
    _deliver(w, fresh)
    assert w._current.title == "new0"
    assert w.player.loaded[-1].endswith("/new0")


def test_newer_songs_survive_a_forbidden_error(monkeypatch):
    w = _window(monkeypatch)
    w._current = _song("cur", time.time() - 100)
    newer = _song("newer", time.time())
    w._queue = [_song("same", w._current.fetched_at), newer]
    _error(w, "Forbidden", True)
    assert w._queue == [newer]


def test_expired_queue_is_skipped_before_playing(monkeypatch):
    w = _window(monkeypatch)
    w._queue = [_song("stale", time.time() - SONG_URL_LIFETIME - 5)]
    w._play_next()
    assert w._current is None and w.player.loaded == []
    _deliver(w, [_song("fresh")])
    assert w._current.title == "fresh"


def test_resuming_a_long_paused_song_moves_on_to_fresh_songs(monkeypatch):
    w = _window(monkeypatch)
    w._current = _song("paused", time.time() - SONG_URL_LIFETIME - 60)
    w._queue = [_song("also-stale", w._current.fetched_at)]
    w.player.state = "paused"
    w._play_pause()
    assert "fresh songs" in w.toasts[0]
    _deliver(w, [_song("fresh")])
    assert w._current.title == "fresh"


def test_resuming_a_recent_pause_just_resumes(monkeypatch):
    w = _window(monkeypatch)
    w._current = _song("paused")
    w.player.state = "paused"
    w._play_pause()
    assert w.player.state == "playing" and w.player.loaded == [] and w.fetches == []


def test_repeated_errors_stop_instead_of_cycling_forever(monkeypatch):
    w = _window(monkeypatch)
    w._queue = [_song(f"s{i}") for i in range(10)]
    w._play_next()
    for _ in range(5):
        _error(w, "Internal data stream error.", False)
        _fire_timeouts(w)
    played = [u.rsplit("/", 1)[1] for u in w.player.loaded]
    assert played == ["s0", "s1", "s2"]  # gave up after 3 in a row
    assert w._stalled and "Press play" in w.toasts[-1]
    w._play_pause()  # the user tries again
    assert not w._stalled and w.player.loaded[-1].endswith("/s3")


def test_stale_error_timer_does_not_skip_a_song_the_user_already_skipped_to(monkeypatch):
    w = _window(monkeypatch)
    w._queue = [_song("a"), _song("b"), _song("c")]
    w._play_next()
    _error(w, "oops", False)
    w._skip()  # user skips to "b" before the auto-skip timer fires
    _fire_timeouts(w)
    assert w._current.title == "b"


def test_play_request_during_a_running_fetch_is_not_dropped(monkeypatch):
    w = _window(monkeypatch)
    w._refill_queue()  # background top-up in flight
    w._play_next()  # queue empty: asks to play when songs arrive
    assert len(w.fetches) == 1  # no second fetch...
    _deliver(w, [_song("x")])
    assert w._current.title == "x"  # ...but the play request was honoured


def test_station_change_during_fetch_refetches_for_new_station(monkeypatch):
    w = _window(monkeypatch)
    w._refill_queue(then_play=True)  # fetch for st1
    w._current_station = type("St", (), {"token": "st2"})()  # user switched
    _deliver(w, [_song("from-st1")])
    assert w._current is None and len(w.fetches) == 1  # refetching for st2
    _deliver(w, [_song("from-st2")])
    assert w._current.title == "from-st2"
