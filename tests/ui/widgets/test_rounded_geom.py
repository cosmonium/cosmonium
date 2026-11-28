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


"""Unit tests for the rounded rectangles drawn behind the skinned widgets."""

import pytest
from panda3d.core import GeomVertexReader

from cosmonium.ui.widgets.rounded_geom import rounded_geom


def vertex_xs(node):
    """The distinct horizontal positions of the vertices of a shape."""
    reader = GeomVertexReader(node.find('**/+GeomNode').node().get_geom(0).get_vertex_data(), 'vertex')
    xs = set()
    while not reader.is_at_end():
        xs.add(round(reader.get_data3()[0], 4))
    return sorted(xs)


def shape_bounds(node):
    low, high = node.get_tight_bounds()
    return (low.x, high.x, low.z, high.z)


class TestRoundedGeom:
    def test_the_shape_has_the_requested_size(self):
        node = rounded_geom((40, 10), 3, (1, 0, 0, 1))

        left, right, bottom, top = shape_bounds(node)

        assert (left, right, bottom, top) == pytest.approx((0, 40, -10, 0))

    def test_the_origin_is_the_top_left_corner_of_the_shape(self):
        node = rounded_geom((40, 10), 3, (1, 0, 0, 1), origin=(100, -20))

        left, right, bottom, top = shape_bounds(node)

        assert (left, right, bottom, top) == pytest.approx((100, 140, -30, -20))

    def test_the_returned_node_is_not_moved(self):
        """DirectGui composes the pose of a replaced geometry with the one of the new geometry."""
        node = rounded_geom((40, 10), 3, (1, 0, 0, 1), origin=(100, -20))

        assert node.get_pos() == (0, 0, 0)

    def test_the_units_of_a_scaled_widget_are_converted_to_pixels(self):
        # Widget units are 10 pixels: the corners of 3 pixels are 0.3 unit
        node = rounded_geom((4, 1), 3, (1, 0, 0, 1), scale=10)

        assert vertex_xs(node) == pytest.approx([0, 0.3, 3.7, 4])

    def test_the_radius_is_reduced_to_fit_the_shape(self):
        node = rounded_geom((40, 4), 30, (1, 0, 0, 1))

        # The corners of a 4 pixels high shape are limited to 2 pixels
        assert vertex_xs(node) == pytest.approx([0, 2, 38, 40])

    def test_the_corner_texture_is_shared_between_shapes_of_the_same_colors(self):
        first = rounded_geom((40, 10), 3, (1, 0, 0, 1))
        second = rounded_geom((80, 12), 3, (1, 0, 0, 1))

        assert first.find_all_textures()[0] == second.find_all_textures()[0]

    def test_the_corner_texture_is_not_shared_between_shapes_of_different_colors(self):
        first = rounded_geom((40, 10), 3, (1, 0, 0, 1))
        second = rounded_geom((40, 10), 3, (0, 1, 0, 1))

        assert first.find_all_textures()[0] != second.find_all_textures()[0]

    def test_a_border_makes_for_another_texture(self):
        plain = rounded_geom((40, 10), 3, (0, 0, 1, 1))
        bordered = rounded_geom((40, 10), 3, (0, 0, 1, 1), border_width=1, border_color=(1, 0, 0, 1))

        assert plain.find_all_textures()[0] != bordered.find_all_textures()[0]

    def test_the_border_color_is_ignored_without_border(self):
        plain = rounded_geom((40, 10), 3, (0, 0, 1, 1))
        no_border = rounded_geom((40, 10), 3, (0, 0, 1, 1), border_width=0, border_color=(1, 0, 0, 1))

        assert plain.find_all_textures()[0] == no_border.find_all_textures()[0]
