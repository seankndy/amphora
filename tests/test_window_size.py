"""Remembering the full and mini player window sizes."""

import pytest

from amphora.geometry import MAX_SIZE, MINI, NORMAL, restore_size

from .gtk_support import require_adw

# --- restore_size (no GTK) ---------------------------------------------------


def test_restore_size_defaults_when_nothing_saved():
    assert restore_size(None, NORMAL) == (420, 720)
    assert restore_size(None, MINI) == (300, 300)


def test_restore_size_uses_saved_value():
    assert restore_size([500, 900], NORMAL) == (500, 900)
    assert restore_size((280, 330), MINI) == (280, 330)


def test_restore_size_clamps_to_minimum():
    assert restore_size([100, 100], NORMAL) == (NORMAL.min_width, NORMAL.min_height)
    assert restore_size([100, 100], MINI) == (MINI.min_width, MINI.min_height)


@pytest.mark.parametrize(
    "bad",
    ["500x900", [500], [500, 900, 1], [0, 900], [-5, 900], ["a", 900],
     [MAX_SIZE + 1, 900], [True, 900], {"w": 500}],
)
def test_restore_size_ignores_garbage(bad):
    assert restore_size(bad, NORMAL) == (420, 720)


# --- window logic, on a real Gtk.Window --------------------------------------


class _Config:
    def __init__(self, **values):
        self.data = {
            "normal_size": None,
            "mini_size": None,
            "normal_maximized": False,
            **values,
        }
        self.saves = 0

    def get(self, key):
        return self.data.get(key)

    def set(self, key, value):
        self.data[key] = value

    def save(self):
        self.saves += 1


def _window(config, logged_in=True):
    require_adw()
    from gi.repository import Gtk

    from amphora.ui.window import AmphoraWindow

    class Window(Gtk.Window):
        _apply_layout = AmphoraWindow._apply_layout
        _remember_size = AmphoraWindow._remember_size
        _save_window_state = AmphoraWindow._save_window_state
        _on_close_request = AmphoraWindow._on_close_request

        def maximize(self):
            self.max_calls.append("max")

        def unmaximize(self):
            self.max_calls.append("unmax")

        def is_maximized(self):
            return self.fake_maximized

    w = Window()
    w.max_calls, w.fake_maximized = [], False
    w.config = config
    w.client = type("C", (), {"is_logged_in": logged_in})()
    w._header = Gtk.Box()
    w._stack = Gtk.Stack()
    w._stack.add_named(Gtk.Box(), "player")
    w._stack.add_named(Gtk.Box(), "mini")
    w._display_mode = "normal"
    # What AmphoraWindow.__init__ does for the initial (normal) layout.
    w._layout, w._size_saved = "normal", False
    w.set_default_size(*restore_size(config.get("normal_size"), NORMAL))
    w.connect("close-request", w._on_close_request)
    return w


def _switch(w, mode):
    w._display_mode = mode
    w._apply_layout()


def test_each_layout_keeps_its_own_size():
    config = _Config()
    w = _window(config)
    w.set_default_size(500, 860)  # the user resizes the full player
    _switch(w, "mini")
    assert config.data["normal_size"] == [500, 860]
    assert w.get_default_size() == (300, 300)  # mini default first time
    w.set_default_size(280, 340)  # the user resizes the mini player
    _switch(w, "normal")
    assert config.data["mini_size"] == [280, 340]
    assert w.get_default_size() == (500, 860)
    _switch(w, "mini")
    assert w.get_default_size() == (280, 340)


def test_saved_sizes_restored_on_next_launch():
    config = _Config(normal_size=[640, 900], mini_size=[320, 330])
    w = _window(config)
    assert w.get_default_size() == (640, 900)
    _switch(w, "mini")
    assert w.get_default_size() == (320, 330)


def test_closing_saves_the_current_layout_size():
    config = _Config()
    w = _window(config)
    w.present()  # GTK ignores close() on a window that was never shown
    _switch(w, "mini")
    w.set_default_size(310, 350)
    w.close()
    assert config.data["mini_size"] == [310, 350]
    assert config.saves >= 1


def test_quit_without_close_request_saves_once():
    config = _Config()
    w = _window(config)
    w.set_default_size(450, 750)
    w._save_window_state()  # what shutdown() does on Ctrl+Q
    w._save_window_state()
    assert config.data["normal_size"] == [450, 750]
    assert config.saves == 1


def test_same_layout_does_not_resize():
    # e.g. signing out and back in must not snap the window to the default.
    config = _Config()
    w = _window(config)
    w.set_default_size(555, 777)
    w._apply_layout()
    assert w.get_default_size() == (555, 777)


def test_maximized_full_player_round_trip():
    config = _Config()
    w = _window(config)
    w.fake_maximized = True
    _switch(w, "mini")
    assert config.data["normal_maximized"] is True
    assert w.max_calls == ["unmax"]  # mini is never maximized
    _switch(w, "normal")
    assert w.max_calls == ["unmax", "max"]
