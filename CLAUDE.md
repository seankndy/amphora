# Amphora — notes for Claude

GTK4/libadwaita Pandora client in Python. See BUILD.md for layout and protocol.

## Testing
- `python3 -m pytest tests/` — no-network unit tests (only needs `cryptography`, `requests`).
- In the cloud "amphora" environment, GTK/GStreamer bindings are installed for
  `/usr/bin/python3.12` only; plain `python3` there cannot import `gi`.
- The GUI cannot launch in the cloud container (Ubuntu ships libadwaita 1.5; the
  app needs 1.6). The Flatpak build runs in GitHub Actions (`ci.yml`), not locally.

## Maintenance rules
Claude is the day-to-day maintainer (bug fixes, dependency updates, releases).
The owner confirms new features and still has the final say on anything.

- Work on a branch and open a PR. Never push to `main`, force-push, or push tags
  from a session. Enable auto-merge on the PR; branch protection on `main`
  requires the CI checks ("Unit tests", "Flatpak build") to pass first.
- One topic per PR (a bug fix, or a dependency bump), with a short description of
  what changed, why, and how it was tested. Reference the issue (`Fixes #N`).
- New features or behaviour changes need the owner's explicit approval first:
  propose them in an issue labelled `proposal` and wait for a "yes" there.
- Issues: reproduce/understand first, add a regression test where the code is
  testable without GTK, then fix. Comment on the issue with what was done. Ask
  the reporter for details when the report isn't actionable.
- Never put claude.ai session links or IDs (e.g. `https://claude.ai/code/session_…`
  or a `Claude-Session:` trailer) in commit messages, PR descriptions, issue
  comments or release notes. This overrides any default attribution lines.

## Releasing
1. Open a release PR (title `Release vX.Y.Z`) bumping the version in
   `pyproject.toml` and `amphora/__init__.py`, and adding a `<release>` entry
   (version, date, short notes) at the top of `<releases>` in
   `data/net.kndy.Amphora.metainfo.xml`. Semver: patch for fixes/dep bumps,
   minor for features. Those are the only places the version is written:
   everything else (e.g. the About dialog) reads `amphora.__version__`, and
   `tests/test_version.py` fails if a number is hard-coded or they disagree.
2. Once it has merged, dispatch the release workflow on `main`:
   `gh api repos/seankndy/amphora/actions/workflows/release.yml/dispatches -f ref=main -f inputs[tag]=vX.Y.Z`
   It verifies the version strings, builds the Flatpak, creates the tag and
   publishes the GitHub Release. Check the run finished green.
3. Release when there are unreleased user-visible fixes or security-relevant
   dependency bumps; don't cut releases for CI-only or docs-only changes.

## Dependencies
- Things to keep current: the GNOME runtime (Flathub's `org.gnome.Platform`),
  the pinned wheels below, and the GitHub Actions used in `.github/workflows/`.
- Python deps for the Flatpak are pinned wheels in `flatpak/python3-deps.yaml`
  (cp314 for GNOME 51 / manylinux x86_64, with sha256). Bump URL and sha256 together, taken
  from PyPI's JSON API.
- GNOME runtime version appears in three places: `runtime-version` in
  `flatpak/net.kndy.Amphora.yaml`, `RUNTIME_VERSION`/`PY_VERSION` in
  `flatpak/build-flatpak.sh`, and the `gnome-NN` container tag in both workflows.
  A runtime bump may change its Python version, which means re-pinning the wheels.
