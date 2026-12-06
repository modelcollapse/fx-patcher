#!/usr/bin/env python3
"""Give a Max standalone its own creator code so macOS stops opening new Max
patches with it.

Max saves patches with the Finder creator code 'max2'. Every Max-built
standalone also declares CFBundleSignature 'max2', so LaunchServices may hand
those patches to the standalone instead of Max.

The app is changed on a staged copy: the Info.plist signature and PkgInfo
creator are set to CODE, the copy is re-signed ad hoc and verified, and only
then swapped in. The original is kept as '<name> (max2 backup).app' unless
--trash-backup is given.

Usage:
  python3 fix_app_code.py "/Applications/FX Patcher.app" FXPt [--trash-backup]
"""
import plistlib
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

LSREGISTER = ('/System/Library/Frameworks/CoreServices.framework/Frameworks/'
              'LaunchServices.framework/Support/lsregister')


def run(*cmd):
    print('  $', ' '.join(map(str, cmd)))
    subprocess.run(list(map(str, cmd)), check=True)


def signature(app):
    with (Path(app) / 'Contents/Info.plist').open('rb') as f:
        return plistlib.load(f).get('CFBundleSignature')


def trash(path):
    """Move to the user's Trash (recoverable), never delete."""
    path = Path(path)
    target = Path.home() / '.Trash' / path.name
    if target.exists():
        target = target.with_name(f'{path.stem} {time.strftime("%H%M%S")}{path.suffix}')
    shutil.move(str(path), str(target))
    print('  trashed', path, '->', target)
    return target


def apply(app, code, trash_backup=False):
    app = Path(app).expanduser().resolve()
    if len(code.encode('mac_roman')) != 4 or code.lower() == 'max2':
        raise SystemExit('CODE must be exactly 4 characters and not max2, e.g. FXPt')
    if not (app / 'Contents/Info.plist').is_file():
        raise SystemExit('Not an app bundle: ' + str(app))
    if signature(app) == code:
        print('  already', code + ':', app)
        return None
    backup = app.with_name(app.stem + ' (max2 backup).app')
    if backup.exists():
        raise SystemExit('A backup already exists: ' + str(backup))
    with tempfile.TemporaryDirectory(prefix='app-code.', dir='/private/tmp') as tmp:
        staged = Path(tmp) / app.name
        run('/usr/bin/ditto', app, staged)
        with (staged / 'Contents/Info.plist').open('rb') as f:
            info = plistlib.load(f)
        info['CFBundleSignature'] = code
        with (staged / 'Contents/Info.plist').open('wb') as f:
            plistlib.dump(info, f, sort_keys=False)
        pkg = staged / 'Contents/PkgInfo'
        kind = pkg.read_bytes()[:4] if pkg.exists() else b'APPL'
        pkg.write_bytes(kind + code.encode('mac_roman'))
        run('/usr/bin/xattr', '-cr', staged)
        run('/usr/bin/codesign', '--force', '--deep', '--sign', '-', '--timestamp=none',
            '--preserve-metadata=entitlements,requirements,flags,runtime', staged)
        run('/usr/bin/codesign', '--verify', '--deep', '--strict', staged)
        app.rename(backup)
        try:
            shutil.move(str(staged), str(app))
        except Exception:
            backup.rename(app)
            raise
    run('/usr/bin/codesign', '--verify', '--deep', '--strict', app)
    run(LSREGISTER, '-u', backup)
    run(LSREGISTER, '-f', app)
    if trash_backup:
        return trash(backup)
    return backup


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a != '--trash-backup']
    if len(args) != 2:
        raise SystemExit(__doc__)
    result = apply(args[0], args[1], '--trash-backup' in sys.argv)
    print('Done.', ('Original kept at ' + str(result)) if result else '')
