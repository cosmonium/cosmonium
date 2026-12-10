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
Main UI configuration loader.
"""

from __future__ import annotations

import logging
import os
from typing import TYPE_CHECKING, Dict, Optional

from ... import settings
from ...parsers.schemas.keybindings import KeyBindingsConfig
from ...parsers.validator import ConfigValidator
from ...parsers.yamlloader import YamlLoader
from ..config.models import UIConfigModel
from ..keybindings import KeyBindingsLoader
from ..skin import SkinVariant
from .dock import DockLoader
from .hud import HUDLoader
from .menus import MenuLoader
from .shortcuts import ShortcutsLoader
from .skin import SkinLoader
from .tips import TipsLoader

if TYPE_CHECKING:
    from ..gui import Gui

logger = logging.getLogger('ui')


class UIConfigLoader:
    """
    Main UI configuration loader.

    This class orchestrates the loading of all UI components from configuration
    files. It maintains backward compatibility with the original loader API while
    using specialized loaders internally.

    The loader is initialized with global variables used for expression evaluation
    in menu conditions, HUD visibility, etc.

    Attributes:
        global_vars: Dictionary of global variables for expressions
        parsers: ParsersCollection for parsing common values
        menu_loader: MenuLoader for menu/menubar loading
        dock_loader: DockLoader for dock loading
        hud_loader: HUDLoader for HUD loading
        skin_loader: SkinLoader for skin loading
        shortcuts_loader: ShortcutsLoader for shortcuts loading
        key_bindings_loader: KeyBindingsLoader for the key bindings of the controllers
    """

    def __init__(self, gui: Gui) -> None:
        """
        Initialize the UI config loader.

        Args:
            global_vars: Dictionary of global variables for expression evaluation
        """
        self.gui = gui

        # Config validator
        self.validator = ConfigValidator()

        # Create specialized loaders
        self.menu_loader = MenuLoader(gui, self.validator)
        self.dock_loader = DockLoader(gui, self.validator)
        self.hud_loader = HUDLoader(gui, self.validator)
        self.skin_loader = SkinLoader(gui, self.validator)
        self.shortcuts_loader = ShortcutsLoader(gui, self.validator)
        self.tips_loader = TipsLoader(gui, self.validator)
        self.key_bindings_loader = KeyBindingsLoader(self.validator)

    def _resolve_path(self, path: Optional[str], basedir: str) -> Optional[str]:
        """
        Resolve a file path relative to the base directory.

        Args:
            path: File path (absolute or relative)
            basedir: Base directory for relative paths

        Returns:
            Absolute path or None if path is None
        """
        if path is None:
            return None
        if os.path.isabs(path):
            return path
        return os.path.join(basedir, path)

    def _load_bindings(self, files: Optional[Dict[str, str]], basedir: str) -> Dict[str, KeyBindingsConfig]:
        """
        Load the key bindings files of a group of controllers.

        Args:
            files: Mapping of controller id to path of its key bindings file
            basedir: Base directory for relative paths

        Returns:
            Mapping of controller id to its key bindings
        """
        return {
            controller_id: self.key_bindings_loader.load(self._resolve_path(path, basedir))
            for controller_id, path in (files or {}).items()
        }

    def load(self, ui_config_file: str) -> None:
        """
        Load complete UI configuration from a main config file and apply directly to GUI.

        This method loads all UI components and applies them directly to the
        GUI instance instead of returning an intermediate configuration object.

        The main config file should contain paths to component-specific files:
        - shortcuts: path to shortcuts.yaml
        - nav: mapping of navigation mode id to path of the key bindings yaml file of the mode
        - camera: mapping of camera controller id to path of the key bindings yaml file of the controller
        - menus: path to menu.yaml
        - menubar: name of the named menu (from 'menus') to use as the menubar
        - popup: name of the named menu (from 'menus') to use as the popup menu
        - dock: path to dock.yaml
        - hud: path to hud.yaml
        - skin: path to skin.yaml
        - annotations: path to the skin of the annotations of the 3D scene
        - skin_variants: mapping of variant id to path of a skin variant YAML file (optional)
        - default_skin_variant: id of the variant applied by default (optional)
        - tips: path to tips.yaml (optional)
        - locale: path to locale directory (optional)

        Args:
            ui_config_file: Path to main UI configuration file
        """
        basedir = os.path.dirname(ui_config_file)
        raw_data = YamlLoader.load_file(ui_config_file, use_splash=False)

        # Validate main config
        data = self.validator.validate_dict(raw_data, UIConfigModel, context=ui_config_file)

        # Load skin first (needed by other components)
        skin_file = self._resolve_path(data.skin, basedir)

        # Resolve the declared skin variants (if any), without loading them yet.
        skin_variants = {}
        for variant_id, variant_path in (data.skin_variants or {}).items():
            variant_file = self._resolve_path(variant_path, basedir)
            label = self.skin_loader.load_variant(variant_file).label or variant_id
            skin_variants[variant_id] = SkinVariant(variant_id, label, variant_file)

        # Use command line skin variant if set, otherwise use the specified from the config.
        active_variant = self.gui.skin_variant_override or settings.ui_skin_variant
        if active_variant not in skin_variants:
            active_variant = data.default_skin_variant
        active_variant_file = skin_variants[active_variant].filepath if active_variant in skin_variants else None

        if skin_file is not None:
            skin = self.skin_loader.load(skin_file, variant_filepath=active_variant_file)
        else:
            skin = None
        self.gui.skin = skin

        # Load the annotations skin. It follows the active variant too, so that a theme can restyle the annotations
        # by overriding the variables of the annotations skin.
        annotations_file = self._resolve_path(data.annotations, basedir)
        if annotations_file is not None:
            self.gui.annotation_skin = self.skin_loader.load(annotations_file, variant_filepath=active_variant_file)
        else:
            logger.warning("No annotations skin found, the annotations are not styled")
            self.gui.annotation_skin = None

        self.gui.skin_variants = skin_variants
        self.gui.active_skin_variant = active_variant if active_variant in skin_variants else None

        # Load locale
        locale = self._resolve_path(data.locale, basedir) or os.path.join(basedir, 'locale')
        self.gui.locale = locale

        # Load shortcuts
        shortcuts_file = self._resolve_path(data.shortcuts, basedir)
        if shortcuts_file is not None:
            self.gui.shortcuts_config = self.shortcuts_loader.load(shortcuts_file)
        else:
            self.gui.shortcuts_config = []

        # Load the key bindings of the navigation modes and of the camera controllers
        self.gui.nav_bindings_config = self._load_bindings(data.nav, basedir)
        self.gui.camera_bindings_config = self._load_bindings(data.camera, basedir)

        # Load named menus.
        self.gui.named_menus = {}

        menus_file = self._resolve_path(data.menus, basedir)
        if menus_file is not None:
            named_menus = self.menu_loader.load_menus(menus_file)
            self.gui.named_menus.update(named_menus)

        # Build the menubar from the named menu referenced by 'menubar'.
        if data.menubar is not None:
            self.gui.menubar_config = self.menu_loader.build_menubar(self.gui.named_menus, data.menubar)
        else:
            self.gui.menubar_config = None

        # Build the popup menu from the named menu referenced by 'popup'.
        if data.popup is not None:
            self.gui.popup_config = self.menu_loader.build_popup(self.gui.named_menus, data.popup)
        else:
            self.gui.popup_config = None
        self.gui.popup_menu_name = data.popup

        # Load dock
        dock_file = self._resolve_path(data.dock, basedir)
        if dock_file is not None:
            self.gui.dock_config = self.dock_loader.load(dock_file)
        else:
            self.gui.dock_config = None

        # Load HUD
        hud_file = self._resolve_path(data.hud, basedir)
        if hud_file is not None:
            self.gui.hud_config = self.hud_loader.load(hud_file)
        else:
            self.gui.hud_config = {}

        # Load first-run tips
        tips_file = self._resolve_path(data.tips, basedir)
        if tips_file is not None:
            self.gui.tips_config = self.tips_loader.load(tips_file)
        else:
            self.gui.tips_config = []
