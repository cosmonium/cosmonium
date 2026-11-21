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


"""Key bindings management.

A controller can use configurable key bindings by inheriting from :class:`KeyBindingsMixin`,
and declares the actions it supports. The key bindings are then configuraed on the event controller
when the controller is activated, and removed when the controller is deactivated.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial
from typing import TYPE_CHECKING, Callable, Dict, List, Optional

from ...parsers.schemas.keybindings import KeyBindingsConfig
from ...parsers.validator import ConfigValidationError
from ...support.platform import current_platform

if TYPE_CHECKING:
    from direct.showbase import DirectObject

#: Prefixes added to the name of a button event when a modifier is held.
MODIFIER_PREFIXES = ('shift-', 'control-', 'alt-', 'meta-')


def release_event_for(key: str) -> str:
    """Return the name of the event thrown when the button of a key combination is released.

    Panda3D does not add the modifiers to the release event: ``shift-arrow_up`` is released by ``arrow_up-up``.

    Args:
        key: Key combination

    Returns:
        Name of the release event
    """
    button = key
    stripped = True
    while stripped:
        stripped = False
        for prefix in MODIFIER_PREFIXES:
            if button.startswith(prefix) and len(button) > len(prefix):
                button = button[len(prefix) :]
                stripped = True
    return button + '-up'


@dataclass
class Action:
    """An action of a controller that can be bound to keys.

    Attributes:
        press: Called when a key bound to the action is pressed.
        release: Called when the button of a key bound to the action is released, optional.
    """

    press: Callable[[], None]
    release: Optional[Callable[[], None]] = None


class KeyBindingsMixin:
    """Mixin for the controllers whose keys are defined by a key binding.

    The controller declares the actions it supports (see :meth:`add_action` and :meth:`add_hold_action`) and the
    keys triggering them are provided by :meth:`set_bindings`. The events of the keys are then registered and
    removed by :meth:`register_bindings` and :meth:`remove_bindings`.

    The controller must provide a ``get_id()`` method, used in the error messages, and can set
    ``bindings_description`` to describe its category.
    """

    #: How the controller is named in the error messages
    bindings_description = 'controller'

    def init_bindings(self) -> None:
        """Initialize the actions and the bindings, to be called by the constructor of the controller."""
        #: State of the hold actions (1 when one of their keys is held, else 0)
        self.key_map: Dict[str, int] = {}
        #: Actions supported by this controller
        self.actions: Dict[str, Action] = {}
        #: Keys bound to each action
        self.bindings: Dict[str, List[str]] = {}
        # Handlers called by each event, built from the bindings
        self._event_handlers: Dict[str, List[Callable[[], None]]] = {}
        self._event_ctrl: Optional[DirectObject] = None

    def add_action(self, name: str, press: Callable[[], None], release: Optional[Callable[[], None]] = None) -> None:
        """Declare an action that can be bound to keys.

        Args:
            name: Name of the action.
            press: Function called when a key bound to the action is pressed.
            release: Function called when the button of a key bound to the action is released, optional.
        """
        self.actions[name] = Action(press, release)

    def add_hold_action(self, name: str) -> None:
        """Declare an action active as long as one of the keys bound to it is held.

        The state of the action is available in ``key_map[name]``.

        Args:
            name: Name of the action.
        """
        self.key_map[name] = 0
        self.add_action(name, partial(self._set_key, name, 1), partial(self._set_key, name, 0))

    def _set_key(self, key: str, state: int) -> None:
        """Update an entry in the key-state map.

        Args:
            key: Action name (must exist in key_map).
            state: Key state value.
        """
        self.key_map[key] = state

    def set_bindings(self, config: KeyBindingsConfig, filepath: Optional[str] = None) -> None:
        """Set the keys triggering the actions of this controller.

        If the actions of this controller are already registered, they are registered again with the new keys.

        Args:
            config: Key bindings of this controller.
            filepath: Path of the key bindings file, used in the error messages.

        Raises:
            ConfigValidationError: If the bindings refer to an action not supported by this controller.
        """
        unknown = [action for action in config.bindings if action not in self.actions]
        if unknown:
            valid = ', '.join(sorted(self.actions))
            raise ConfigValidationError(
                f"Invalid key bindings for {self.bindings_description} '{self.get_id()}'",
                errors=[
                    {'loc': ('bindings', action), 'msg': f"unknown action (supported actions: {valid})"}
                    for action in unknown
                ],
                filepath=filepath,
            )
        event_ctrl = self._event_ctrl
        if event_ctrl is not None:
            self.remove_bindings(event_ctrl)
        self.bindings = config.resolve(current_platform())
        self._event_handlers = {}
        for name, keys in self.bindings.items():
            action = self.actions[name]
            for key in keys:
                self._add_handler(key, action.press)
                if action.release is not None:
                    self._add_handler(release_event_for(key), action.release)
        if event_ctrl is not None:
            self.register_bindings(event_ctrl)

    def _add_handler(self, event: str, handler: Callable[[], None]) -> None:
        """Add a handler to an event.

        Args:
            event: Event name.
            handler: Handler function.
        """
        handlers = self._event_handlers.setdefault(event, [])
        if handler not in handlers:
            handlers.append(handler)

    def _dispatch(self, handlers: List[Callable[[], None]]) -> None:
        """Call the handlers of an event.

        Args:
            handlers: List of handler functions.
        """
        for handler in handlers:
            handler()

    def register_bindings(self, event_ctrl: DirectObject) -> None:
        """Register the events of the keys bound to the actions of this controller.

        Args:
            event_ctrl: Event controller.
        """
        for name in self.key_map:
            self.key_map[name] = 0
        for event, handlers in self._event_handlers.items():
            event_ctrl.accept(event, self._dispatch, [handlers])
        self._event_ctrl = event_ctrl

    def remove_bindings(self, event_ctrl: DirectObject) -> None:
        """Unregister the events registered by :meth:`register_bindings`.

        Args:
            event_ctrl: The same event controller passed to :meth:`register_bindings`.
        """
        for event in self._event_handlers:
            event_ctrl.ignore(event)
        self._event_ctrl = None
