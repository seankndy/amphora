# Amphora — notes for Claude

GTK4/libadwaita Pandora client in Python. See BUILD.md for layout and protocol.

## Testing
- `python3 -m pytest tests/` — no-network unit tests (only needs `cryptography`, `requests`).
- In the cloud "amphora" environment, GTK/GStreamer bindings are installed for
  `/usr/bin/python3.12` only; plain `python3` there cannot import `gi`.
- The GUI cannot launch in the cloud container (Ubuntu ships libadwaita 1.5; the
  app needs 1.6). The Flatpak build runs in GitHub Actions (`ci.yml`), not locally.

## Maintenance rules
- Work on a branch and open a PR. Never push to `main`, force-push, tag, or
  publish a release — the maintainer reviews and merges.
- One topic per PR (a bug fix, or a dependency bump), with a short description of
  what changed, why, and how it was tested.
- Python deps for the Flatpak are pinned wheels in `flatpak/python3-deps.yaml`
  (cp313 / manylinux x86_64, with sha256). Bump URL and sha256 together, taken
  from PyPI's JSON API.
- GNOME runtime version appears in three places: `runtime-version` in
  `flatpak/net.kndy.Amphora.yaml`, `RUNTIME_VERSION`/`PY_VERSION` in
  `flatpak/build-flatpak.sh`, and the `gnome-NN` container tag in both workflows.
  A runtime bump may change its Python version, which means re-pinning the wheels.
