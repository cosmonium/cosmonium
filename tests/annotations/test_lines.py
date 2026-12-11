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

from panda3d.core import GeomLinestripsAdjacency

from cosmonium.components.annotations.lines import FlatLinesShader, LineStrips


def primitive_strips(primitive):
    return [
        [primitive.get_vertex(i) for i in range(primitive.get_primitive_start(p), primitive.get_primitive_end(p))]
        for p in range(primitive.get_num_primitives())
    ]


class TestLineStrips:
    """Test the creation of the primitives drawing the line based annotations."""

    def test_adjacency_open_strip(self):
        """Test an open polyline duplicates its end vertices to indicate the absence of neighbour."""
        strips = LineStrips()
        strips.add_strip(3, 4)
        primitive = strips.make_primitive()
        assert isinstance(primitive, GeomLinestripsAdjacency)
        assert primitive_strips(primitive) == [[3, 3, 4, 5, 6, 6]]

    def test_adjacency_closed_strip(self):
        """Test a closed polyline links its last vertex back to the first one, with the adjacent vertices."""
        strips = LineStrips()
        strips.add_strip(0, 4, closed=True)
        primitive = strips.make_primitive()
        assert primitive_strips(primitive) == [[3, 0, 1, 2, 3, 0, 1]]

    def test_adjacency_several_strips(self):
        """Test each polyline is a separate strip."""
        strips = LineStrips()
        strips.add_strip(0, 2)
        strips.add_strip(2, 3, closed=True)
        primitive = strips.make_primitive()
        assert primitive_strips(primitive) == [[0, 0, 1, 1], [4, 2, 3, 4, 2, 3]]

    def test_degenerated_strips(self):
        """Test the polylines with less than 2 vertices are ignored and a 2 vertices polyline is never closed."""
        strips = LineStrips()
        strips.add_strip(0, 1)
        strips.add_strip(1, 2, closed=True)
        assert strips.strips == [(1, 2, False)]


class TestWideLinesVertexColor:
    """Test the optional per-vertex color of the wide lines."""

    def test_flat_lines_shader_vertex_color(self):
        shader = FlatLinesShader(enable_fade=True, enable_vertex_color=True)
        assert shader.shader.geometry_control.enable_vertex_color
        assert shader.shader.lighting_model.enable_vertex_color
        assert not shader.appearance.has_attribute_color
