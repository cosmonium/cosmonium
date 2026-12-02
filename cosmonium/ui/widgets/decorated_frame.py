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

"""Background/border/rounded-corner frame decoration."""

from __future__ import annotations

from typing import Iterable, Optional, Tuple

from direct.gui import DirectGuiGlobals as DGG
from direct.gui.DirectCheckButton import DirectCheckButton
from direct.gui.DirectGuiBase import DirectGuiWidget
from panda3d.core import NodePath

from ..skin import UIElement, UISkin, normalize_classes
from .rounded_geom import UnitScale, content_inset, frame_geom, scale_pair

TRANSPARENT = (0, 0, 0, 0)

# Skin states of the visual states of the DirectGUI widgets, in the order used by DirectGUI.
#
# A DirectButton (and so a DirectOptionMenu or DirectCheckButton) has 4 visual states
BUTTON_STATES = (None, 'active', 'hover', 'disabled')
# A DirectEntry has 3 visual states: with the focus, without it, and disabled
ENTRY_STATES = ('focus', None, 'disabled')
# The indicator of a DirectCheckButton has 2 visual states: unchecked and checked
INDICATOR_STATES = (None, 'active')
# A DirectFrame has a single visual state
FRAME_STATES = (None,)


def scale_in(widget: NodePath, reference: NodePath) -> Tuple[float, float]:
    """
    Compute the size of one unit of a widget, in the unit of an ancestor.

    The frame of a component of a scaled widget (the thumb of a slider, options list), is in the units of
    the widget that is scaled by its parent: the sizes of the skin must be converted accordingly.

    Args:
        widget: The component widget
        reference: The node defining the scale, usually the parent of the top-level widget

    Returns:
        The horizontal and vertical size of one unit of the widget
    """
    scale = widget.get_scale(reference)
    return (scale[0], scale[2])


class FrameDecoration:
    """Background color, border and rounded-corner geometry for a DirectFrame."""

    def __init__(
        self,
        element: UIElement,
        skin: UISkin,
        state: Optional[Iterable[str]] = None,
        background_property: str = 'background_color',
        default_border_width: float = 0.0,
    ):
        """
        Args:
            element: The skin element of the frame
            skin: The skin of the ui
            state: The skin state(s) to resolve the look of the frame for, or None
            background_property: The property of the skin giving the color of the background
            default_border_width: The width of the border, in pixels, when the skin gives a border color
                but no width
        """
        style = skin.get(element, state)
        self.background_color = getattr(style, background_property)
        self.border_color = style.border_color
        self.border_width = style.get_length('border_width', element, skin, default=default_border_width)
        self.corner_radius = style.get_length('border_radius', element, skin)

    @property
    def has_border(self) -> bool:
        return bool(self.border_width and self.border_color is not None)

    @property
    def has_geom(self) -> bool:
        """True if the frame is drawn, at least in part, by a geometry."""
        return bool(self.corner_radius) or self.has_border

    @property
    def content_inset(self) -> float:
        """Extra space the border and, if rounded, the corner eats into the content area.

        A rounded corner needs more clearance than the plain border width so that content placed
        against the edge of the frame does not overlap it.
        """
        return content_inset(self.corner_radius, self.border_width)

    def frame_color(self) -> Optional[Tuple[float, float, float, float]]:
        """The color to assign to the DirectFrame's own `frameColor`.

        Transparent when rounded corners are drawn via geometry instead (a square background
        would otherwise show past the rounded corner), plain background color otherwise.
        """
        if self.corner_radius:
            return TRANSPARENT
        return self.background_color

    def build_geom(
        self, size: Tuple[float, float], origin: Tuple[float, float] = (0.0, 0.0), unit_scale: UnitScale = 1.0
    ) -> Optional[NodePath]:
        """
        Build the geometry to assign to a DirectFrame `geom` option, see `frame_geom`.

        Args:
            size: The (width, height) of the frame, in the units of the frame.
            origin: The (left, top) corner of the frame, in the units of the frame.
            unit_scale: Size of one unit of the frame, in pixels, or the horizontal and vertical sizes.
                The border width and the corner radius, given in pixels by the skin, are converted accordingly.

        Returns:
            The geometry, or None when there is nothing to draw.

        Note:
            Must be be called each time the frame size changes.
        """
        return frame_geom(
            size,
            self.background_color,
            self.corner_radius,
            self.border_width,
            self.border_color,
            unit_scale,
            origin,
        )

    def apply(self, frame: DirectGuiWidget, size: Tuple[float, float]) -> None:
        """
        Draw the decoration on a frame whose top left corner is its origin, and resize the frame to `size`.

        Args:
            frame: The frame to draw, its frame color and geometry are replaced
            size: The (width, height) of the frame, in pixels
        """
        frame['frameSize'] = (0, size[0], -size[1], 0)
        frame['frameColor'] = self.frame_color() or TRANSPARENT
        frame['geom'] = self.build_geom(size)


