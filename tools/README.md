# Mac housekeeping tools

Max saves new patches with Max's creator code, `max2`. A Max standalone that
keeps that code, or that advertises Max's document types, can be chosen by
macOS to open those patches, so they open in FX Patcher instead of Max 9.

- `fix_app_code.py APP CODE` gives one standalone its own four-letter creator
  code on a staged, re-signed copy. The packager (`package_handoff.py`) already
  does this for FX Patcher (`FXPt`).
- `clean_max_apps.py` is the one-time cleanup for this Mac: it trashes the
  superseded FX Patcher 13.2.1 and Field Kit 0.8.25 (both advertise Max file
  types), installs FX Patcher 13.2.2 as `/Applications/FX Patcher.app`, gives
  Max Looper (`MxLp`) and Field Kit 0.8.27 (`FKit`) their own codes, and makes
  Max the default for Max's file types. It shows its plan and asks before doing
  anything, and only moves things to the Trash.

Run with FX Patcher, Max Looper and Field Kit quit:

    python3 tools/clean_max_apps.py
