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
Unit tests for UIConfigLoader's active skin variant selection.
"""

import os
import tempfile

import pytest
from panda3d.core import LColor

from cosmonium import settings
from cosmonium.ui.loaders.config import UIConfigLoader
from cosmonium.ui.loaders.init import init_widget_loaders


class MockGlobalVars:
    """Mock global variables for testing."""

    globals: dict = {}


class MockGUI:
    """Mock GUI class for testing."""

    global_vars = MockGlobalVars()


@pytest.fixture
def init_registry(scope='module'):
    init_widget_loaders()


def _write(path, content):
    with open(path, 'w') as f:
        f.write(content)


@pytest.fixture
def basic_ui_config():
    """A minimal ui.yaml with a base skin and two color-variable-only variants."""
    with tempfile.TemporaryDirectory() as ui_config_dir:
        _write(
            os.path.join(ui_config_dir, 'skin.yaml'),
            """
- variables:
    bg-base: "#000000"
- element: button
  background-color: var(bg-base)
""",
        )
        _write(
            os.path.join(ui_config_dir, 'dark.yaml'),
            """
label: Dark
variables:
  bg-base: "#000000"
""",
        )
        _write(
            os.path.join(ui_config_dir, 'light.yaml'),
            """
label: Light
variables:
  bg-base: "#ffffff"
""",
        )
        ui_config_file = os.path.join(ui_config_dir, 'ui.yaml')
        _write(
            ui_config_file,
            """
skin: skin.yaml
skin_variants:
  dark: dark.yaml
  light: light.yaml
default_skin_variant: dark
""",
        )
        yield ui_config_file


@pytest.fixture(autouse=True)
def restore_ui_skin_variant_setting():
    saved = settings.ui_skin_variant
    yield
    settings.ui_skin_variant = saved


class TestUIConfigLoaderSkinVariants:
    """Tests for the active skin variant selection in UIConfigLoader.load()."""

    def test_uses_the_configs_default_variant_when_no_setting_is_stored(self, init_registry, basic_ui_config):
        settings.ui_skin_variant = None
        gui = MockGUI()
        gui.skin_variant_override = None

        UIConfigLoader(gui).load(basic_ui_config)

        assert gui.active_skin_variant == 'dark'
        assert gui.skin.entries[0].background_color == LColor(0, 0, 0, 1)

    def test_a_stored_setting_overrides_the_configs_default(self, init_registry, basic_ui_config):
        settings.ui_skin_variant = 'light'
        gui = MockGUI()
        gui.skin_variant_override = None
        UIConfigLoader(gui).load(basic_ui_config)

        assert gui.active_skin_variant == 'light'
        assert gui.skin.entries[0].background_color == LColor(1, 1, 1, 1)

    def test_an_unknown_stored_variant_falls_back_to_the_configs_default(self, init_registry, basic_ui_config):
        settings.ui_skin_variant = 'nonexistent'
        gui = MockGUI()
        gui.skin_variant_override = None

        UIConfigLoader(gui).load(basic_ui_config)

        assert gui.active_skin_variant == 'dark'
        assert gui.skin.entries[0].background_color == LColor(0, 0, 0, 1)

    def test_available_variants_are_exposed_with_their_labels(self, init_registry, basic_ui_config):
        gui = MockGUI()
        gui.skin_variant_override = None

        UIConfigLoader(gui).load(basic_ui_config)

        assert {variant_id: variant.label for variant_id, variant in gui.skin_variants.items()} == {
            'dark': 'Dark',
            'light': 'Light',
        }

    def test_a_command_line_override_wins_over_the_stored_setting(self, init_registry, basic_ui_config):
        settings.ui_skin_variant = 'dark'
        gui = MockGUI()
        gui.skin_variant_override = 'light'

        UIConfigLoader(gui).load(basic_ui_config)

        assert gui.active_skin_variant == 'light'
        assert gui.skin.entries[0].background_color == LColor(1, 1, 1, 1)

    def test_an_unknown_command_line_override_falls_back_to_the_configs_default(self, init_registry, basic_ui_config):
        settings.ui_skin_variant = 'light'
        gui = MockGUI()
        gui.skin_variant_override = 'nonexistent'

        UIConfigLoader(gui).load(basic_ui_config)

        assert gui.active_skin_variant == 'dark'
        assert gui.skin.entries[0].background_color == LColor(0, 0, 0, 1)

    def test_no_command_line_override_falls_back_to_the_stored_setting(self, init_registry, basic_ui_config):
        settings.ui_skin_variant = 'light'
        gui = MockGUI()
        gui.skin_variant_override = None

        UIConfigLoader(gui).load(basic_ui_config)

        assert gui.active_skin_variant == 'light'


class TestUIConfigLoaderKeyBindings:
    """Tests for the loading of the navigation and camera key bindings in UIConfigLoader.load()."""

    @pytest.fixture
    def nav_ui_config(self):
        with tempfile.TemporaryDirectory() as ui_config_dir:
            os.mkdir(os.path.join(ui_config_dir, 'nav'))
            _write(os.path.join(ui_config_dir, 'nav', 'free.yaml'), "bindings:\n  rotate-up: arrow_up\n")
            _write(os.path.join(ui_config_dir, 'nav', 'walk.yaml'), "bindings:\n  move-forward: [w, arrow_up]\n")
            os.mkdir(os.path.join(ui_config_dir, 'camera'))
            _write(os.path.join(ui_config_dir, 'camera', 'fixed.yaml'), "bindings:\n  look-back: b\n")
            ui_config_file = os.path.join(ui_config_dir, 'ui.yaml')
            _write(
                ui_config_file,
                "nav:\n  free: nav/free.yaml\n  walk: nav/walk.yaml\ncamera:\n  fixed: camera/fixed.yaml\n",
            )
            yield ui_config_file

    def test_bindings_are_loaded_for_each_navigation_mode(self, init_registry, nav_ui_config):
        gui = MockGUI()
        gui.skin_variant_override = None

        UIConfigLoader(gui).load(nav_ui_config)

        assert set(gui.nav_bindings_config) == {'free', 'walk'}
        assert gui.nav_bindings_config['free'].resolve('linux') == {'rotate-up': ['arrow_up']}
        assert gui.nav_bindings_config['walk'].resolve('linux') == {'move-forward': ['w', 'arrow_up']}

    def test_bindings_are_loaded_for_each_camera_controller(self, init_registry, nav_ui_config):
        gui = MockGUI()
        gui.skin_variant_override = None

        UIConfigLoader(gui).load(nav_ui_config)

        assert set(gui.camera_bindings_config) == {'fixed'}
        assert gui.camera_bindings_config['fixed'].resolve('linux') == {'look-back': ['b']}

    def test_no_bindings_when_not_configured(self, init_registry, basic_ui_config):
        gui = MockGUI()
        gui.skin_variant_override = None

        UIConfigLoader(gui).load(basic_ui_config)

        assert gui.nav_bindings_config == {}
        assert gui.camera_bindings_config == {}


@pytest.fixture
def ui_config_root():
    """A root of UI configurations with a `default` one providing an annotations skin."""
    with tempfile.TemporaryDirectory() as ui_root:
        os.makedirs(os.path.join(ui_root, 'default'))
        os.makedirs(os.path.join(ui_root, 'custom'))
        _write(
            os.path.join(ui_root, 'default', 'annotations.yaml'),
            """
