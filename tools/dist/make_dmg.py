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

"""Create a macOS disk image (.dmg) from a .app bundle.

Used when dmg installer is selected or run from the root of the repository:

    python -m tools.dist.make_dmg <app> <dmg>
"""

import argparse
import os
import plistlib
import sys

import dmgbuild

# Layout of the Finder window, in points. Must match the background image.
WINDOW_POSITION = (200, 120)
WINDOW_SIZE = (660, 400)
ICON_SIZE = 128
TEXT_SIZE = 14
APP_POSITION = (170, 200)
APPLICATIONS_POSITION = (490, 200)


def find_app_icon(app_path):
    """Return the path of the icon of the bundle, or None if it doesn't have one."""
    try:
        with open(os.path.join(app_path, 'Contents', 'Info.plist'), 'rb') as f:
            icon_name = plistlib.load(f).get('CFBundleIconFile')
    except (OSError, plistlib.InvalidFileException):
        return None
    if not icon_name:
        return None
    if not os.path.splitext(icon_name)[1]:
        icon_name += '.icns'
    icon_path = os.path.join(app_path, 'Contents', 'Resources', icon_name)
    return icon_path if os.path.isfile(icon_path) else None


def get_settings(app_path, background_path):
    app_name = os.path.basename(app_path)
    settings = {
        'format': 'UDZO',
        'filesystem': 'HFS+',
        'files': [app_path],
        # Add a symlink towards Applications to allow the user to drag the application to /Applications from the
        # mounted image
        'symlinks': {'Applications': '/Applications'},
        'hide_extensions': [app_name],
        # background@2x.png, if found next to the background, is automatically added for Retina displays
        'background': background_path,
        'window_rect': (WINDOW_POSITION, WINDOW_SIZE),
        'default_view': 'icon-view',
        'show_icon_preview': False,
        'show_status_bar': False,
        'show_tab_view': False,
        'show_toolbar': False,
        'show_pathbar': False,
        'show_sidebar': False,
        'icon_size': ICON_SIZE,
        'text_size': TEXT_SIZE,
        'icon_locations': {
            app_name: APP_POSITION,
            'Applications': APPLICATIONS_POSITION,
        },
    }
    # Use the icon of the application for the mounted volume
    icon = find_app_icon(app_path)
    if icon is not None:
        settings['icon'] = icon
    return settings


def create_dmg(app_path, dmg_path, volume_name=None):
    app_path = os.path.abspath(app_path)
    dmg_path = os.path.abspath(dmg_path)
    if not os.path.isdir(app_path):
        raise FileNotFoundError("Application bundle not found: %s" % app_path)
    # Imported here to avoid circular import and not load Pillow for all setup commands
    from tools.dist.dmg_background import generate_background

    background_dir = os.path.join(os.path.dirname(os.path.dirname(app_path)), 'dmg')
    background_path = generate_background(background_dir)
    if volume_name is None:
        volume_name = os.path.splitext(os.path.basename(app_path))[0]
    os.makedirs(os.path.dirname(dmg_path), exist_ok=True)
    if os.path.exists(dmg_path):
        os.remove(dmg_path)
    dmgbuild.build_dmg(dmg_path, volume_name, settings=get_settings(app_path, background_path))
    return dmg_path


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('app', help="path to the .app bundle")
    parser.add_argument('dmg', help="path of the .dmg file to create")
    parser.add_argument('--volname', help="name of the mounted volume")
    args = parser.parse_args()
    print("Created", create_dmg(args.app, args.dmg, args.volname))


if __name__ == '__main__':
    sys.exit(main())
