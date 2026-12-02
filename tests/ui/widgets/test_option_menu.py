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

"""Unit tests for the skinned option menu."""

import pytest
from direct.gui import DirectGuiGlobals as DGG
from direct.gui.DirectEntry import DirectEntry
from direct.gui.DirectOptionMenu import DirectOptionMenu
from direct.showbase import ShowBaseGlobal
from panda3d.core import NodePath

from cosmonium.ui.widgets.option_menu import SkinnedOptionMenu
from cosmonium.ui.widgets.rounded_geom import content_inset

# One unit of the widget is 10 pixels
UNIT = 10
ITEMS = ['Linear', 'Logarithmic', 'Exponential']
# The list keeps its items clear of its 1 pixel border and of its corners of 6 pixels, besides the padding of the skin
POPUP_INSET = content_inset(6, 1)
POPUP_PADDING_X = (5 + POPUP_INSET) / UNIT
POPUP_PADDING_Z = (10 + POPUP_INSET) / UNIT


@pytest.fixture
def render2d(monkeypatch):
    """The root of the screen, which the list of a menu positions itself against."""
    root = NodePath('render2d')
    monkeypatch.setattr(ShowBaseGlobal, 'render2d', root, raising=False)
    return root


def text_color(item):
    """The color of the text of an item in its ready state."""
    return tuple(item.component('text0').textNode.get_text_color())


def plain_menu_frame_size():
    """The frame of the menu of the tests as drawn by a plain DirectOptionMenu."""
    return DirectOptionMenu(
        parent=NodePath('root'), items=ITEMS, initialitem=0, scale=(UNIT, 1, UNIT), frameColor=(1, 0, 0, 1)
    )['frameSize']


def make_menu(parent=None, **kw):
    options = dict(
        parent=parent if parent is not None else NodePath('root'),
        items=ITEMS,
        initialitem=0,
        scale=(UNIT, 1, UNIT),
        frameColor=[(1, 0, 0, 1), (0, 1, 0, 1), (0, 0, 1, 1), (1, 1, 0, 1)],
        buttonRadius=4,
        item_frameColor=(0, 0, 0, 0),
        item_text_fg=(0.5, 0.5, 0.5, 1),
        highlightColor=(0, 0.5, 1, 1),
        highlightTextColor=(1, 1, 1, 1),
        popupMenu_frameColor=(0.1, 0.1, 0.1, 1),
        popupDropdown=True,
        popupRadius=6,
        popupBorderWidth=1,
        popupBorderColor=(0.3, 0.3, 0.3, 1),
        popupPadding=(5, 10),
        popupGap=20,
    )
    options.update(kw)
    return SkinnedOptionMenu(**options)


class TestButton:
    def test_a_rounded_button_has_a_geometry_for_each_state(self):
        menu = make_menu()

        assert [menu.hascomponent(f'geom{state}') for state in range(4)] == [True] * 4

    def test_the_frame_of_a_rounded_button_is_transparent(self):
        menu = make_menu()

        assert menu['frameColor'] == (0, 0, 0, 0)

    def test_a_square_button_is_painted_by_its_frame(self):
        menu = make_menu(buttonRadius=0)

        assert not menu.hascomponent('geom0')
        assert menu['frameColor'] == [(1, 0, 0, 1), (0, 1, 0, 1), (0, 0, 1, 1), (1, 1, 0, 1)]

    def test_a_single_color_is_used_for_every_state(self):
        menu = make_menu(frameColor=(1, 0, 0, 1))

        assert [menu.hascomponent(f'geom{state}') for state in range(4)] == [True] * 4

    def test_the_selected_item_is_shown(self):
        menu = make_menu(initialitem='Logarithmic')

        assert menu.get() == 'Logarithmic'
        assert menu['text'] == 'Logarithmic'

    def test_the_geometry_follows_the_items_when_they_change(self):
        menu = make_menu()
        before = menu['frameSize'][1]

        menu['items'] = ['A much longer item than all the others']

        assert menu['frameSize'][1] > before
        assert menu.hascomponent('geom0')


