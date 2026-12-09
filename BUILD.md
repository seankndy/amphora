# Building Amphora

This document covers running Amphora from source, building it with `pip`,
building the Flatpak yourself, the Pandora protocol, the project layout, and the
tests. If you just want to *use* Amphora, install the Flatpak release instead —
see [README.md](README.md).

## Requirements

These come from your distribution, not pip (they are GObject-introspection
bindings, not pure-Python wheels):

| Component | Notes |
|-----------|-------|
| Python ≥ 3.10 | |
| GTK 4 + libadwaita ≥ 1.6 | `Adw.Spinner` needs 1.6 (Ubuntu 24.04 ships 1.5 — too old) |
| PyGObject | `python3-gobject` |
| GStreamer 1.x | with `playbin`, `souphttpsrc`, and **AAC + MP3** decoders |
| `cryptography` | Blowfish ECB for the Pandora protocol |
| `requests` | HTTP transport |

On Fedora:

```bash
sudo dnf install python3-gobject gtk4 libadwaita \
    gstreamer1-plugins-good gstreamer1-plugins-bad-free \
    gstreamer1-plugins-ugly gstreamer1-libav \
    python3-cryptography python3-requests libsecret
```

On Debian/Ubuntu:

```bash
sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 \
    gstreamer1.0-plugins-good gstreamer1.0-plugins-bad \
    gstreamer1.0-plugins-ugly gstreamer1.0-libav \
    python3-cryptography python3-requests gir1.2-secret-1
```

## Running from a checkout

Without installing:

```bash
python3 run.py
```

Or install it:

```bash
pip install --user .
amphora
```

## Building the Flatpak

A Flatpak manifest lives in [`flatpak/`](flatpak/). It builds against
`org.gnome.Platform//50` (so it carries its own GTK4/libadwaita/GStreamer/
PyGObject) and bundles the only two non-runtime Python deps — `requests` and
`cryptography` — as pinned wheels in
[`flatpak/python3-deps.yaml`](flatpak/python3-deps.yaml).

```bash
sudo dnf install flatpak flatpak-builder    # or: apt install …
cd flatpak
./build-flatpak.sh                           # installs runtime, builds, installs app
flatpak run net.kndy.Amphora
```

The sandbox is granted exactly what Amphora needs: `network` (Pandora + art),
`pulseaudio` (playback), `wayland`/`x11`/`dri` (UI), and D-Bus access for the
keyring (`org.freedesktop.secrets`), notifications
(`org.freedesktop.Notifications`) and MPRIS media-key control
(`org.mpris.MediaPlayer2.Amphora`). AAC/MP3 decoding is provided by the GNOME
50 runtime itself (gst-libav / mpg123), so no extra codec extension is needed.

To target a different runtime, change `runtime-version` in
`net.kndy.Amphora.yaml`, then re-pin the wheels for that runtime's Python with
`./build-flatpak.sh --regen-deps` (the bundled set targets Python 3.13).

### Single-file bundle (move to another machine)

```bash
cd flatpak
./build-flatpak.sh --bundle        # produces net.kndy.Amphora.flatpak
```

Copy `net.kndy.Amphora.flatpak` to the other machine and install it:

```bash
flatpak install --user net.kndy.Amphora.flatpak
flatpak run net.kndy.Amphora
```

The bundle contains **only the app**, not the ~hundreds-of-MB GNOME runtime.
It embeds Flathub's address (`--runtime-repo`), so on first install Flatpak
pulls `org.gnome.Platform//50` from Flathub automatically — the target machine
needs `flatpak` and network access (or the runtime already installed). For a
fully offline target, also transfer the runtime once with
`flatpak create-usb` or by installing `org.gnome.Platform//50` there first.

### Automated releases

Pushing a `v*` tag triggers [`.github/workflows/release.yml`](.github/workflows/release.yml),
which builds the bundle in CI and publishes it as a GitHub Release asset
(`Amphora-<tag>.flatpak`):

```bash
git tag v0.1.0
git push origin v0.1.0
```

(Keep the workflow's `gnome-50` container tag in sync with `runtime-version`
in the manifest.)

## How it works

Amphora speaks Pandora's JSON API v5, the same protocol Pithos has used for
years:

1. **Partner login** with the built-in `android` partner credentials returns a
   partner token and an encrypted *sync time*; the client decrypts it (Blowfish)
   and keeps the clock offset.
2. **User login** sends your credentials in a Blowfish-ECB-encrypted,
   hex-encoded body and yields a user auth token.
3. Content calls (`user.getStationList`, `station.getPlaylist`,
   `station.addFeedback`, `user.sleepSong`) carry that token. Tracks are
   streamed with GStreamer's `playbin`.

### Project layout

```
amphora/
├── application.py        # Adw.Application, CSS + actions
├── config.py             # JSON settings + libsecret password storage
├── feedback.py           # wording for the Ban / Tired confirmations
├── geometry.py           # full/mini window sizes + restoring saved ones
├── stream_errors.py      # recognising "Forbidden" (expired stream) errors
├── player.py             # GStreamer playbin wrapper (GObject signals)
├── tasks.py              # run blocking work off the GTK main loop
├── pandora/
│   ├── crypt.py          # Blowfish ECB encrypt/decrypt
│   ├── client.py         # JSON API client (login, stations, playlist…)
│   └── models.py         # Station / Song value objects
└── ui/
    ├── window.py         # main window + session/queue orchestration
    ├── confirm.py        # Ban / Tired confirmation dialog
    ├── login.py          # sign-in view
    ├── player_view.py    # now-playing view
    └── style.css
```

## Tests

The protocol-critical code (crypto, parsing) has no-network unit tests:

```bash
python3 -m pytest tests/        # or: python3 tests/run.py
```

GTK-dependent tests (the confirmation dialogs) skip without PyGObject,
libadwaita ≥ 1.5 and a display; run them headless with
`xvfb-run python3 -m pytest tests/`.
