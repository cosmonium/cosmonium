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

"""Geometry for the frames of the widgets: rounded rectangles, borders and the clearance they need."""

from __future__ import annotations

from functools import lru_cache
from math import cos, radians
from typing import Any, Dict, Optional, Sequence, Tuple, Union

from direct.gui import DirectGuiGlobals as DGG
from panda3d.core import NodePath, Texture, TransparencyAttrib

from ...geometry.geometry import FrameGeom
from ..textures.circle_generator import CircleTextureGenerator

Color = Sequence[float]

# Cosine of 45 degrees, the direction in which a rounded corner eats the most into the content area.
COS_45 = cos(radians(45))


def content_inset(radius: float, border_width: float) -> float:
    """
    Extra space the border and, if rounded, the corner eat into the content area of a shape.

    A rounded corner needs more clearance than the plain border width so that content placed against
    the edge of the shape does not overlap it.

    Args:
        radius: The radius of the corners, in pixels
        border_width: The width of the border, in pixels

    Returns:
        The space to keep between the edge of the shape and its content, in pixels
    """
    if radius:
        return radius - (radius - border_width) * COS_45
    return border_width


def _color_key(color: Optional[Color]) -> Tuple[float, ...]:
    """Convert a color into a hashable key, used for lru caching."""
    return tuple(float(component) for component in color) if color is not None else (0.0, 0.0, 0.0, 0.0)


@lru_cache(maxsize=256)
def corner_texture(radius: float, border_width: float, border_color: tuple, inner_color: tuple) -> Texture:
    """Generate the texture of the corners, shared by all the shapes using the same look."""
    generator = CircleTextureGenerator(
        radius=radius,
        border_width=border_width,
        border_color=border_color,
        inner_color=inner_color,
    )
    return generator.generate_circle()


UnitScale = Union[float, Tuple[float, float]]


def scale_pair(scale: UnitScale) -> Tuple[float, float]:
    """Return the horizontal and vertical sizes of a unit given as a single value or as a pair."""
    if isinstance(scale, (int, float)):
        return (scale, scale)
    return (scale[0], scale[1])


def frame_geom(
    size: Tuple[float, float],
    color: Optional[Color],
    radius: float = 0.0,
    border_width: float = 0.0,
    border_color: Optional[Color] = None,
    scale: UnitScale = 1.0,
    origin: Tuple[float, float] = (0.0, 0.0),
) -> Optional[NodePath]:
    """
    Build the geometry of the frame of a widget, to be assigned to a DirectGui `geom` option.

    The frame is a filled rounded rectangle when it has a radius, a square outline when it only has a
    border, the background being then left to the widget's own `frameColor`, and nothing otherwise.
    The rectangle extends from its origin to the right and downward.
    Corner textures are shared between all the rectangles using the same radius and colors.

    Note:
        The returned node must not be moved: DirectGui composes the pose of a geometry with the one of the
        geometry it replaces, so the position of the rectangle is part of the node instead.

    Args:
        size: The width and height of the rectangle, in the coordinates of the widget it decorates
        color: The fill color of a rounded rectangle, transparent if None
        radius: The radius of the corners, in pixels, or 0 for square corners. It is clamped so the corners
            always fit the rectangle.
        border_width: The width of the border, in pixels, or 0 for no border
        border_color: The color of the border. Border is not drawn if not specified
        scale: The size in pixels of one unit of the widget coordinates, or its horizontal and vertical sizes,
            1 unless the widget itself is scaled
        origin: The position of the top left corner of the rectangle, in the coordinates of the widget

    Returns:
        The geometry of the frame, or None when there is nothing to draw
    """
    width, height = size
    scale_x, scale_z = scale_pair(scale)
    if border_color is None:
        border_width = 0.0
    if radius:
        radius = max(1.0, min(radius, width * scale_x / 2, height * scale_z / 2))
        border_width = min(border_width, radius)
        texture = corner_texture(
            round(radius, 2),
            round(border_width, 2),
            _color_key(border_color if border_width else color),
            _color_key(color),
        )
        geom = FrameGeom((width, height), (radius / scale_x, radius / scale_z), texture=True, fill=True)
        geom.set_texture(texture)
        geom.set_transparency(TransparencyAttrib.M_alpha)
    elif border_width:
        geom = FrameGeom((width, height), (border_width / scale_x, border_width / scale_z), texture=False)
        geom.set_color(*border_color)
    else:
        return None
    geom.set_pos(origin[0], 0, origin[1])
    root = NodePath('frame-geom')
    geom.reparent_to(root)
    return root


def rounded_geom(
    size: Tuple[float, float],
    radius: float,
    color: Color,
    border_width: float = 0.0,
    border_color: Optional[Color] = None,
    scale: UnitScale = 1.0,
    origin: Tuple[float, float] = (0.0, 0.0),
) -> NodePath:
    """
    Build the geometry of a filled rounded rectangle, see `frame_geom`.

    Args:
        size: The width and height of the rectangle, in the coordinates of the widget it decorates
        radius: The radius of the corners, in pixels. It is clamped so the corners always fit the rectangle.
        color: The fill color
        border_width: The width of the border, in pixels, or 0 for no border
        border_color: The color of the border, ignored without border
        scale: The size in pixels of one unit of the widget coordinates
        origin: The position of the top left corner of the rectangle, in the coordinates of the widget

    Returns:
        The geometry of the rounded rectangle
    """
    return frame_geom(size, color, max(radius, 1.0), border_width, border_color, scale, origin)


def rounded_frame_options(
    radius: float,
    colors: Sequence[Color],
    border_width: float = 0.0,
    border_color: Optional[Color] = None,
) -> Dict[str, Any]:
    """
    Build the DirectGui options drawing the frame of a widget as a rounded rectangle, whatever its size.

    Unlike `rounded_geom`, the frame configured is a geometry Panda3D manages itself.
    Panda3D stretches the 9 slices texture between the corners of the texture, every time the frame is resized.
    It is meant for the widgets whose size is not set by the code drawing them, but dynamically updated.

    Note: The widget must be drawn with transparency.

    Args:
        radius: The radius of the corners, in the units of the widget (pixels when it is not scaled)
        colors: The color of every visual state of the widget, a single color for a widget with only one
        border_width: The width of the border, in the same units, or 0 for no border
        border_color: The color of the border, ignored without border

    Returns:
        The DirectGui options to set on the widget
    """
    border_width = min(border_width, radius) if border_color is not None else 0.0
    textures = [
        corner_texture(
            round(radius, 2),
            round(border_width, 2),
            _color_key(border_color if border_width else color),
            _color_key(color),
        )
        for color in colors
    ]
    return {
        'relief': DGG.TEXTUREBORDER,
        'frameTexture': textures if len(textures) > 1 else textures[0],
        # The colors are the ones of the textures
        'frameColor': (1, 1, 1, 1),
        'borderWidth': (radius, radius),
        # The corners are the quarters of the texture
        'borderUvWidth': (0.5, 0.5),
    }


def enable_frame_alpha(widget: NodePath) -> None:
    """
    Blend the frame of a widget with the transparent pixels of its texture.

    Args:
        widget: The widget, and its components, drawn by `rounded_frame_options`
    """
    widget.set_transparency(TransparencyAttrib.M_alpha)
