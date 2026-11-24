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

"""A button styled and decorated by its skin, labelled with a text or with an icon glyph."""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable, Iterable, Optional, Union

from direct.gui import DirectGuiGlobals as DGG
from direct.gui.DirectButton import DirectButton
from panda3d.core import MouseButton, TextNode

from .decorated_frame import BUTTON_STATES, WidgetDecoration, decorate_widget
from .glyph import center_glyph

if TYPE_CHECKING:
    from ..skin import UIElement, UISkin

SkinState = Optional[Union[str, Iterable[str]]]


class SkinnedButton(DirectButton):
    """
    A DirectButton styled and decorated by its skin:
    - The colors and the font of every visual state (ready, pressed, hovered and disabled) come from the skin
      element of the button
    - The border, rounded corners and padding of the skin are drawn around the label, using `WidgetDecoration`
    - An icon button shows a single glyph of an icon font, stretched to the `width` and `height` of the skin and
      centered. With `fit_glyph`, the glyph is scaled so that it fills the button.
    - Custom states can be added to the button, with their own colors and font.
    - The skin state of the button and its label can be changed once the button is created

    Note: The options given to the button override the ones set by the skin.
    """

    def __init__(
        self,
        parent=None,
        *,
        element: UIElement,
        skin: UISkin,
        icon: bool = False,
        fit_glyph: bool = False,
        skin_state: SkinState = None,
        **kw,
    ):
        """
        Args:
            parent: The node the button is attached to
            element: The skin element of the button
            skin: The skin of the ui
            icon: True when the label of the button is a single glyph drawn in the box given by the skin
            fit_glyph: True to scale the glyph of an icon button so that it fills its box
            skin_state: Initial custom state of the button, or None
            kw: The options of a DirectButton, overriding the ones of the skin
        """
        self.element = element
        self.skin = skin
        self.icon = icon
        self.fit_glyph = fit_glyph
        self.skin_state = skin_state
        # The options given explicitly are kept when the look of the button is changed
        self._overrides = frozenset(kw)
        options = {'relief': DGG.FLAT, **self._skin_options(skin_state), **kw}
        DirectButton.__init__(self, parent, **options)
        self.initialiseoptions(SkinnedButton)
        self._place_glyph()
        # An icon button has a fixed size, its border is drawn inside it.
        # The other buttons grow to keep their label clear of their border.
        self.decoration: Optional[WidgetDecoration] = decorate_widget(
            self, element, skin, BUTTON_STATES, state=skin_state, grow=not icon
        )

    def _skin_options(self, state: SkinState) -> dict:
        """The DirectGui options of the button in the given skin state."""
        # The options the skin leaves unset keep the defaults of DirectGui
        style = self.skin.get_style(self.element, state=state)
        options = {key: value for key, value in style.items() if value is not None}
        if self.icon:
            width, height = self.skin.get(self.element, state).resolved_size(self.element, self.skin)
            options.update(
                {
                    'frameSize': (-width / 2, width / 2, -height / 2, height / 2),
                    # The em of the font is stretched to the box, the glyph is then centered in it
                    'text_scale': (width, height),
                    'text_align': TextNode.A_center,
                }
            )
        return options

    def _place_glyph(self) -> None:
        """Scale the glyph of an icon button to its box if requested, and center it in the box."""
        if not self.icon:
            return
        if self.fit_glyph:
            self._fit_glyph()
        center_glyph(self)

    def _fit_glyph(self) -> None:
        if not self.hascomponent('text0'):
            return
        left, right, bottom, top = self['frameSize']
        # Start from the scale of the skin, the glyph may have been fitted for another label
        self['text_scale'] = (right - left, top - bottom)
        bounds = self.component('text0').get_tight_bounds()
        if bounds is None:
            return
        low, high = bounds
        width, height = high.x - low.x, high.z - low.z
        if width <= 0 or height <= 0:
            return
        ratio = min((right - left) / width, (top - bottom) / height)
        scale_x, scale_z = self['text_scale']
        self['text_scale'] = (scale_x * ratio, scale_z * ratio)

    def set_skin_state(self, state: SkinState) -> None:
        """
        Change the custom state of the button, and update its look accordingly.

        Args:
            state: The skin state(s) of the button, or None
        """
        if state == self.skin_state:
            return
        self.skin_state = state
        for key, value in self._skin_options(state).items():
            if key not in self._overrides:
                self[key] = value
        if self.decoration is not None:
            self.decoration.resolve(state)
        self._refresh()

    def set_text(self, text: str) -> None:
        """
        Change the label of the button, its frame and decoration following the new label.

        Args:
            text: The new label, or glyph for an icon button
        """
        self['text'] = text
        self._refresh()

    def _refresh(self) -> None:
        if self.icon:
            self._place_glyph()
            if self.decoration is not None:
                self.decoration.update()
        else:
            # The decoration follows the frame, see `WidgetDecoration`
            self.resetFrameSize()

    def set_context_command(self, command: Callable[[], None]) -> None:
        """
        Call a command when the button is clicked with the right mouse button.

        Args:
            command: The command to call
        """
        # Only the left button clicks a button by default
        self.guiItem.addClickButton(MouseButton.three())
        self.bind(DGG.B3CLICK, lambda _event: command())
