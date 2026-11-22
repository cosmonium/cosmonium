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


"""Unit tests for the border, rounded corners and padding of the DirectGUI widgets."""

import pytest
from direct.gui import DirectGuiGlobals as DGG
from direct.gui.DirectButton import DirectButton
from panda3d.core import GeomVertexReader, LColor, NodePath

from cosmonium.ui.loaders.parsers import LengthParser
from cosmonium.ui.skin import Selector, UIElement, UISkin, UISkinEntry
from cosmonium.ui.widgets.decorated_frame import (
    TRANSPARENT,
    FrameDecoration,
    scale_in,
)

BACKGROUND = LColor(0.2, 0.2, 0.2, 1)
HOVER_BACKGROUND = LColor(0.4, 0.4, 0.4, 1)
BORDER = LColor(1, 1, 1, 1)


def make_skin(*entries):
    """Build a skin from (element, state, properties) tuples, whose properties are given as raw configuration values."""
    skin = UISkin()
    for element, state, properties in entries:
        config = {}
        for name, value in properties.items():
            if name.endswith('_color'):
                config[name] = value
            elif name == 'padding':
                config[name] = LengthParser.parse_edge_lengths(value)
            else:
                config[name] = LengthParser.parse(value)
        skin.add_entry(UISkinEntry(Selector(element, state, None, None), config))
    return skin


def frame_of(widget):
    return [round(value, 4) for value in widget.guiItem.getFrame()]


def vertex_xs(geom):
    """The distinct horizontal positions of the vertices of a geometry."""
    reader = GeomVertexReader(geom.find('**/+GeomNode').node().get_geom(0).get_vertex_data(), 'vertex')
    xs = set()
    while not reader.is_at_end():
        xs.add(round(reader.get_data3()[0], 4))
    return sorted(xs)


@pytest.fixture
def root():
    return NodePath('root')


def make_button(root, text='Hello', **kwargs):
    return DirectButton(parent=root, text=text, text_scale=16, relief=DGG.FLAT, **kwargs)


class TestFrameDecoration:
    def test_a_frame_without_border_or_radius_has_nothing_to_draw(self):
        skin = make_skin(('frame', None, {'background_color': BACKGROUND}))
        decoration = FrameDecoration(UIElement('frame'), skin)
        assert not decoration.has_geom
        assert decoration.build_geom((100, 50)) is None
        assert decoration.frame_color() == BACKGROUND

    def test_a_rounded_frame_is_drawn_by_its_geometry(self):
        skin = make_skin(('frame', None, {'background_color': BACKGROUND, 'border_radius': 6}))
        decoration = FrameDecoration(UIElement('frame'), skin)
        assert decoration.has_geom
        assert decoration.frame_color() == TRANSPARENT
        assert decoration.build_geom((100, 50)) is not None

    def test_the_geometry_is_placed_at_the_origin(self):
        skin = make_skin(('frame', None, {'border_color': BORDER, 'border_width': 1}))
        geom = FrameDecoration(UIElement('frame'), skin).build_geom((100, 50), origin=(-10, 20))
        # The geometry itself is not moved, see `frame_geom`
        assert tuple(geom.get_pos()) == (0, 0, 0)
        low, high = geom.get_tight_bounds()
        assert (low.x, high.x, low.z, high.z) == pytest.approx((-10, 90, -30, 20))

    def test_the_corners_are_never_larger_than_half_of_the_frame(self):
        skin = make_skin(('frame', None, {'background_color': BACKGROUND, 'border_radius': 20}))
        geom = FrameDecoration(UIElement('frame'), skin).build_geom((100, 10))
        # The corners of a 10 px high frame are limited to 5 px
        assert vertex_xs(geom) == [0, 5, 95, 100]

    def test_the_lengths_are_converted_to_the_units_of_the_frame(self):
        skin = make_skin(('frame', None, {'border_color': BORDER, 'border_width': 4}))
        geom = FrameDecoration(UIElement('frame'), skin).build_geom((100, 50), unit_scale=2.0)
        # The border is 4 px wide, or 2 units of 2 px
        assert vertex_xs(geom) == [0, 2, 98, 100]


class TestNonUniformScale:
    def test_the_lengths_follow_the_scale_of_each_direction(self):
        skin = make_skin(('frame', None, {'border_color': BORDER, 'border_width': 4}))
        geom = FrameDecoration(UIElement('frame'), skin).build_geom((100, 50), unit_scale=(4, 2))
        assert vertex_xs(geom) == [0, 1, 99, 100]

    def test_the_scale_of_a_component_is_relative_to_the_given_node(self, root):
        parent = NodePath('parent')
        parent.reparent_to(root)
        parent.set_scale(2, 1, 3)
        child = NodePath('child')
        child.reparent_to(parent)
        child.set_scale(5, 1, 7)
        assert scale_in(child, root) == pytest.approx((10, 21))
        assert scale_in(child, parent) == pytest.approx((5, 7))
