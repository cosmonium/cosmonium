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

"""Unit tests for the tabbed frame whose tabs, tab bar and body are drawn by the skin."""

import pytest
from direct.gui.DirectFrame import DirectFrame
from panda3d.core import LColor, NodePath, TextNode

from cosmonium.ui.loaders.parsers import LengthParser
from cosmonium.ui.skin import Selector, UIElement, UISkin, UISkinEntry
from cosmonium.ui.widgets.button import SkinnedButton
from cosmonium.ui.widgets.decorated_frame import TRANSPARENT
from cosmonium.ui.widgets.scrolled_frame import SkinnedScrolledFrame
from cosmonium.ui.widgets.tabbed_frame import SkinnedTabbedFrame, TabbedFrameContainer

BACKGROUND = LColor(0.2, 0.2, 0.2, 1)
TEXT = LColor(1, 1, 1, 1)
TAB = LColor(0.1, 0.1, 0.1, 1)
HOVER = LColor(0.4, 0.4, 0.4, 1)
SELECTED = LColor(0, 0, 1, 1)
SELECTED_TEXT = LColor(1, 1, 0, 1)
BAR = LColor(0.3, 0.3, 0.3, 1)

FRAME_SIZE = (0, 400, -300, 0)


def parse(name, value):
    if name.endswith('_color'):
        return value
    if name in ('padding', 'margin'):
        return LengthParser.parse_edge_lengths(value)
    if name == 'gap':
        return LengthParser.parse_gap(value)
    return LengthParser.parse(value)


def make_skin(*entries):
    """Build a skin from (element type, class, state, properties) tuples."""
    skin = UISkin()
    base = UISkinEntry(Selector(None, None, None, None), {})
    base.font_size = lambda element, skin: 16
    base.background_color = BACKGROUND
    base.text_color = TEXT
    skin.add_entry(base)
    skin.add_entry(UISkinEntry(Selector('button', None, 'tab', None), {'background_color': TAB}))
    skin.add_entry(UISkinEntry(Selector('button', 'hover', 'tab', None), {'background_color': HOVER}))
    skin.add_entry(
        UISkinEntry(
            Selector('button', 'selected', 'tab', None), {'background_color': SELECTED, 'text_color': SELECTED_TEXT}
        )
    )
    for type_, class_, state, properties in entries:
        config = {name: parse(name, value) for name, value in properties.items()}
        skin.add_entry(UISkinEntry(Selector(type_, state, class_, None), config))
    return skin


def make_frame(skin=None, pages=('Surface', 'Rings', 'Atmosphere'), **kw):
    frame = SkinnedTabbedFrame(
        NodePath('root'),
        element=UIElement('tabbed-frame'),
        skin=skin if skin is not None else make_skin(),
        frameSize=FRAME_SIZE,
        **kw,
    )
    for name in pages:
        frame.addPage(DirectFrame(frameSize=(0, 100, -100, 0)), name)
    return frame


def tab_frame(tab, relative_to):
    """The frame of a tab, in the coordinates of the tabbed frame."""
    left, right, bottom, top = tab.guiItem.getFrame()
    pos = tab.get_pos(relative_to)
    return (pos.x + left, pos.x + right, pos.z + bottom, pos.z + top)


class TestTabs:
    def test_the_tabs_are_skinned_buttons_of_the_tab_element(self):
        frame = make_frame()

        tab = frame.pageButtons[1]
        assert isinstance(tab, SkinnedButton)
        assert tab.element.type_ == 'button'
        assert tab.element.class_ == frozenset({'tab'})
        assert tab.element.parent is frame.element

    def test_the_colors_of_the_tabs_come_from_the_skin(self):
        frame = make_frame()

        tab = frame.pageButtons[1]
        assert list(tab['frameColor']) == [TAB, TAB, HOVER, TAB]

    def test_the_tab_of_the_page_shown_is_selected(self):
        frame = make_frame()

        assert [tab.skin_state for tab in frame.pageButtons] == ['selected', None, None]
        assert list(frame.pageButtons[0]['frameColor'])[0] == SELECTED
        assert frame.pageButtons[0].component('text0').textNode.get_text_color() == SELECTED_TEXT

    def test_clicking_a_tab_shows_its_page(self):
        frame = make_frame()

        frame.pageButtons[2].commandFunc(None)

        assert frame.currentPageIndex == 2
        assert [tab.skin_state for tab in frame.pageButtons] == [None, None, 'selected']
        assert list(frame.pageButtons[0]['frameColor'])[0] == TAB

    def test_the_tabs_have_the_same_height_whatever_their_label(self):
        """'Rings' has a descender, 'Surface' has not."""
        frame = make_frame()

        heights = {round(tab_frame(tab, frame)[3] - tab_frame(tab, frame)[2], 3) for tab in frame.pageButtons}
        assert len(heights) == 1

    def test_the_tabs_are_as_wide_as_their_label(self):
        frame = make_frame()

        surface, rings, atmosphere = (tab_frame(tab, frame) for tab in frame.pageButtons)
        assert rings[1] - rings[0] < surface[1] - surface[0] < atmosphere[1] - atmosphere[0]

    def test_the_padding_of_the_tabs_is_around_their_label(self):
        plain = make_frame()
        padded = make_frame(make_skin(('button', 'tab', None, {'padding': '4px 10px'})))

        plain_left, plain_right, plain_bottom, plain_top = tab_frame(plain.pageButtons[0], plain)
        left, right, bottom, top = tab_frame(padded.pageButtons[0], padded)
        assert right - left == pytest.approx(plain_right - plain_left + 20)
        assert top - bottom == pytest.approx(plain_top - plain_bottom + 8)

    def test_the_tabs_are_rounded_by_the_skin(self):
        frame = make_frame(make_skin(('button', 'tab', None, {'border_radius': '4px'})))

        tab = frame.pageButtons[0]
        assert tab.decoration is not None
        assert tab.hascomponent('geom0')

    def test_the_tab_options_override_the_skin(self):
        frame = make_frame(tab_text_align=TextNode.A_left)

        assert frame.pageButtons[1].component('text0').textNode.get_align() == TextNode.A_left

    def test_a_tab_added_later_is_unselected(self):
        frame = make_frame()

        frame.addPage(DirectFrame(), 'Clouds')

        assert frame.pageButtons[3].skin_state is None
        assert frame.currentPageIndex == 0


