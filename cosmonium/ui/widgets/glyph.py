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

"""Helpers to draw icon font glyphs inside DirectGui widgets."""

from __future__ import annotations

from typing import TYPE_CHECKING

from direct.gui import DirectGuiGlobals as DGG
from direct.gui.DirectGuiBase import DirectGuiWidget
from direct.gui.OnscreenText import OnscreenText

if TYPE_CHECKING:
    from ..skin import UIElement, UISkin


def center_glyph(widget: DirectGuiWidget, component: str = 'text0') -> bool:
    """
    Center the glyph of a widget on the origin of the widget.

    Text is centered relative to its baseline, for icons this means they would sit off-center.
    Instead, we takes the tight bounds of the glyph and the text is moved so that its center is
    on the origin of the widget.

     Note: this function assumes that every state of a widget shows the same glyph.
    Args:
        widget: The widget holding the glyph as its text
        component: The text component to measure.

    Returns:
        True if the glyph was moved, False when the widget has no glyph
    """
    if not widget.hascomponent(component):
        return False
    text = widget.component(component)
    bounds = text.get_tight_bounds()
    if bounds is None:
        return False
    low, high = bounds
    # The tight bounds include the current position of the text, so the shift is relative to it
    pos_x, pos_z = text.getTextPos()
    center_x = (low.x + high.x) / 2
    center_z = (low.z + high.z) / 2
    widget['text_pos'] = (pos_x - center_x, pos_z - center_z)
    return True


def bind_hover_color(frame: DirectGuiWidget, text: OnscreenText, element: UIElement, skin: UISkin) -> bool:
    """
    Change the color of a text while the mouse is over the frame holding it.

    Args:
        frame: The widget catching the mouse
        text: The text, or glyph, to color
        element: The skin element of the text, whose `hover` state gives the color of the text under the mouse
        skin: The skin of the ui

    Returns:
        True if the skin has a color for the hovered text, False when the text does not react to the mouse
    """
    normal = skin.get(element).text_color
    hover = skin.get(element, 'hover').text_color
    if hover is None or hover == normal:
        return False
    frame.bind(DGG.WITHIN, lambda _event: text.setFg(hover))
    frame.bind(DGG.WITHOUT, lambda _event: text.setFg(normal))
    return True
