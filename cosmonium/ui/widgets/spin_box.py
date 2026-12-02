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

"""A spin box whose increment and decrement buttons can be glyphs."""

from __future__ import annotations

from typing import Optional

from directspinbox.DirectSpinBox import DirectSpinBox

from ..skin import UIElement, UISkin
from .decorated_frame import WidgetDecoration, decorate_widget
from .glyph import center_glyph


class SkinnedSpinBox(DirectSpinBox):
    """
    A DirectSpinBox whose buttons are drawn with glyphs centered in their box
    """

    def __init__(self, parent=None, **kw):
        """
        Args:
            parent: The node the spin box is attached to
            kw: The options of a DirectSpinBox
        """
        DirectSpinBox.__init__(self, parent, **kw)
        # The glyphs are placed on the baseline of their text, not in the middle of their button. A button which
        # is not given a size by the skin is sized on its text, which is already where it should be.
        for button in (self.incButton, self.decButton):
            if button['frameSize'] is not None:
                center_glyph(button)

    def decorate(self, element: UIElement, skin: UISkin) -> Optional[WidgetDecoration]:
        """
        Draw the border and rounded corners of the spin box, as an entry when its value has the focus.

        Args:
            element: The skin element of the spin box
            skin: The skin of the ui

        Returns:
            The decoration of the spin box, or None when the skin defines nothing to decorate it with
        """
        decoration = decorate_widget(self, element, skin)
        if decoration is None:
            return None
        # The entry of the value is transparent: the focus is shown on the spin box, with its `focus` skin state
        value_entry = self.valueEntry
        commit_value = value_entry['focusOutCommand']

        def focus_out():
            # The spin box commits the value when its entry loses the focus
            commit_value()
            decoration.set_state(None)

        value_entry['focusInCommand'] = lambda: decoration.set_state('focus')
        value_entry['focusOutCommand'] = focus_out
        return decoration
