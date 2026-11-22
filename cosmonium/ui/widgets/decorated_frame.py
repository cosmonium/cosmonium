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

from direct.gui.DirectGuiBase import DirectGuiWidget
from panda3d.core import NodePath

from ..skin import UIElement, UISkin
from .rounded_geom import UnitScale, content_inset, frame_geom

TRANSPARENT = (0, 0, 0, 0)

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
