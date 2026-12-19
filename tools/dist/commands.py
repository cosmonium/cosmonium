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


"""Custom bdist_apps command for Cosmonium."""

import os

from direct.dist.commands import bdist_apps

from tools.dist.make_dmg import create_dmg
from tools.dist.sign_app import sign_app


def create_dmg_installer(command, basename, build_dir):
    build_cmd = command.get_finalized_command('build_apps')
    app_name = build_cmd.macos_main_app or command.distribution.get_name()
    app_path = os.path.join(build_dir, app_name + '.app')
    # Panda3D leaves an invalid signature in the application, which is then rejected by Gatekeeper
    sign_app(app_path)
    return create_dmg(app_path, basename + '.dmg', command.distribution.get_name())


class bdist_apps_dmg(bdist_apps):
    """bdist_apps with an additional 'dmg' installer for macOS."""

    DEFAULT_INSTALLER_FUNCS = dict(bdist_apps.DEFAULT_INSTALLER_FUNCS, dmg=create_dmg_installer)
