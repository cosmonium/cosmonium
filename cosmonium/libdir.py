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

"""
Platform aware location of the C++ libraries"""

import platform
import sys


def get_platform_tag(platform_name=None):
    """
    Return <os>_<arch> for the given platform or for the running interpreter if no platform is given.
    """

    if platform_name is None:
        if sys.platform == 'win32':
            return 'win_amd64' if sys.maxsize > 2**32 else 'win32'
        system = 'macosx' if sys.platform == 'darwin' else 'linux'
        return system + '_' + platform.machine()

    if platform_name.startswith('win'):
        return platform_name

    system = 'macosx' if platform_name.startswith('macosx') else 'linux'
    for arch in ('x86_64', 'arm64', 'aarch64', 'armv7l', 'i686'):
        if platform_name.endswith('_' + arch):
            return system + '_' + arch
    if platform_name.endswith('_arm'):
        return system + '_armv7l'
    raise ValueError("Unknown architecture in platform " + platform_name)


def get_lib_dir(platform_name=None):
    """Return the directory of the C++ libraries, relative to the root of the project."""

    return 'lib/' + get_platform_tag(platform_name)


# Called from Makefile
if __name__ == '__main__':
    print(get_lib_dir(sys.argv[1] if len(sys.argv) > 1 else None))
