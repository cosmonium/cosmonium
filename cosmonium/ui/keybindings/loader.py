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


"""Key bindings loader.

Read key bingins from a YAML file validated by :class:`~cosmonium.parsers.schemas.keybindings.KeyBindingsConfig`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from ...parsers.schemas.keybindings import KeyBindingsConfig
from ...parsers.validator import ConfigValidationError, ConfigValidator
from ...parsers.yamlloader import YamlLoader

if TYPE_CHECKING:
    pass


class KeyBindingsLoader:
    """Loader for the key bindings of a controller."""

    def __init__(self, validator: Optional[ConfigValidator] = None) -> None:
        """Initialize the loader.

        Args:
            validator: ConfigValidator instance, a new one is created if not set
        """
        self.validator = validator if validator is not None else ConfigValidator()

    def load(self, filepath: str) -> KeyBindingsConfig:
        """Load the key bindings from a configuration file.

        Args:
            filepath: Path to the key bindings YAML file

        Returns:
            The key bindings of the controller

        Raises:
            ConfigValidationError: If the file is empty, can not be read or is not valid
        """
        raw_data = YamlLoader.load_file(filepath, use_splash=False)
        if raw_data is None:
            raise ConfigValidationError("Could not read the key bindings file", filepath=str(filepath))
        try:
            return self.validator.validate_dict(raw_data, KeyBindingsConfig)
        except ConfigValidationError as e:
            raise ConfigValidationError(e.message, errors=e.errors, filepath=str(filepath))