class TestButtonDecoration:
    def frame(self, **kw):
        return make_menu(**kw)['frameSize']

    def content_box(self, **kw):
        """The frame of the button before it grows: the widest label and the marker, as high as a line of text."""
        menu = make_menu(**kw)
        bounds = [menu.component(f'item{i}').component('text0').get_tight_bounds() for i in range(len(ITEMS))]
        marker = menu.popupMarker
        # The margin of the marker is only between the labels and the marker, and only the bounds of its glyph counts
        marker_width = marker.getWidth() * marker.getScale()[0]
        obunds = marker.component('text0').get_tight_bounds() if marker.hascomponent('text0') else None
        if obunds is not None:
            marker_width = min(marker_width, (obunds[1].x - obunds[0].x) * marker.getScale()[0])
        marker_width += menu['popupMarkerBorder'][0]
        text = menu.component('text0')
        line_height = text.textNode.get_line_height() * text.get_sz()
        left = min(low.x for low, _ in bounds)
        right = max(high.x for _, high in bounds) + marker_width
        return (left, right, -0.3 * line_height, line_height)

    def test_the_frame_grows_by_the_padding_in_units_of_the_widget(self):
        left, right, bottom, top = self.content_box()
        padded = self.frame(
            buttonRadius=0, frameColor=(1, 0, 0, 1), buttonBorderWidth=0, buttonPadding=(10, 20, 30, 40)
        )

        # 1 unit is 10 pixels
        assert padded == pytest.approx((left - 1, right + 2, bottom - 3, top + 4))

    def test_the_frame_grows_by_the_border_and_the_corners(self):
        left, right, bottom, top = self.content_box()
        bordered = self.frame(buttonRadius=4, buttonBorderWidth=2, buttonBorderColor=(1, 1, 1, 1))

        inset = content_inset(4, 2) / UNIT
        assert bordered == pytest.approx((left - inset, right + inset, bottom - inset, top + inset))

    def test_the_content_of_the_button_is_as_high_as_the_one_of_an_entry(self):
        menu = make_menu(buttonRadius=0, buttonBorderWidth=0, buttonPadding=(10, 10, 10, 10))
        entry = DirectEntry(
            parent=NodePath('root'), width=10, scale=(UNIT, 1, UNIT), relief=DGG.FLAT, borderWidth=(0, 0)
        )

        _, _, entry_bottom, entry_top = entry.guiItem.getFrame()
        _, _, bottom, top = menu['frameSize']
        # The padding of 10 pixels is 1 unit
        assert (bottom + 1, top - 1) == pytest.approx((entry_bottom, entry_top), abs=1e-4)

    def test_the_padding_of_the_items_does_not_change_the_size_of_the_button(self):
        plain = self.frame()
        padded_items = self.frame(item_pad=(0.5, 0.6))

        assert padded_items == pytest.approx(plain)

    def test_the_marker_follows_the_widest_label(self):
        menu = make_menu(buttonRadius=0, buttonBorderWidth=0, buttonPadding=(10, 10, 10, 10))
        _, right, bottom, top = self.content_box()
        marker = menu.popupMarker
        marker_width = marker.getWidth() * marker.getScale()[0]
        obunds = marker.component('text0').get_tight_bounds() if marker.hascomponent('text0') else None
        if obunds is not None:
            marker_width = min(marker_width, (obunds[1].x - obunds[0].x) * marker.getScale()[0])

        assert marker.get_x() == pytest.approx(right - marker_width / 2)
        assert marker.get_z() == pytest.approx((bottom + top) / 2)

    def test_the_list_is_still_as_wide_as_its_items(self):
        plain = make_menu(buttonRadius=0, frameColor=(1, 0, 0, 1), buttonBorderWidth=0)
        menu = make_menu(item_pad=(0.5, 0.6))

        assert menu.maxWidth >= plain.maxWidth

    def test_a_menu_with_only_a_border_is_drawn_by_its_geometry(self):
        menu = make_menu(buttonRadius=0, buttonBorderWidth=1, buttonBorderColor=(1, 1, 1, 1))

        assert menu.hascomponent('geom0')
        assert menu['frameColor'] == (0, 0, 0, 0)

    def test_a_menu_with_only_padding_keeps_its_frame_color(self):
        menu = make_menu(buttonRadius=0, buttonPadding=(5, 5, 5, 5), frameColor=(1, 0, 0, 1))

        assert not menu.hascomponent('geom0')
        assert menu['frameColor'] == (1, 0, 0, 1)

    def test_nothing_changes_without_radius_border_nor_padding(self):
        plain = make_menu(buttonRadius=0, frameColor=(1, 0, 0, 1))

        assert not plain.hascomponent('geom0')
        assert plain['frameSize'] == pytest.approx(plain_menu_frame_size())


