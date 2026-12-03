# Amphora

A modern **libadwaita** client for [Pandora Internet Radio](https://www.pandora.com),
built in the spirit of [Pithos](https://github.com/pithos/pithos) — but written
fresh for **GTK 4 / libadwaita** with Python.

<p align="center"><em>Sign in → pick a station → listen.</em></p>

## Screenshots

<p align="center">
  <img src="data/screenshots/now-playing.png" alt="Now playing" width="320">
  &nbsp;
  <img src="data/screenshots/mini-player.png" alt="Mini player" width="220">
</p>

<!-- Drop PNGs into data/screenshots/ with these names and they'll appear here. -->

## Features

- 🎵 Adaptive GTK4 / libadwaita interface that feels at home on modern GNOME
- 📻 Station list with QuickMix, instant switching
- ⏯️ Play / pause, skip, and album-art "now playing" view
- 👍 👎 ⏰ Love, ban, and *tired of this song* feedback to shape your stations (ban and tired ask before they act)
- 🎚️ Selectable audio quality (high / medium / low)
- 🔐 Password stored in the system keyring (libsecret), never on disk
- 🧵 All network I/O runs off the UI thread — the interface never freezes

## Install

The easiest way to run Amphora is the Flatpak release. It bundles everything
Amphora needs (GTK4, libadwaita, GStreamer, codecs), so it works the same on any
distribution.

1. **Make sure Flatpak is installed.** Most modern distros ship it; if not:

   ```bash
   sudo dnf install flatpak        # Fedora
   sudo apt install flatpak        # Debian/Ubuntu
   ```

2. **Download the latest release.** Grab `Amphora-vX.Y.Z.flatpak` from the
   [**Releases**](https://github.com/seankndy/amphora/releases/latest) page.

3. **Install it:**

   ```bash
   flatpak install --user Amphora-v0.1.0.flatpak
   ```

   (Use the filename you downloaded.) On first install, Flatpak automatically
   pulls the `org.gnome.Platform` runtime from [Flathub](https://flathub.org) if
   you don't already have it, so the machine just needs network access. If you've
   never used Flathub before, add it once with:

   ```bash
   flatpak remote-add --if-not-exists --user \
       flathub https://flathub.org/repo/flathub.flatpakrepo
   ```

4. **Run it:**

   ```bash
   flatpak run net.kndy.Amphora
   ```

   Amphora also shows up in your application menu like any other app.

To update, download the newer `Amphora-vX.Y.Z.flatpak` and run the same
`flatpak install` command again. To remove it:

```bash
flatpak uninstall --user net.kndy.Amphora
```

### What the sandbox can access

Amphora is granted exactly what it needs and nothing more: `network` (Pandora +
album art), `pulseaudio` (playback), `wayland`/`x11`/`dri` (UI), and D-Bus access
for the system keyring, desktop notifications, and MPRIS media-key control.

## Building from source

Prefer to run from a checkout, install with `pip`, or build the Flatpak
yourself? See [**BUILD.md**](BUILD.md) for distribution dependencies, the
build scripts, the protocol overview, and how to run the tests.

## Notes & limitations

- Amphora is an **independent** client and is not affiliated with or endorsed
  by Pandora Media. A valid Pandora account is required, and availability is
  subject to Pandora's terms and geographic restrictions.
- Pandora streams are not seekable; the progress bar is informational only.

## License

GPL-3.0-or-later, matching Pithos.

Amphora is not affiliated or endorsed by Pandora Media, LLC.
