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
from direct.gui.DirectCheckButton import DirectCheckButton
from direct.gui.DirectEntry import DirectEntry
from direct.gui.DirectFrame import DirectFrame
from direct.gui.DirectLabel import DirectLabel
from panda3d.core import GeomVertexReader, LColor, NodePath

from cosmonium.ui.loaders.parsers import LengthParser
from cosmonium.ui.skin import Selector, UIElement, UISkin, UISkinEntry
from cosmonium.ui.widgets.decorated_frame import (
    BUTTON_STATES,
    ENTRY_STATES,
    TRANSPARENT,
    FrameDecoration,
    decorate_check_button,
    decorate_widget,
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


class TestDecorateWidget:
    def test_nothing_is_done_when_the_skin_defines_no_border_nor_padding(self, root):
        skin = make_skin(('button', None, {'background_color': BACKGROUND}))
        button = make_button(root)
        frame = frame_of(button)
        assert decorate_widget(button, UIElement('button'), skin, BUTTON_STATES) is None
        assert frame_of(button) == frame
        assert not button.hascomponent('geom0')

    def test_a_border_without_radius_keeps_the_background_of_the_frame(self, root):
        skin = make_skin(('button', None, {'background_color': BACKGROUND, 'border_color': BORDER, 'border_width': 2}))
        button = make_button(root, frameColor=BACKGROUND)
        assert decorate_widget(button, UIElement('button'), skin, BUTTON_STATES) is not None
        assert button.hascomponent('geom0')
        assert button['frameColor'] == BACKGROUND

    def test_the_frame_is_hidden_behind_rounded_corners(self, root):
        skin = make_skin(('button', None, {'background_color': BACKGROUND, 'border_radius': 6}))
        button = make_button(root, frameColor=[BACKGROUND] * 4)
        decorate_widget(button, UIElement('button'), skin, BUTTON_STATES)
        assert list(button['frameColor']) == [TRANSPARENT] * 4

    def test_every_state_of_a_button_has_its_geometry(self, root):
        skin = make_skin(
            ('button', None, {'background_color': BACKGROUND, 'border_color': BORDER, 'border_radius': 6}),
            ('button', 'hover', {'background_color': HOVER_BACKGROUND}),
        )
        button = make_button(root)
        decorate_widget(button, UIElement('button'), skin, BUTTON_STATES)
        assert all(button.hascomponent(f'geom{i}') for i in range(4))
        textures = [button.component(f'geom{i}').find_texture('*') for i in range(4)]
        # The hovered button has its own background, the others share the same texture
        assert textures[2] != textures[0]
        assert textures[1] == textures[0] == textures[3]

    def test_the_frame_grows_by_the_border_and_the_padding(self, root):
        skin = make_skin(
            ('button', None, {'border_color': BORDER, 'border_width': 2, 'padding': '1px 3px'}),
        )
        button = make_button(root)
        left, right, bottom, top = frame_of(button)
        decorate_widget(button, UIElement('button'), skin, BUTTON_STATES)
        # 1px of padding vertically, 3px horizontally, and 2px of border all around
        assert frame_of(button) == [left - 5, right + 5, bottom - 3, top + 3]

    def test_the_corner_clearance_is_reserved_around_the_content(self, root):
        skin = make_skin(
            (
                'button',
                None,
                {'background_color': BACKGROUND, 'border_color': BORDER, 'border_width': 1, 'border_radius': 6},
            )
        )
        button = make_button(root)
        left, right, bottom, top = frame_of(button)
        decorate_widget(button, UIElement('button'), skin, BUTTON_STATES)
        inset = 6 - (6 - 1) * 0.5**0.5
        assert frame_of(button) == pytest.approx([left - inset, right + inset, bottom - inset, top + inset], abs=1e-3)

    def test_the_bounds_of_the_widget_are_the_ones_of_its_decorated_frame(self, root):
        skin = make_skin(('button', None, {'border_color': BORDER, 'border_width': 2}))
        button = make_button(root)
        decorate_widget(button, UIElement('button'), skin, BUTTON_STATES)
        assert [round(value, 4) for value in button.getBounds()] == frame_of(button)

    def test_a_fixed_size_frame_does_not_grow(self, root):
        skin = make_skin(('button', None, {'border_color': BORDER, 'border_width': 2, 'padding': '4px'}))
        button = make_button(root, frameSize=(0, 16, -16, 0))
        decorate_widget(button, UIElement('button'), skin, BUTTON_STATES, grow=False)
        assert frame_of(button) == [0, 16, -16, 0]
        assert button.hascomponent('geom0')

    def test_the_decoration_follows_the_frame_when_it_is_resized(self, root):
        skin = make_skin(('button', None, {'border_color': BORDER, 'border_width': 2}))
        button = make_button(root)
        decorate_widget(button, UIElement('button'), skin, BUTTON_STATES)
        decorated = frame_of(button)
        # Resizing with no change doesn't make the frame grow again
        button.resetFrameSize()
        assert frame_of(button) == decorated
        button['text'] = 'Hello world !'
        button.resetFrameSize()
        resized = frame_of(button)
        assert resized[1] - resized[0] > decorated[1] - decorated[0]
        assert [round(value, 4) for value in button.getBounds()] == resized
        undecorated = make_button(root, 'Hello world !')
        left, right, bottom, top = frame_of(undecorated)
        assert resized == [left - 2, right + 2, bottom - 2, top + 2]

    def test_the_lengths_are_converted_to_the_units_of_a_scaled_widget(self, root):
        skin = make_skin(('button', None, {'border_color': BORDER, 'border_width': 4}))
        button = make_button(root, scale=(4, 1, 4))
        left, right, bottom, top = frame_of(button)
        decorate_widget(button, UIElement('button'), skin, BUTTON_STATES)
        assert frame_of(button) == [left - 1, right + 1, bottom - 1, top + 1]

    def test_the_unit_scale_can_be_given(self, root):
        skin = make_skin(('button', None, {'border_color': BORDER, 'border_width': 4}))
        button = make_button(root)
        left, right, bottom, top = frame_of(button)
        decorate_widget(button, UIElement('button'), skin, BUTTON_STATES, unit_scale=2)
        assert frame_of(button) == [left - 2, right + 2, bottom - 2, top + 2]

    def test_the_state_of_the_widget_can_be_changed(self, root):
        skin = make_skin(
            ('button', None, {'background_color': BACKGROUND, 'border_radius': 6}),
            ('button', 'checked', {'background_color': HOVER_BACKGROUND}),
        )
        button = make_button(root)
        decoration = decorate_widget(button, UIElement('button'), skin, BUTTON_STATES)
        unchecked = button.component('geom0').find_texture('*')
        decoration.set_state('checked')
        assert button.component('geom0').find_texture('*') != unchecked

    def test_an_entry_gets_the_bounds_of_its_decorated_frame(self, root):
        skin = make_skin(('entry', None, {'background_color': BACKGROUND, 'border_color': BORDER, 'border_width': 2}))
        entry = DirectEntry(parent=root, text_scale=16, width=10, relief=DGG.FLAT)
        left, right, bottom, top = frame_of(entry)
        decorate_widget(entry, UIElement('entry'), skin, ENTRY_STATES)
        assert frame_of(entry) == [left - 2, right + 2, bottom - 2, top + 2]
        assert [round(value, 4) for value in entry.getBounds()] == frame_of(entry)
        assert all(entry.hascomponent(f'geom{i}') for i in range(3))

    def test_a_frame_without_states_is_decorated(self, root):
        skin = make_skin(('frame', None, {'background_color': BACKGROUND, 'border_color': BORDER, 'border_width': 2}))
        frame = DirectFrame(parent=root, frameSize=(0, 100, -50, 0))
        decorate_widget(frame, UIElement('frame'), skin)
        assert frame.hascomponent('geom0')
        assert frame_of(frame) == [-2, 102, -52, 2]


class TestNonUniformScale:
    def test_the_lengths_follow_the_scale_of_each_direction(self):
        skin = make_skin(('frame', None, {'border_color': BORDER, 'border_width': 4}))
        geom = FrameDecoration(UIElement('frame'), skin).build_geom((100, 50), unit_scale=(4, 2))
        assert vertex_xs(geom) == [0, 1, 99, 100]

    def test_the_frame_of_a_widget_grows_in_the_units_of_each_direction(self, root):
        skin = make_skin(('button', None, {'border_color': BORDER, 'border_width': 4}))
        button = make_button(root, scale=(4, 1, 2))
        left, right, bottom, top = frame_of(button)
        decorate_widget(button, UIElement('button'), skin, BUTTON_STATES)
        assert frame_of(button) == [left - 1, right + 1, bottom - 2, top + 2]

    def test_the_scale_of_a_component_is_relative_to_the_given_node(self, root):
        parent = NodePath('parent')
        parent.reparent_to(root)
        parent.set_scale(2, 1, 3)
        child = NodePath('child')
        child.reparent_to(parent)
        child.set_scale(5, 1, 7)
        assert scale_in(child, root) == pytest.approx((10, 21))
        assert scale_in(child, parent) == pytest.approx((5, 7))


class TestDecorateLabels:
    def test_a_label_is_decorated(self, root):
        skin = make_skin(('label', None, {'background_color': BACKGROUND, 'border_color': BORDER, 'border_width': 2}))
        label = DirectLabel(parent=root, text='Label', text_scale=16, relief=DGG.FLAT)
        left, right, bottom, top = frame_of(label)
        decorate_widget(label, UIElement('label'), skin)
        assert label.hascomponent('geom0')
        assert frame_of(label) == [left - 2, right + 2, bottom - 2, top + 2]


class TestDecorateComposedWidgets:
    def test_the_indicator_and_the_label_of_a_check_button_are_decorated(self, root):
        skin = make_skin(
            ('button', None, {'background_color': BACKGROUND, 'border_color': BORDER, 'border_width': 1}),
            ('check-button', None, {'background_color': BACKGROUND, 'border_color': BORDER, 'border_width': 1}),
        )
        button = DirectCheckButton(parent=root, text='Check', text_scale=16, relief=DGG.FLAT, boxPlacement='left')
        left, right, bottom, top = frame_of(button.indicator)
        assert decorate_check_button(button, UIElement('check-button'), skin) is not None
        assert button.hascomponent('geom0')
        assert button.indicator.hascomponent('geom1')
        assert frame_of(button.indicator) == [left - 1, right + 1, bottom - 1, top + 1]


class TestEntryStates:
    def test_an_entry_has_the_look_of_the_skin_for_each_of_its_states(self, root):
        skin = make_skin(
            ('entry', None, {'background_color': BACKGROUND, 'border_color': BORDER, 'border_width': 1}),
            ('entry', 'focus', {'border_color': HOVER_BACKGROUND}),
        )
        entry = DirectEntry(parent=root, width=10)
        decoration = decorate_widget(entry, UIElement('entry'), skin, ENTRY_STATES)

        border_colors = [state.border_color for state in decoration.decorations]
        assert border_colors == [HOVER_BACKGROUND, BORDER, BORDER]