- variables:
    orbit: "#ff0000"
- element: orbit
  line-color: var(orbit)
""",
        )
        _write(os.path.join(ui_root, 'custom', 'skin.yaml'), "- element: button\n  background-color: '#000000'\n")
        yield ui_root


def _write_custom_ui(ui_root, content):
    ui_config_file = os.path.join(ui_root, 'custom', 'ui.yaml')
    _write(ui_config_file, content)
    return ui_config_file


class TestUIConfigLoaderAnnotations:
    """Tests for the loading of the annotations skin in UIConfigLoader.load()."""

    def test_the_declared_annotations_skin_is_loaded(self, init_registry, ui_config_root):
        _write(
            os.path.join(ui_config_root, 'custom', 'annotations.yaml'),
            "- element: orbit\n  line-color: '#00ff00'\n",
        )
        ui_config_file = _write_custom_ui(ui_config_root, "skin: skin.yaml\nannotations: annotations.yaml\n")
        gui = MockGUI()
        gui.skin_variant_override = None

        UIConfigLoader(gui).load(ui_config_file)

        assert gui.annotation_skin.entries[0].line_color == LColor(0, 1, 0, 1)

    def test_annotations_skin_is_none_when_none_is_declared(self, init_registry, ui_config_root):
        ui_config_file = _write_custom_ui(ui_config_root, "skin: skin.yaml\n")
        gui = MockGUI()
        gui.skin_variant_override = None

        UIConfigLoader(gui).load(ui_config_file)

        assert gui.annotation_skin is None

    def test_no_annotations_skin_when_there_is_none_to_use(self, init_registry, basic_ui_config):
        gui = MockGUI()
        gui.skin_variant_override = None

        UIConfigLoader(gui).load(basic_ui_config)

        assert gui.annotation_skin is None

    def test_the_active_variant_overrides_the_variables_of_the_annotations_skin(self, init_registry, ui_config_root):
        _write(
            os.path.join(ui_config_root, 'custom', 'annotations.yaml'),
            "- variables:\n    orbit: '#00ff00'\n- element: orbit\n  line-color: var(orbit)\n",
        )
        _write(os.path.join(ui_config_root, 'custom', 'light.yaml'), "label: Light\nvariables:\n  orbit: '#0000ff'\n")
        ui_config_file = _write_custom_ui(
            ui_config_root,
            "skin: skin.yaml\nannotations: annotations.yaml\nskin_variants:\n  light: light.yaml\n"
            "default_skin_variant: light\n",
        )
        settings.ui_skin_variant = None
        gui = MockGUI()
        gui.skin_variant_override = None

        UIConfigLoader(gui).load(ui_config_file)

        assert gui.annotation_skin.entries[0].line_color == LColor(0, 0, 1, 1)
