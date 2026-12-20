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


import glob
import os
import subprocess
import sys

from setuptools import setup

from cosmonium.libdir import get_lib_dir
from cosmonium.version import version_str
from tools.dist.commands import bdist_apps_dmg

# Add third-party/ directory to import path to be able to load the external libraries
sys.path.insert(0, 'third-party')
# CEFPanda and glTF modules aree not at top level
sys.path.insert(0, 'third-party/cefpanda')
sys.path.insert(0, 'third-party/gltf')

app_name = 'cosmonium'

requirements_path = None


def get_log_filename(platform):
    # Return the log path for the given platform.
    # build_apps expands the variables below and resolves the '~' to the user's home directory at runtime.
    if platform.startswith('win'):
        return '$USER_APPDATA/{}/Logs/output.log'.format(app_name)
    elif platform.startswith('macos'):
        return '$HOME/Library/Logs/{}/output.log'.format(app_name)
    else:
        return '$HOME/.local/state/{}/log/output.log'.format(app_name)


def check_library(target_platform, allow_missing_engine):
    engines = glob.glob(os.path.join(lib_dir, 'cosmonium_engine*.so'))
    engines += glob.glob(os.path.join(lib_dir, 'cosmonium_engine*.pyd'))
    if not engines and not allow_missing_engine:
        print(f"No C++ module in {lib_dir}, build it first or use --allow-missing-engine !")
        exit(1)
    if target_platform.startswith('macos'):
        for engine in engines:
            dependencies = subprocess.check_output(['otool', '-L', engine], text=True).splitlines()[1:]
            local = [dep for dep in dependencies if dep.strip().startswith('/')]
            local = [dep for dep in local if not dep.strip().startswith(('/usr/lib/', '/System/'))]
            if local:
                print(f"{engine} refers to local libraries and can not be bundled:")
                print('\n'.join(local))
                print("Build it again with RELEASE=1 !")
                exit(1)


# Default to the host platform unless a target platform is given with -p
if sys.platform.startswith('win'):
    target_platform = 'win'
elif sys.platform == 'darwin':
    target_platform = 'macos'
else:
    target_platform = 'linux'

include_modules = [
    'jinja2.compiler',
    'mistune.plugins.abbr',
    'mistune.plugins.def_list',
    'mistune.plugins.footnotes',
    'mistune.plugins.formatting',
    'mistune.plugins.math',
    'mistune.plugins.ruby',
    'mistune.plugins.speedup',
    'mistune.plugins.spoiler',
    'mistune.plugins.table',
    'mistune.plugins.task_lists',
    'mistune.plugins.url',
    'numpy._core._dtype',
    'numpy._core._dtype_ctypes',
    'numpy._core._exceptions',
    'numpy._core._internal',
    'numpy._core._methods',
    'numpy._core.arrayprint',
    'numpy._core.numeric',
    'numpy._core.printoptions',
    'numpy._globals',
    'numpy.dtypes',
    'numpy.exceptions',
]
cefpython_module = 'cefpython3.cefpython_py{}{}'.format(sys.version_info.major, sys.version_info.minor)

exclude_modules = [
    'yaml._yaml',  # A dependency conditionally import PyYAML but is not used
]

installers = {
    'manylinux2014_x86_64': 'gztar',
    'win_amd64': 'nsis',
    'win32': 'nsis',
}

for index, arg in enumerate(sys.argv):
    if arg == '-p':
        target_platform = sys.argv[index + 1]
        if target_platform.startswith('macos'):
            installers[target_platform] = 'dmg'
        elif target_platform.startswith('win'):
            include_modules.append('win32')
            include_modules.append('win32com.gen_py')
            include_modules.append('win32com.shell')
            include_modules.append('win32clipboard')
            include_modules.append('win32con')
        else:
            pass
        break

if target_platform.startswith('macos') and target_platform.endswith('_x86_64'):
    # There is no x86_64 macOS wheel of CEF, avoind pulling in the arm64 version
    exclude_modules += ['cefpython3']
else:
    include_modules.append(cefpython_module)

# Add the directory of the C++ libraries of the target platform
lib_dir = get_lib_dir(target_platform)
sys.path.insert(0, lib_dir)

allow_missing_engine = '--allow-missing-engine' in sys.argv
if allow_missing_engine:
    sys.argv.remove('--allow-missing-engine')
check_library(target_platform, allow_missing_engine)

log_filename = get_log_filename(target_platform)

if '--cosmonium-test' in sys.argv:
    sys.argv.remove('--cosmonium-test')
    log_filename = None

for index, arg in enumerate(sys.argv):
    if arg == '-r':
        requirements_path = sys.argv[index + 1]
        sys.argv.pop(index)
        sys.argv.pop(index)
        break

if requirements_path is None:
    print("Missing path for requirements.txt !")
    exit(1)

config = {
    'name': "cosmonium",
    'version': version_str,
    'license': 'GPLv3+',
    'options': {
        'build_apps': {
            'requirements_path': requirements_path,
            'platforms': [],
            'prefer_discrete_gpu': True,
            'include_patterns': [
                'config/**',
                'shaders/**',
                'data/**',
                'models/**',
                'doc/**',
                'fonts/**',
                'ralph-data/**',
                'textures/**',
                '*.md',
                'locale/**',
            ],
            'exclude_patterns': [
                'data/**/level1/**',
                'data/**/level2/**',
                'data/**/level3/**',
                'data/**/level4/**',
                'data/**/level5/**',
                'data/**/level6/**',
                'data/**/level7/**',
                'data/**/level8/**',
                'data/**/level9/**',
                'data/tools/**',
                'data/data/**',
            ],
            'package_data_dirs': {
                'win32': [
                    ('pywin32_system32/*', '', {}),
                    ('win32/*.pyd', '', {}),
                ],
            },
            'include_modules': {
                '*': include_modules,
            },
            'exclude_modules': {
                '*': exclude_modules,
            },
            'gui_apps': {
                'cosmonium': 'main.py',
                #'ralph': 'ralph.py',
            },
            'macos_main_app': 'cosmonium',
            'log_filename': log_filename,
            'log_append': False,
            'plugins': ['pandagl', 'p3openal_audio', 'p3ptloader', 'p3assimp', 'p3interrogatedb'],
            'icons': {
                "cosmonium": [
                    "textures/cosmonium-512.png",
                    "textures/cosmonium-256.png",
                    "textures/cosmonium-128.png",
                    "textures/cosmonium-64.png",
                    "textures/cosmonium-48.png",
                    "textures/cosmonium-32.png",
                    "textures/cosmonium-16.png",
                ],
            },
            'bam_model_extensions': [],
        },
        'bdist_apps': {
            'installers': installers,
        },
    },
}

if __name__ == '__main__':
    config['cmdclass'] = {'bdist_apps': bdist_apps_dmg}
    setup(**config)
