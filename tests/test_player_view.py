"""The now-playing layout must not shift when album art loads or changes."""

import pytest

from amphora.pandora import Song

from .gtk_support import require_adw


def _texture(size):
    from gi.repository import Gdk, GdkPixbuf

    pb = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, size, size)
    pb.fill(0x336699FF)
    return Gdk.Texture.new_for_pixbuf(pb)


def _art_request(view, width):
    from gi.repository import Gtk

    art = view._art
    return (
        art.measure(Gtk.Orientation.HORIZONTAL, -1)[:2],
        art.measure(Gtk.Orientation.VERTICAL, width)[:2],
    )


@pytest.mark.parametrize("width", [320, 374, 484])
def test_art_size_is_the_same_with_or_without_a_cover(width):
    require_adw()
    from amphora.ui.player_view import PlayerView

    view = PlayerView()
    view.set_song(
        Song(track_token="t", title="T", artist="A", album="B", audio_url="u")
    )
    placeholder = _art_request(view, width)
    for size in (300, 500, 1080):
        view.set_art(_texture(size))
        assert _art_request(view, width) == placeholder, size
    view.set_art(None)
    assert _art_request(view, width) == placeholder
