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

from __future__ import annotations

import builtins
from typing import TYPE_CHECKING

from direct.gui.DirectGuiBase import DirectGuiWidget

from ..widgets.button import SkinnedButton
from .base import DGuiDockWidget

if TYPE_CHECKING:
    from .dock import Dock


class ButtonDockWidget(DGuiDockWidget):
    """A dock widget showing a clickable button, labelled with a text or with a single icon glyph."""

    element_type = 'button'

    def __init__(
        self,
        text: str,
        event: str,
        menu: str = None,
        context_menu: str = None,
        is_icon: bool = False,
        rescale: bool = False,
        text_checked: str = None,
        checked=None,
        **kwargs,
    ):
        """
        Args:
            text: The label of the button, or the icon glyph for an icon button
            event: The event sent when the button is clicked
            menu: The name of the popup menu opened when the button is clicked, instead of an event
            context_menu: The name of the popup menu opened when the button is right-clicked
            is_icon: True when the label is a single icon glyph
            rescale: True to scale the glyph of an icon button so that it fills the box of the button
            text_checked: The label, or glyph, shown instead of `text` while the button is checked
            checked: The condition telling whether the button is checked, or None for a plain button
            kwargs: The layout parameters common to every dock widget, see `DockWidgetBase`
        """
        DGuiDockWidget.__init__(self, **kwargs)
        self.text = text
        self.event = event
        self.menu = menu
        self.context_menu = context_menu
        self.is_icon = is_icon
        self.rescale = rescale
        # Optional toggle-button behaviour activated when checked_condition is not None.
        # When it evaluates to true, the button displays the text_checked label instead of text and applies
        # the skin's `checked` pseudo-class.
        self.checked_condition = checked
        self.text_checked = text_checked
        self.is_checked = False
        self.dock = None

    def _open_menu(self, name):
        # Keep the dock from auto-hiding while its pop-up menu, which extends outside the
        # dock's own bounds, is open.
        if self.dock is not None:
            self.dock.pin(self)
        builtins.base.gui.open_named_menu(name, on_close=self._on_menu_closed)

    def _open_context_menu(self, _event=None):
        self._open_menu(self.context_menu)

    def _on_menu_closed(self):
        if self.dock is not None:
            self.dock.unpin(self)

    def create(self, dock: Dock, parent, messenger, skin) -> DirectGuiWidget:
        self.dock = dock
        if self.menu is not None:
            command = self._open_menu
            extra_args = [self.menu]
        else:
            command = messenger.send
            extra_args = [self.event]
        button = SkinnedButton(
            element=self.element,
            skin=skin,
            icon=self.is_icon,
            fit_glyph=self.rescale,
            text=self.text,
            textMayChange=True,
            command=command,
            extraArgs=extra_args,
        )
        if self.context_menu is not None:
            button.set_context_command(self._open_context_menu)
        return button

    def update(self, global_vars):
        has_changed = DGuiDockWidget.update(self, global_vars)
        if self.checked_condition is None:
            return has_changed
        checked = bool(self.checked_condition.execute(global_vars))
        if checked == self.is_checked:
            return has_changed
        # Checked state has changed, update the button's style and text accordingly.
        self.is_checked = checked
        button: SkinnedButton = self.widget.dgui_obj
        button.set_skin_state('checked' if checked else None)
        if self.text_checked is not None:
            button.set_text(self.text_checked if checked else self.text)
        # The size of a text button follows its style and its label, the one of an icon button is fixed
        return has_changed or not self.is_icon
