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

"""A drop-down list with rounded corners and an icon font indicator."""

from __future__ import annotations

from typing import Optional, Tuple

from direct.gui import DirectGuiGlobals as DGG
from direct.gui.DirectOptionMenu import DirectOptionMenu
from direct.showbase import ShowBaseGlobal

from .glyph import center_glyph
from .rounded_geom import content_inset, rounded_geom

TRANSPARENT = (0, 0, 0, 0)

# The edges of the screen, in the coordinates of render2d
SCREEN_MIN = -1.0
SCREEN_MAX = 1.0


class SkinnedOptionMenu(DirectOptionMenu):
    """
    A DirectOptionMenu decorated by its skin;
    - The button and the list of items can have rounded corners (`buttonRadius` and `popupRadius`)
    - he button can have a border and some room around its content
    - The list can have a border and some room around its items
    - A rounded list is a drop-down panel: it opens under the button, as wide as the button, or above it when
      the screen has more room for it there. Otherwise it overlays the button.
    - Whatever its placement, the list is kept inside the four edges of the screen, so a menu placed against
      any edge of the screen, opens towards the free side
    - The indicator that tells the button opens a list can be a glyph of an icon font, which is centered
      in its box

    Notes:
    - The options given to the option menu override the ones set by the skin.
    -  All the options of this class are in pixels.
    """

    def __init__(self, parent=None, **kw):
        """
        Args:
            parent: The node the menu is attached to
            kw: The options of a DirectOptionMenu, plus the options of this class, as set by the skin
        """
        optiondefs = (
            # Radius of the corners of the button, in pixels. Not rounded when 0
            ('buttonRadius', 0, DGG.INITOPT),
            # Width of the border of the button, in pixels, and its color
            ('buttonBorderWidth', 0, DGG.INITOPT),
            ('buttonBorderColor', None, DGG.INITOPT),
            # Room between the content of the button and its border, in pixels: left, right, bottom and top
            ('buttonPadding', (0, 0, 0, 0), DGG.INITOPT),
            # Don't cover the button with the list when it opens
            ('popupDropdown', True, DGG.INITOPT),
            # Radius of the corners of the list, in pixels. Not rounded when 0
            ('popupRadius', 0, DGG.INITOPT),
            # Width of the border of the list, in pixels, and its color
            ('popupBorderWidth', 0, DGG.INITOPT),
            ('popupBorderColor', None, DGG.INITOPT),
            # Room between the edge of the list and its items, in pixels, horizontally and vertically
            ('popupPadding', (0, 0), DGG.INITOPT),
            # Space between the button and its list, in pixels
            ('popupGap', 0, DGG.INITOPT),
            # Color of the text of the item under the mouse, the one of the other items if not set
            ('highlightTextColor', None, DGG.INITOPT),
        )
        # The color of the items is not readable back from the items themselves
        self._item_text_color = kw.get('item_text_fg')
        # The colors of the button, one per state, are painted by rounded geometry, the frame is transparent
        self._button_colors = None
        if kw.get('buttonRadius') or kw.get('buttonBorderWidth'):
            self._button_colors = self._state_colors(kw.get('frameColor'))
            kw['frameColor'] = TRANSPARENT
        self.defineoptions(kw, optiondefs)
        DirectOptionMenu.__init__(self, parent, **kw)
        center_glyph(self.popupMarker)
        self.initialiseoptions(SkinnedOptionMenu)

    @staticmethod
    def _state_colors(colors):
        """Return the colors of the four states of the button (ready, press, rollover, disabled) from a color option."""
        if colors is None:
            return None
        if isinstance(colors, (list, tuple)) and colors and not isinstance(colors[0], (int, float)):
            colors = list(colors)
            return [colors[min(i, len(colors) - 1)] for i in range(4)]
        return [colors] * 4

    def setItems(self):
        """Create the items of the list, then update the button and the list."""
        DirectOptionMenu.setItems(self)
        if not self['items']:
            return
        self._decorate_button()
        self._decorate_popup()

    def _decorate_button(self) -> None:
        """Decorate the button with rounded corners, a border and some room around its content."""
        radius, border_width = self['buttonRadius'], self['buttonBorderWidth']
        padding = self['buttonPadding']
        if not (radius or border_width or any(padding)):
            return
        if not self.initFrameSize:
            self._fit_button_content()
        unit = self.get_sx()
        # The frame grows to keep the content clear of the border and of the corners, as the text stays where it is
        inset = content_inset(radius, border_width)
        left, right, bottom, top = self['frameSize']
        left, right = left - (padding[0] + inset) / unit, right + (padding[1] + inset) / unit
        bottom, top = bottom - (padding[2] + inset) / unit, top + (padding[3] + inset) / unit
        self['frameSize'] = (left, right, bottom, top)
        if self._button_colors is None:
            return
        self['geom'] = [
            rounded_geom(
                (right - left, top - bottom),
                radius,
                color,
                border_width=border_width,
                border_color=self['buttonBorderColor'],
                scale=unit,
                origin=(left, top),
            )
            for color in self._button_colors
        ]

    def _fit_button_content(self) -> None:
        """
        Make the content box of the button as wide as the widest label followed by the marker, and as high as a
        line of text.
        """
        text = self.component('text0')
        line_height = text.textNode.get_line_height() * text.get_sz()
        baseline = text.getTextPos()[1]
        # The same height as the one of a PGEntry: the descenders below the baseline, the ascenders above it
        bottom, top = baseline - 0.3 * line_height, baseline + line_height
        left, right, _, _ = self['frameSize']
        label_bounds = [self._label_bounds(index) for index in range(len(self['items']))]
        label_bounds = [bounds for bounds in label_bounds if bounds is not None]
        if label_bounds and not self.initPopupMarkerPos:
            # The items and the button show their labels at the same place, the widest label sets the width
            left = min(bounds[0] for bounds in label_bounds)
            labels_right = max(bounds[1] for bounds in label_bounds)
            marker = self.popupMarker
            # The margin is only kept between the labels and the marker: on the other side, the padding of the
            # button already keeps the marker away from the border, a margin would add a gap
            margin = self['popupMarkerBorder'][0]
            marker_width = marker.getWidth() * marker.getScale()[0]
            # A glyph does not fill its box, the empty space around it would add to the gap
            # only its tight bounds is kept
            bounds = marker.component('text0').get_tight_bounds() if marker.hascomponent('text0') else None
            if bounds is not None:
                marker_width = min(marker_width, (bounds[1].x - bounds[0].x) * marker.getScale()[0])
            marker.set_pos(labels_right + margin + marker_width / 2, 0, (bottom + top) / 2)
            right = labels_right + margin + marker_width
        self['frameSize'] = (left, right, bottom, top)

    def _label_bounds(self, index: int) -> Optional[Tuple[float, float]]:
        """The horizontal extent of the label of an item, in the coordinates of the item."""
        # The state node holding the text is at the origin of the item
        bounds = self.component(f'item{index}').component('text0').get_tight_bounds()
        if bounds is None:
            return None
        low, high = bounds
        return (low.x, high.x)

    def _decorate_popup(self) -> None:
        """Decorate the list with rounded corners, a border and some room around its items."""
        radius = self['popupRadius']
        if not radius:
            return
        unit = self.get_sx()
        popup = self.popupMenu
        inset = content_inset(radius, self['popupBorderWidth'])
        pad_x, pad_z = ((padding + inset) / unit for padding in self['popupPadding'])
        # The list is at least as wide as the button, the items filling it so that they highlight as a whole
        button_left, button_right, _, _ = self['frameSize']
        width = max(self.maxWidth, button_right - button_left - 2 * pad_x)
        if width > self.maxWidth:
            self.maxWidth = width
            self.maxX = self.minX + width
            for index in range(len(self['items'])):
                self.component(f'item{index}')['frameSize'] = (self.minX, self.maxX, self.minZ, self.maxZ)
        left, right, bottom, top = -pad_x, width + pad_x, -self.maxHeight * len(self['items']) - pad_z, pad_z
        popup['frameSize'] = (left, right, bottom, top)
        color = popup['frameColor']
        popup['relief'] = DGG.FLAT
        popup['frameColor'] = TRANSPARENT
        popup['geom'] = rounded_geom(
            (right - left, top - bottom),
            radius,
            color,
            border_width=self['popupBorderWidth'],
            border_color=self['popupBorderColor'],
            scale=unit,
            origin=(left, top),
        )

    def _highlightItem(self, item, index):
        DirectOptionMenu._highlightItem(self, item, index)
        if self['highlightTextColor'] is not None:
            item['text_fg'] = self['highlightTextColor']

    def _unhighlightItem(self, item, frameColor):
        DirectOptionMenu._unhighlightItem(self, item, frameColor)
        if self['highlightTextColor'] is not None and self._item_text_color is not None:
            item['text_fg'] = self._item_text_color

    def showPopupMenu(self, event=None):
        """Open the list, under the button when it is a drop-down panel, and keep it inside the screen."""
        DirectOptionMenu.showPopupMenu(self, event)
        if self['popupDropdown']:
            self._drop_down()
        self._keep_popup_on_screen()

    def _popup_screen_bounds(self) -> Tuple[float, float, float, float]:
        """The (left, right, bottom, top) edges of the list, in render2d coordinates."""
        popup = self.popupMenu
        # The frame size is used as getBounds() is empty for a frame without geometry
        left, right, bottom, top = popup['frameSize']
        pos = popup.get_pos(ShowBaseGlobal.render2d)
        scale = popup.get_scale(ShowBaseGlobal.render2d)
        return (pos.x + left * scale.x, pos.x + right * scale.x, pos.z + bottom * scale.z, pos.z + top * scale.z)

    def _drop_down(self) -> None:
        """Open the list under the button, or above it when the screen has more room for it there."""
        popup = self.popupMenu
        gap = self['popupGap'] / self.get_sx()
        button_left, _, button_bottom, button_top = self['frameSize']
        popup_left, _, popup_bottom, popup_top = popup['frameSize']
        popup.set_pos(self, button_left - popup_left, 0, button_bottom - gap - popup_top)
        _, _, below_bottom, below_top = self._popup_screen_bounds()
        if below_bottom >= SCREEN_MIN:
            return
        popup.set_z(self, button_top + gap - popup_bottom)
        _, _, above_bottom, above_top = self._popup_screen_bounds()
        room_below = below_top - SCREEN_MIN
        room_above = SCREEN_MAX - above_bottom
        if above_top > SCREEN_MAX and room_below >= room_above:
            # The list fits nowhere, it is shown where most of it is visible
            popup.set_z(self, button_bottom - gap - popup_top)

    def _keep_popup_on_screen(self) -> None:
        """Move the list inside the edges of the screen, its left and top edges first when it is too large."""
        left, right, bottom, top = self._popup_screen_bounds()
        shift_x = _shift_inside(left, right, keep_low=True)
        shift_z = _shift_inside(bottom, top, keep_low=False)
        if shift_x or shift_z:
            root = ShowBaseGlobal.render2d
            pos = self.popupMenu.get_pos(root)
            self.popupMenu.set_pos(root, pos.x + shift_x, pos.y, pos.z + shift_z)


def _shift_inside(low: float, high: float, keep_low: bool) -> float:
    """
    Compute the shift moving a range in render2d coordinates inside the screen.

    Args:
        low: The lower bound of the range
        high: The upper bound of the range
        keep_low: True to keep the lower bound visible when the range is larger than the screen, False to keep the
            upper one

    Returns:
        The shift to apply to the range
    """
    shift = 0.0
    if keep_low:
        if high > SCREEN_MAX:
            shift = SCREEN_MAX - high
        if low + shift < SCREEN_MIN:
            shift = SCREEN_MIN - low
    else:
        if low < SCREEN_MIN:
            shift = SCREEN_MIN - low
        if high + shift > SCREEN_MAX:
            shift = SCREEN_MAX - high
    return shift