class TestPopup:
    def test_the_list_is_at_least_as_wide_as_the_button(self):
        menu = make_menu()

        button_width = menu['frameSize'][1] - menu['frameSize'][0]
        left, right, _, _ = menu.popupMenu['frameSize']
        assert right - left >= button_width - 1e-6

    def test_the_list_is_stretched_to_the_width_of_the_button(self):
        # The room around the marker makes the button much wider than its items
        menu = make_menu(popupMarkerBorder=(3, 0.1))

        button_width = menu['frameSize'][1] - menu['frameSize'][0]
        left, right, _, _ = menu.popupMenu['frameSize']
        assert right - left == pytest.approx(button_width)

    def test_the_items_fill_the_list_so_they_highlight_as_a_whole(self):
        menu = make_menu(popupMarkerBorder=(3, 0.1))

        inner = menu.popupMenu['frameSize'][1] - menu.popupMenu['frameSize'][0] - 2 * POPUP_PADDING_X
        for index in range(len(ITEMS)):
            left, right, _, _ = menu.component(f'item{index}')['frameSize']
            assert right - left == pytest.approx(inner)

    def test_the_padding_of_the_list_is_converted_to_units_of_the_widget(self):
        menu = make_menu(popupPadding=(5, 10))

        left, right, bottom, top = menu.popupMenu['frameSize']
        assert left == pytest.approx(-POPUP_PADDING_X)
        assert top == pytest.approx(POPUP_PADDING_Z)
        assert bottom == pytest.approx(-menu.maxHeight * len(ITEMS) - POPUP_PADDING_Z)

    def test_the_list_without_corners_keeps_the_classic_look(self):
        menu = make_menu(popupRadius=0)

        left, _, _, top = menu.popupMenu['frameSize']
        assert (left, top) == (0, 0)
        assert menu.popupMenu['relief'] == 'raised'

    def test_the_list_opens_under_the_button_aligned_on_its_left(self, render2d):
        root = render2d.attach_new_node('root')
        root.set_scale(0.0001)
        menu = make_menu(parent=root)

        menu.showPopupMenu()

        button_left, _, button_bottom, _ = menu['frameSize']
        popup_left, _, _, popup_top = menu.popupMenu['frameSize']
        pos = menu.popupMenu.get_pos(menu)
        assert pos.x + popup_left == pytest.approx(button_left)
        # 20px, or 2 units, between the button and the list
        assert pos.z + popup_top == pytest.approx(button_bottom - 2)

    def test_the_list_opens_above_the_button_when_the_screen_has_no_room_under_it(self, render2d):
        root = render2d.attach_new_node('root')
        root.set_scale(0.0001)
        # At the bottom of the screen
        root.set_z(-0.99999)
        menu = make_menu(parent=root)

        menu.showPopupMenu()

        _, _, _, button_top = menu['frameSize']
        _, _, popup_bottom, _ = menu.popupMenu['frameSize']
        pos = menu.popupMenu.get_pos(menu)
        assert pos.z + popup_bottom == pytest.approx(button_top + 2)


def screen_bounds(popup, render2d):
    # getBounds() is empty for a frame without geometry
    left, right, bottom, top = popup['frameSize']
    pos, scale = popup.get_pos(render2d), popup.get_scale(render2d)
    return (pos.x + left * scale.x, pos.x + right * scale.x, pos.z + bottom * scale.z, pos.z + top * scale.z)


