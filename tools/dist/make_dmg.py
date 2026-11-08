#
# This file is part of Cosmonium.
#
# Copyright (C) 2018-2026 Laurent Deru.
#
# Cosmonium is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# Cosmonium is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with Cosmonium.  If not, see <https://www.gnu.org/licenses/>.
#

"""Create a macOS disk image (.dmg) from a .app bundle."""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile


def create_dmg(app_path, dmg_path, volume_name=None):
    app_path = os.path.abspath(app_path)
    dmg_path = os.path.abspath(dmg_path)
    if not os.path.isdir(app_path):
        raise FileNotFoundError("Application bundle not found: %s" % app_path)
    if shutil.which('hdiutil') is None:
        raise RuntimeError("hdiutil not found, DMG images can only be created on macOS")
    if volume_name is None:
        volume_name = os.path.splitext(os.path.basename(app_path))[0]
    os.makedirs(os.path.dirname(dmg_path), exist_ok=True)
    if os.path.exists(dmg_path):
        os.remove(dmg_path)
    with tempfile.TemporaryDirectory(prefix='cosmonium-dmg-') as staging:
        # Preserve symlinks, permissions and resource forks of the bundle
        subprocess.check_call(['ditto', app_path, os.path.join(staging, os.path.basename(app_path))])
        # Add a symlink towards Applications to allow the user to drag the application to /Applications from the
        # mounted image
        os.symlink('/Applications', os.path.join(staging, 'Applications'))
        subprocess.check_call(
            [
                'hdiutil',
                'create',
                '-volname',
                volume_name,
                '-srcfolder',
                staging,
                '-fs',
                'HFS+',
                '-format',
                'UDZO',
                '-ov',
                dmg_path,
            ]
        )
    return dmg_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('app', help="path to the .app bundle")
    parser.add_argument('dmg', help="path of the .dmg file to create")
    parser.add_argument('--volname', help="name of the mounted volume")
    args = parser.parse_args()
    print("Created", create_dmg(args.app, args.dmg, args.volname))


if __name__ == '__main__':
    sys.exit(main())