def _combine_states(*states) -> Optional[frozenset]:
    """Merge several skin states (each a state name, an iterable of state names or None) into one set."""
    result = frozenset()
    for state in states:
        result |= normalize_classes(state) or frozenset()
    return result or None


class WidgetDecoration:
    """
    Background color, border, rounded corners and padding of a DirectGUI widget.

    The border and corners are drawn by geometries, one for each visual state of the widget.

    The frame of the widget is grown by the width of the border and the padding so that the content of
    the widget is not overlapped by the border.
    Widgets with a size set by the skin or the application should not grow, the border is then drawn
    inside the frame.

    Note: The decoration follows the frame of the widget when it is resized with `resetFrameSize()`.
    But a frame resized by setting its `frameSize` is not tracked.
    """

    def __init__(
        self,
        widget: DirectGuiWidget,
        element: UIElement,
        skin: UISkin,
        states: Tuple[Optional[str], ...] = FRAME_STATES,
        state: Optional[Iterable[str]] = None,
        grow: bool = True,
        unit_scale: Optional[UnitScale] = None,
        background_property: str = 'background_color',
    ):
        """
        Args:
            widget: The widget to decorate
            element: The skin element of the widget
            skin: The skin of the ui
            states: The skin state of each visual state of the widget
            state: Extra custom skin states added to every visual state
            grow: True to grow the frame of the widget by the border and padding, False to draw them
                inside the frame
            unit_scale: Size of one unit of the frame of the widget, in pixels, or the horizontal and vertical
                sizes, or None to use the scale of the widget. It must be given when the widget is the child of
                a scaled widget, see `scale_in()`.
            background_property: The property of the skin giving the color of the background
        """
        self.widget = widget
        self.element = element
        self.skin = skin
        self.states = states
        self.grow = grow
        self.unit_scale = unit_scale
        self.background_property = background_property
        self.decorations = []
        self.padding = (0.0, 0.0, 0.0, 0.0)
        # The frame of the widget before the decoration is applied
        self.base_frame = None
        self.resolve(state)

    def resolve(self, state: Optional[Iterable[str]] = None) -> None:
        """Resolve the look of every visual state of the widget from the skin."""
        self.decorations = [
            FrameDecoration(self.element, self.skin, _combine_states(state, visual_state), self.background_property)
            for visual_state in self.states
        ]
        self.padding = self.skin.get(self.element, state).get_edge_lengths('padding', self.element, self.skin)

    @property
    def is_needed(self) -> bool:
        """True if the skin defines something to decorate the widget with."""
        return any(decoration.has_geom for decoration in self.decorations) or any(self.padding)

    def attach(self, track: bool = True) -> None:
        """
        Decorate the widget.

        Args:
            track: True to keep the decoration in sync with the frame of the widget when it is resized with
                `resetFrameSize()`
        """
        widget = self.widget
        self.base_frame = tuple(widget.guiItem.getFrame())
        if track:
            original_set_frame_size = widget.setFrameSize

            def set_frame_size(fClearFrame=0, grow=None):
                # The decoration is part of the bounds of the widget, remove it to measure the content only
                self._clear()
                # Measure the content of the widget, not the decorated frame
                widget.__dict__.pop('getBounds', None)
                original_set_frame_size(fClearFrame)
                self.base_frame = tuple(widget.guiItem.getFrame())
                self.update(grow)

            def set_frame_size_option():
                # A frame given by a layout is the room of the widget, the decoration must not outgrow it
                set_frame_size(grow=False)

            widget.setFrameSize = set_frame_size
            # The options keep the method that was current when they were defined, so the layouts, which resize
            # the widgets by setting their `frameSize` option, would bypass the decoration.
            widget._optionInfo['frameSize'][DGG._OPT_FUNCTION] = set_frame_size_option
        self.update()

    def set_state(self, state: Optional[Iterable[str]]) -> None:
        """
        Change the custom states of the widget.

        Args:
            state: The skin state added to every visual state of the widget, or None
        """
        self.resolve(state)
        self.update()

    def _clear(self) -> None:
        if self.widget.hascomponent('geom0'):
            self.widget.clearGeom()

    def _insets(self, unit_scale: Tuple[float, float]) -> Tuple[float, float, float, float]:
        """The space between the content and the border of the frame, in the units of the widget."""
        border = max(decoration.content_inset for decoration in self.decorations)
        left, right, bottom, top = (border + padding for padding in self.padding)
        return (left / unit_scale[0], right / unit_scale[0], bottom / unit_scale[1], top / unit_scale[1])

    def update(self, grow: Optional[bool] = None) -> None:
        """
        Rebuild the frame and the geometries of the widget.

        Args:
            grow: True to grow the frame by the border and padding, False to draw them inside the frame,
                or None to follow the setting of the decoration
        """
        widget = self.widget
        if grow is None:
            grow = self.grow
        unit_scale = scale_pair(self.unit_scale or (widget.get_sx() or 1.0, widget.get_sz() or 1.0))
        left, right, bottom, top = self.base_frame
        if grow:
            inset_left, inset_right, inset_bottom, inset_top = self._insets(unit_scale)
            left, right = left - inset_left, right + inset_right
            bottom, top = bottom - inset_bottom, top + inset_top
            frame = [left, right, bottom, top]
            widget.guiItem.setFrame(*frame)
            widget.bounds = frame
            # The widgets measure their content to compute their bounds, and some, like the entries, do not
            # even take their geometry into account: the layouts must get the size of the decorated frame.
            widget.getBounds = lambda state=0: list(frame)
        # Some widgets, like the sliders, only show a part of their frame
        visible_x, visible_z = widget['frameVisibleScale']
        width, height = (right - left) * visible_x, (top - bottom) * visible_z
        size = (width, height)
        origin = ((left + right - width) / 2, (top + bottom + height) / 2)
        self._clear()
        geoms = []
        for decoration in self.decorations:
            geom = decoration.build_geom(size, origin, unit_scale)
            # A state is never left without geometry as DirectGUI would stop creating the geometries of the next states
            geoms.append(geom if geom is not None else NodePath('empty'))
        if any(decoration.corner_radius for decoration in self.decorations):
            # The rounded corners are drawn by the geometry, a square frame would show past them
            colors = [decoration.frame_color() for decoration in self.decorations]
            widget['frameColor'] = [color if color is not None else TRANSPARENT for color in colors]
        widget['geom'] = geoms


