#!/usr/bin/env python3
"""One-time cleanup so new Max patches always open in Max 9.

Two things made FX Patcher (and other Max-built apps) grab new patches:
  * old standalones that advertise Max's document types (.maxpat, .maxhelp ...)
  * standalones that share Max's creator code 'max2'

This script, after showing its plan and asking once:
  1. moves superseded apps to the Trash (recoverable) after unregistering them:
       /Applications/FX Patcher.app            (13.2.1, claims Max files)
       /Applications/Field Kit/Field Kit v0.8.25  (claims Max files)
       FX Patcher (max2 backup).app            (left by the first fix)
  2. installs FX Patcher 13.2.2 (own code FXPt) as /Applications/FX Patcher.app
     and moves the rest of '/Applications/FX Patcher v13.2.2' to the Trash
  3. gives Max Looper (MxLp) and Field Kit 0.8.27 (FKit) their own codes
  4. makes Max the default app for Max's own file types

Run in Terminal with FX Patcher, Max Looper and Field Kit quit:
  python3 clean_max_apps.py
"""
import plistlib
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fix_app_code as fix  # noqa: E402

APPS = Path('/Applications')
OLD_FX = APPS / 'FX Patcher.app'
NEW_DIR = APPS / 'FX Patcher v13.2.2'
NEW_FX = NEW_DIR / 'FX Patcher.app'
OLD_FX_BACKUP = NEW_DIR / 'FX Patcher (max2 backup).app'
OLD_FIELDKIT = APPS / 'Field Kit' / 'Field Kit v0.8.25'
FIELDKIT = APPS / 'Field Kit' / 'Field Kit v0.8.27' / 'Field Kit.app'
LOOPER = APPS / 'Max Looper' / 'Max Looper.app'
MAX = APPS / 'Max.app'
MAX_TYPES = ['maxpat', 'maxhelp', 'maxproj', 'maxsnip', 'maxpresets', 'maxzip',
             'maxdict', 'maxtheme', 'maxpalette', 'mxt', 'mxb', 'gendsp', 'genexpr',
             'genjit', 'rnbopat', 'jitmtl']


def info(app):
    with (Path(app) / 'Contents/Info.plist').open('rb') as f:
        return plistlib.load(f)


def running(names):
    out = subprocess.run(['/bin/ps', '-axo', 'comm'], capture_output=True, text=True).stdout
    return [n for n in names if any(line.endswith('/' + n) for line in out.splitlines())]


def set_default_max_handler():
    bundle = info(MAX).get('CFBundleIdentifier')
    swift = '''
import Foundation
import CoreServices
import UniformTypeIdentifiers
let bundle = CommandLine.arguments[1] as CFString
for ext in CommandLine.arguments.dropFirst(2) {
    guard let type = UTType(filenameExtension: ext) else { print("  skip", ext); continue }
    let status = LSSetDefaultRoleHandlerForContentType(type.identifier as CFString, .all, bundle)
    print("  ." + ext, "->", bundle, status == noErr ? "ok" : "error \\(status)")
}
'''
    with tempfile.TemporaryDirectory(prefix='max-default.', dir='/private/tmp') as tmp:
        script = Path(tmp) / 'set_default.swift'
        script.write_text(swift)
        try:
            subprocess.run(['/usr/bin/swift', str(script), bundle, *MAX_TYPES], check=True)
        except (OSError, subprocess.CalledProcessError):
            print('  Could not set defaults automatically. In Finder: select a .maxpat,'
                  ' Get Info, Open with: Max, Change All.')


def main():
    busy = running(['FX Patcher', 'Max Looper', 'Field Kit'])
    if busy:
        raise SystemExit('Quit these first: ' + ', '.join(busy))
    if not NEW_FX.exists() and not (OLD_FX.exists() and info(OLD_FX).get('CFBundleShortVersionString') == '13.2.2'):
        raise SystemExit('FX Patcher 13.2.2 not found at ' + str(NEW_FX))

    trash = []
    if OLD_FX.exists() and info(OLD_FX).get('CFBundleShortVersionString') != '13.2.2':
        trash.append(OLD_FX)
    for path in (OLD_FX_BACKUP, OLD_FIELDKIT):
        if path.exists():
            trash.append(path)
    print('Plan')
    for path in trash:
        print('  Trash:', path)
    if NEW_FX.exists():
        print('  Install:', NEW_FX, '->', OLD_FX)
        print('  Trash the rest of:', NEW_DIR, '(zips, notes; source is on GitHub)')
    for app, code in ((LOOPER, 'MxLp'), (FIELDKIT, 'FKit'), (OLD_FX if not NEW_FX.exists() else NEW_FX, 'FXPt')):
        if app.exists():
            print(f'  Own code {code}:', app)
    print('  Max is the default for:', ', '.join('.' + t for t in MAX_TYPES))
    if input('\nProceed? [y/N] ').strip().lower() != 'y':
        raise SystemExit('Nothing changed.')

    print('\n1. Removing superseded apps')
    for path in trash:
        for app in ([path] if path.suffix == '.app' else path.glob('*.app')):
            subprocess.run([fix.LSREGISTER, '-u', str(app)], check=False)
        fix.trash(path)

    if NEW_FX.exists():
        print('\n2. Installing FX Patcher 13.2.2')
        fix.apply(NEW_FX, 'FXPt', trash_backup=True)
        NEW_FX.rename(OLD_FX)
        subprocess.run([fix.LSREGISTER, '-f', str(OLD_FX)], check=True)
        fix.trash(NEW_DIR)

    print('\n3. Own creator codes')
    for app, code in ((LOOPER, 'MxLp'), (FIELDKIT, 'FKit')):
        if app.exists():
            fix.apply(app, code, trash_backup=True)

    print('\n4. Max as the default for Max files')
    if MAX.exists():
        subprocess.run([fix.LSREGISTER, '-f', str(MAX)], check=True)
        set_default_max_handler()
    else:
        print('  /Applications/Max.app not found; skipped')

    print('\nDone. Everything removed is in your Trash until you empty it.')
    print('Test: save a new patch in Max 9, close it, double-click it in Finder.')


if __name__ == '__main__':
    main()
