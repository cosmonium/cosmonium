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

"""Sign a macOS .app bundle.


The signature is invalidated by the modifications done to the binary, and some of the libraries are modified when
the bundle is built, so the whole bundle is signed again with the given identity or the '-' ad-hoc signature.
"""

import argparse
import os
import shutil
import subprocess
import sys


def sign_app(app_path, identity='-'):
    app_path = os.path.abspath(app_path)
    if not os.path.isdir(app_path):
        raise FileNotFoundError("Application bundle not found: %s" % app_path)
    if shutil.which('codesign') is None:
        raise RuntimeError("codesign not found, applications can only be signed on macOS")
    subprocess.check_call(['codesign', '--force', '--deep', '--sign', identity, app_path])
    subprocess.check_call(['codesign', '--verify', '--deep', '--strict', '--verbose=2', app_path])


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('app', help="path to the .app bundle")
    parser.add_argument('--identity', default='-', help="signing identity, '-' for an ad-hoc signature")
    args = parser.parse_args()
    sign_app(args.app, args.identity)


if __name__ == '__main__':
    sys.exit(main())