class TestScreenEdges:
    """Wherever the menu is, its list is kept inside the screen."""

    def make_at(self, render2d, x=0.0, z=0.0, **kw):
        root = render2d.attach_new_node('root')
        root.set_scale(0.0001)
        root.set_pos(x, 0, z)
        menu = make_menu(parent=root, **kw)
        menu.showPopupMenu()
        return menu

    @pytest.mark.parametrize('radius', [6, 0])
    def test_the_list_does_not_go_past_the_right_edge(self, render2d, radius):
        menu = self.make_at(render2d, x=0.99999, popupRadius=radius)

        assert screen_bounds(menu.popupMenu, render2d)[1] == pytest.approx(1.0)

    @pytest.mark.parametrize('radius', [6, 0])
    def test_the_list_does_not_go_past_the_left_edge(self, render2d, radius):
        # The button itself is partly out of the screen
        menu = self.make_at(render2d, x=-1.002, popupRadius=radius)

        assert screen_bounds(menu.popupMenu, render2d)[0] >= -1.0 - 1e-6

    @pytest.mark.parametrize('radius', [6, 0])
    def test_the_list_does_not_go_past_the_bottom_edge(self, render2d, radius):
        menu = self.make_at(render2d, z=-0.99999, popupRadius=radius)

        assert screen_bounds(menu.popupMenu, render2d)[2] >= -1.0 - 1e-6

    @pytest.mark.parametrize('radius', [6, 0])
    def test_the_list_does_not_go_past_the_top_edge(self, render2d, radius):
        menu = self.make_at(render2d, z=1.002, popupRadius=radius)

        assert screen_bounds(menu.popupMenu, render2d)[3] <= 1.0 + 1e-6

    def test_a_list_too_tall_for_the_screen_shows_its_first_items(self, render2d):
        root = render2d.attach_new_node('root')
        # The list is several times as tall as the screen
        root.set_scale(0.05)
        menu = make_menu(parent=root)
        menu.showPopupMenu()

        assert screen_bounds(menu.popupMenu, render2d)[3] == pytest.approx(1.0)


class TestHighlight:
    def test_the_highlighted_item_has_its_own_colors(self):
        menu = make_menu()
        item = menu.component('item1')

        menu._highlightItem(item, 1)

        assert item['frameColor'] == (0, 0.5, 1, 1)
        assert text_color(item) == (1, 1, 1, 1)
        assert menu.highlightedIndex == 1

    def test_the_item_gets_its_colors_back_when_it_is_not_highlighted_anymore(self):
        menu = make_menu()
        item = menu.component('item1')
        frame_color = item['frameColor']

        menu._highlightItem(item, 1)
        menu._unhighlightItem(item, frame_color)

        assert item['frameColor'] == frame_color
        assert text_color(item) == (0.5, 0.5, 0.5, 1)
        assert menu.highlightedIndex is None

    def test_the_text_keeps_its_color_when_the_skin_has_none_for_the_highlight(self):
        menu = make_menu(highlightTextColor=None)
        item = menu.component('item1')

        menu._highlightItem(item, 1)

        assert text_color(item) == (0.5, 0.5, 0.5, 1)


class TestMarker:
    def test_the_glyph_of_the_marker_is_centered_in_its_box(self):
        menu = make_menu(
            popupMarker_text='O',
            popupMarker_scale=1,
            popupMarker_frameSize=(-1, 1, -1, 1),
            popupMarker_text_scale=1.5,
            popupMarker_relief=None,
        )

        low, high = menu.popupMarker.component('text0').get_tight_bounds()

        assert (low.x + high.x) / 2 == pytest.approx(0, abs=1e-3)
        assert (low.z + high.z) / 2 == pytest.approx(0, abs=1e-3)

    def test_the_marker_is_left_alone_without_glyph(self):
        menu = make_menu()

        assert not menu.popupMarker.hascomponent('text0')
