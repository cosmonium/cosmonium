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

"""Helpers to render the line based annotations.

The lines are rendered as wide antialiased lines using a geometry shader, see WideLineGeometryControl.

The lines are described as strips of consecutive vertices, so that the wide lines can join the
segments of a line together.
"""

from __future__ import annotations

from panda3d.core import Geom, GeomLinestripsAdjacency, GeomPrimitive, NodePath

from ...appearances import ModelAppearance
from ...shaders.geometry.wideline import WideLineGeometryControl
from ...shaders.lighting.wideline import WideLineLightingModel
from ...shaders.rendering import RenderingShader
from ...utils import TransparencyBlend


class LineStrips:
    """List of line strips, each one made of consecutive vertices of a vertex data."""

    def __init__(self) -> None:
        self.strips: list[tuple[int, int, bool]] = []

    def add_strip(self, first: int, count: int, closed: bool = False) -> None:
        """Add a line strip made of the vertices first to first + count - 1.

        If closed is True, the last vertex is linked back to the first one.
        """
        if count < 2:
            return
        self.strips.append((first, count, closed and count > 2))

    def make_primitive(self) -> GeomPrimitive:
        """Create the primitive drawing the line strips.

        The line strips have adjacency, the adjacent vertices are used by the wide lines
        to join the segments together. A duplicated end vertex indicates the absence of neighbour.
        """
        primitive = GeomLinestripsAdjacency(Geom.UH_static)
        for first, count, closed in self.strips:
            last = first + count - 1
            if closed:
                primitive.add_vertex(last)
                primitive.add_consecutive_vertices(first, count)
                primitive.add_vertices(first, first + 1)
            else:
                primitive.add_vertex(first)
                primitive.add_consecutive_vertices(first, count)
                primitive.add_vertex(last)
            primitive.close_primitive()
        return primitive


class FlatLinesShader:
    """Appearance and shader of plain antialiased lines.

    The color of the lines is the flat color of the node or geom, multiplied by the color scale. The lines are
    blended using premultiplied alpha, so they keep their color over bright objects, and the alpha channel of the
    color or of the color scale fades the lines out.

    When enable_fade is True, the vertex data must also contain a "fade" column, a per-vertex factor applied to the
    lines.
    When enable_vertex_color is True, the vertex data must also contain a "color" column, the per-vertex color of the
    lines.
    """

    def __init__(self, enable_fade: bool = False, enable_vertex_color: bool = False) -> None:
        # The vertex color is handled by the geometry control, as it must go through the geometry shader
        self.appearance = ModelAppearance(vertex_color=False, attribute_color=not enable_vertex_color)
        self.appearance.transparency_blend = TransparencyBlend.TB_PremultipliedAlpha
        lighting_model = WideLineLightingModel(
            self.appearance.transparency_blend,
            glow_mode=False,
            enable_fade=enable_fade,
            enable_vertex_color=enable_vertex_color,
        )
        geometry_control = WideLineGeometryControl(
            enable_fade=enable_fade, adjacency=True, enable_vertex_color=enable_vertex_color
        )
        self.shader = RenderingShader(lighting_model=lighting_model, geometry_control=geometry_control)
        self.shader.color_picking = False
        self.shader.create(None, self.appearance)

    def make_primitive(self, strips: LineStrips) -> GeomPrimitive:
        """Create the primitive drawing the given line strips with this shader."""
        return strips.make_primitive()

    def apply(self, owner, instance: NodePath, width: float) -> None:
        """Apply the shader and the render state of the lines to the instance.

        The blending is applied before any bin is set on the instance, as it can change the bin.

        Args:
            owner: The object owning the instance.
            instance: The instance to configure.
            width: Width of the lines in pixels.
        """
        self.appearance.apply(owner, instance)
        self.shader.apply(instance)
        instance.set_shader_input("wide_line_parameters", (width, 0.0, 0.0, 0.0))
        # The quads are generated facing the camera, they must not be culled if the transform is mirrored
        instance.set_two_sided(True)
        instance.set_depth_write(False)
        TransparencyBlend.apply(self.appearance.transparency_blend, instance)