class TestTabBar:
    def test_the_tabs_are_laid_out_from_left_to_right_with_the_gap_of_the_bar(self):
        frame = make_frame(make_skin(('frame', 'tab-bar', None, {'gap': '5px', 'padding': '3px'})))

        frames = [tab_frame(tab, frame) for tab in frame.pageButtons]
        assert frames[0][0] == pytest.approx(FRAME_SIZE[0] + 3)
        for previous, following in zip(frames, frames[1:]):
            assert following[0] - previous[1] == pytest.approx(5)

    def test_the_bar_is_above_the_body_as_wide_as_the_frame(self):
        frame = make_frame(make_skin(('frame', 'tab-bar', None, {'padding': '3px', 'background_color': BAR})))

        bar = frame.tab_bar
        left, right, bottom, top = bar['frameSize']
        pos = bar.get_pos(frame)
        tab_left, tab_right, tab_bottom, tab_top = tab_frame(frame.pageButtons[0], frame)
        assert (pos.x + left, pos.x + right) == pytest.approx((FRAME_SIZE[0], FRAME_SIZE[1]))
        assert pos.z + bottom == pytest.approx(FRAME_SIZE[3], abs=1e-4)
        assert (tab_bottom, tab_top) == pytest.approx((FRAME_SIZE[3] + 3, pos.z + top - 3))
        assert bar['frameColor'] == BAR

    def test_the_bar_is_drawn_behind_the_tabs(self):
        frame = make_frame()

        assert frame.tab_bar['sortOrder'] < frame.pageButtons[0]['sortOrder']

    def test_the_bar_is_rounded_by_the_skin(self):
        frame = make_frame(make_skin(('frame', 'tab-bar', None, {'border_radius': '6px', 'background_color': BAR})))

        assert frame.tab_bar['frameColor'] == TRANSPARENT
        assert frame.tab_bar.hascomponent('geom0')

    def test_the_margin_of_the_bar_separates_it_from_the_body(self):
        frame = make_frame(make_skin(('frame', 'tab-bar', None, {'margin': '2px 0px 6px 0px'})))

        _, _, bottom, top = frame.tab_bar['frameSize']
        assert frame.tab_bar.get_z(frame) + bottom == pytest.approx(FRAME_SIZE[3] + 6)
        assert frame.tab_bar_height == pytest.approx(top - bottom + 8)

    def test_the_height_of_the_bar_is_the_height_of_the_tabs_and_their_padding(self):
        frame = make_frame(make_skin(('frame', 'tab-bar', None, {'padding': '3px 0px'})))

        _, _, tab_bottom, tab_top = tab_frame(frame.pageButtons[0], frame)
        assert frame.tab_bar_height == pytest.approx(tab_top - tab_bottom + 6)

    def test_the_container_reserves_the_room_of_the_bar(self):
        frame = make_frame(make_skin(('frame', 'tab-bar', None, {'padding': '3px'})))

        container = TabbedFrameContainer(frame)

        assert container.frame_size() == pytest.approx(
            (FRAME_SIZE[0], FRAME_SIZE[1], FRAME_SIZE[2] - frame.tab_bar_height, FRAME_SIZE[3])
        )
        assert frame.get_z() == pytest.approx(-frame.tab_bar_height)


class TestBody:
    def test_the_page_is_shown_in_a_skinned_scrolled_frame(self):
        frame = make_frame()

        assert isinstance(frame.viewingArea, SkinnedScrolledFrame)

    def test_the_background_comes_from_the_skin(self):
        frame = make_frame()

        assert frame['frameColor'] == BACKGROUND
        assert not frame.hascomponent('geom0')

    def test_a_rounded_body_is_drawn_by_its_geometry(self):
        frame = make_frame(make_skin(('tabbed-frame', None, None, {'border_radius': '6px'})))

        assert frame['frameColor'] == TRANSPARENT
        assert frame.hascomponent('geom0')

    def test_the_page_is_inside_the_border_and_the_padding_of_the_body(self):
        frame = make_frame(
            make_skin(
                (
                    'tabbed-frame',
                    None,
                    None,
                    {'border_width': '2px', 'border_color': LColor(1, 0, 0, 1), 'padding': '1px 3px'},
                )
            )
        )

        left, right, bottom, top = FRAME_SIZE
        assert frame.viewingArea['frameSize'] == pytest.approx((left + 5, right - 5, bottom + 3, top - 3))

    def test_the_page_follows_the_frame_when_it_is_resized(self):
        frame = make_frame(make_skin(('tabbed-frame', None, None, {'padding': '4px'})))

        frame['frameSize'] = (0, 200, -100, 0)

        assert frame.viewingArea['frameSize'] == pytest.approx((4, 196, -96, -4))
        assert frame.tab_bar['frameSize'][1] == pytest.approx(200)

    def test_the_skin_options_can_be_overridden(self):
        frame = make_frame(frameColor=SELECTED, scroll_scrollBarWidth=20)

        assert frame['frameColor'] == SELECTED
        assert frame.viewingArea['scrollBarWidth'] == 20