def decorate_widget(
    widget: DirectGuiWidget,
    element: UIElement,
    skin: UISkin,
    states: Tuple[Optional[str], ...] = FRAME_STATES,
    state: Optional[Iterable[str]] = None,
    grow: bool = True,
    track: bool = True,
    unit_scale: Optional[UnitScale] = None,
    background_property: str = 'background_color',
) -> Optional[WidgetDecoration]:
    """
    Draw the border and rounded corners of a widget, when the skin defines some.

    Args:
        widget: The widget to decorate
        element: The skin element of the widget
        skin: The skin of the ui
        states: The skin state of each visual state of the widget, see `WidgetDecoration`
        state: Extra custom states added to every visual state
        grow: True to grow the frame of the widget by the border and padding, False to draw them
            inside the frame
        track: True to keep the decoration in sync with the frame of the widget when it is resized with
            `resetFrameSize()`
        unit_scale: Size of one unit of the frame of the widget, in pixels, or the horizontal and vertical
            sizes, or None to use the scale of the widget. It must be given when the widget is the child of
            a scaled widget, see `scale_in()`.
        background_property: The property of the skin giving the color of the background

    Returns:
        The decoration of the widget, or None when the skin defines nothing to decorate it with and the
        widget is left untouched.
    """
    decoration = WidgetDecoration(widget, element, skin, states, state, grow, unit_scale, background_property)
    if not decoration.is_needed:
        return None
    decoration.attach(track)
    return decoration


def decorate_check_button(button: DirectCheckButton, element: UIElement, skin: UISkin) -> Optional[WidgetDecoration]:
    """
    Draw the border and rounded corners of a check button and of its indicator.

    Args:
        button: The check button to decorate
        element: The skin element of the check button
        skin: The skin of the ui

    Returns:
        The decoration of the check button, or None when the skin defines nothing to decorate it with
    """
    # Same element as the one used by the skin to style the indicator
    indicator_element = UIElement(parent=element, type_='button', class_='indicator')
    if decorate_widget(button.indicator, indicator_element, skin, INDICATOR_STATES) is not None:
        # The button reserves the room of its indicator
        button.resetFrameSize()
    # The room between the indicator and the border is the box border of the check button: the indicator is
    # positioned from the frame, so the decoration can only be drawn inside the frame when a layout resizes it.
    decoration = WidgetDecoration(button, element, skin, BUTTON_STATES, grow=False)
    if not decoration.is_needed:
        return None
    button['boxBorder'] = max(decoration._insets(scale_pair((button.get_sx(), button.get_sz()))))
    button.resetFrameSize()
    decoration.attach()
    return decoration
