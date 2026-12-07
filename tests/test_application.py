"""Keyboard shortcuts registered by the application."""

from .gtk_support import require_adw


def _app_with_actions():
    Adw = require_adw()
    from amphora.application import AmphoraApplication

    # A bare Adw.Application avoids AmphoraApplication's config/keyring setup.
    app = Adw.Application(application_id="net.kndy.AmphoraTest")
    AmphoraApplication._setup_actions(app)
    return app


def test_ctrl_w_closes_the_window():
    app = _app_with_actions()
    assert app.get_accels_for_action("window.close") == ["<Control>w"]


def test_existing_shortcuts_kept():
    app = _app_with_actions()
    assert app.get_accels_for_action("app.quit") == ["<Control>q"]
    assert app.get_accels_for_action("win.toggle-mini") == ["<Control>m"]


def test_window_close_action_closes_a_window():
    require_adw()
    from gi.repository import GLib, Gtk

    win = Gtk.Window()
    win.present()
    closed = []
    win.connect("close-request", lambda *_: closed.append(True) or False)
    assert win.activate_action("window.close", None)
    ctx = GLib.MainContext.default()
    while ctx.pending():
        ctx.iteration(False)
    assert closed == [True]
