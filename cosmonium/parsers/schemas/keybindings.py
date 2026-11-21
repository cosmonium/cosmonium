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
Key bindings schemas.
"""

from __future__ import annotations

from typing import Dict, List, Literal, Optional, Union

from pydantic import ConfigDict, Field, field_validator

from .base import ConfigBase

PlatformLiteral = Literal['linux', 'macos', 'windows']


class BoundKeyConfig(ConfigBase):
    """A key combination bound to an action, optionally restricted to some platforms."""

    model_config = ConfigDict(extra='forbid')

    key: str = Field(min_length=1, description="Key combination")
    platforms: Optional[List[PlatformLiteral]] = Field(
        None, description="Platforms where the key is bound. If not set, the key is bound on every platform"
    )


class KeyBindingsConfig(ConfigBase):
    """Key bindings of a controller.

    Maps each action of the controller to the keys that trigger it. An action can be bound to
    several keys, or to none to disable it. An action that is not listed is not bound.
    """

    model_config = ConfigDict(extra='forbid')

    bindings: Dict[str, List[Union[str, BoundKeyConfig]]] = Field(
        default_factory=dict, description="Keys bound to each action of the controller"
    )

    @field_validator('bindings', mode='before')
    @classmethod
    def _wrap_single_key(cls, bindings):
        # Convert a single key (as a string or as a mapping) into a list of keys.
        if isinstance(bindings, dict):
            bindings = {action: [keys] if isinstance(keys, (str, dict)) else keys for action, keys in bindings.items()}
        return bindings

    @field_validator('bindings')
    @classmethod
    def _check_keys(cls, bindings):
        for action, keys in bindings.items():
            for key in keys:
                if isinstance(key, str) and not key:
                    raise ValueError(f"Action '{action}' is bound to an empty key")
        return bindings

    def resolve(self, platform: str) -> Dict[str, List[str]]:
        """Return the keys bound to each action on a platform.

        Args:
            platform: Name of the platform

        Returns:
            For each action, the list of the key combinations bound to it on that platform
        """
        resolved = {}
        for action, keys in self.bindings.items():
            resolved[action] = []
            for key in keys:
                if isinstance(key, str):
                    resolved[action].append(key)
                elif key.platforms is None or platform in key.platforms:
                    resolved[action].append(key.key)
        return resolved
