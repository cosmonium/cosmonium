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

"""Unit tests for the button styled and decorated by its skin."""

import pytest
from direct.gui import DirectGuiGlobals as DGG
from direct.showbase.MessengerGlobal import messenger
from panda3d.core import LColor, NodePath

from cosmonium.ui.loaders.parsers import LengthParser
from cosmonium.ui.skin import Selector, UIElement, UISkin, UISkinEntry
from cosmonium.ui.widgets.button import SkinnedButton

BACKGROUND = LColor(0.2, 0.2, 0.2, 1)
HOVER = LColor(0.4, 0.4, 0.4, 1)
CHECKED = LColor(0, 0, 1, 1)
TEXT = LColor(1, 1, 1, 1)
BORDER = LColor(1, 0, 0, 1)


def make_skin(*entries):
    """Build a skin from (state, properties) tuples of the `button` element."""
    skin = UISkin()
    base = UISkinEntry(Selector(None, None, None, None), {})
    base.font_size = lambda element, skin: 16
    base.background_color = BACKGROUND
    base.text_color = TEXT
    skin.add_entry(base)
    for state, properties in entries:
        config = {}
        for name, value in properties.items():
            if name.endswith('_color'):
                config[name] = value
            elif name == 'padding':
                config[name] = LengthParser.parse_edge_lengths(value)
            else:
                config[name] = LengthParser.parse(value)
        skin.add_entry(UISkinEntry(Selector('button', state, None, None), config))
    return skin


def make_button(skin, **kw):
    return SkinnedButton(NodePath('root'), element=UIElement('button'), skin=skin, **kw)


def bounds(button, component='text0'):
    low, high = button.component(component).get_tight_bounds()
    return (low.x, high.x, low.z, high.z)


class TestStyle:
    def test_the_colors_of_every_state_come_from_the_skin(self):
        skin = make_skin(('hover', {'background_color': HOVER}))

        button = make_button(skin, text='OK')

        assert list(button['frameColor']) == [BACKGROUND, BACKGROUND, HOVER, BACKGROUND]
        assert button.component('text0').textNode.get_text_color() == TEXT

    def test_the_button_is_flat(self):
        button = make_button(make_skin(), text='OK')

        assert button['relief'] == DGG.FLAT

    def test_the_options_override_the_skin(self):
        skin = make_skin((None, {'background_color': BACKGROUND}))

        button = make_button(skin, text='OK', frameColor=HOVER, relief=DGG.RAISED)

        assert button['frameColor'] == HOVER
        assert button['relief'] == DGG.RAISED

    def test_the_content_of_the_skin_is_the_default_label(self):
        skin = make_skin((None, {}))
        skin.entries[-1].content = 'Skin'

        assert make_button(skin).component('text0').textNode.get_text() == 'Skin'
        assert make_button(skin, text='Mine').component('text0').textNode.get_text() == 'Mine'


class TestDecoration:
    def test_the_button_is_decorated_by_the_skin(self):
        skin = make_skin((None, {'background_color': BACKGROUND, 'border_radius': 4}))

        button = make_button(skin, text='OK')

        assert button.decoration is not None
        assert button.hascomponent('geom0')

    def test_a_button_without_border_nor_padding_is_not_decorated(self):
        button = make_button(make_skin(), text='OK')

        assert button.decoration is None

    def test_a_text_button_grows_by_its_padding(self):
        plain = make_button(make_skin(), text='OK')
        padded = make_button(make_skin((None, {'padding': '2px 5px'})), text='OK')

        left, right, bottom, top = plain.getBounds()
        assert padded.getBounds() == pytest.approx([left - 5, right + 5, bottom - 2, top + 2])

    def test_the_frame_follows_the_label(self):
        button = make_button(make_skin((None, {'padding': '2px'})), text='OK')
        width = button.getBounds()[1] - button.getBounds()[0]

        button.set_text('A much longer label')

        assert button.getBounds()[1] - button.getBounds()[0] > width


class TestIcon:
    def make_icon(self, **kw):
        skin = make_skin((None, {'width': '30px', 'height': '20px', 'border_width': 2, 'border_color': BORDER}))
        return make_button(skin, text='O', icon=True, **kw)

    def test_the_box_of_an_icon_is_the_size_of_the_skin(self):
        button = self.make_icon()

        assert button['frameSize'] == (-15, 15, -10, 10)

    def test_an_icon_does_not_grow_by_its_border(self):
        button = self.make_icon()

        assert button.getBounds() == pytest.approx([-15, 15, -10, 10])

    def test_the_glyph_is_centered_in_the_box(self):
        left, right, bottom, top = bounds(self.make_icon())

        assert ((left + right) / 2, (bottom + top) / 2) == pytest.approx((0, 0), abs=1e-3)

    def test_the_glyph_is_centered_again_when_it_changes(self):
        button = self.make_icon()

        button.set_text('j')

        left, right, bottom, top = bounds(button)
        assert ((left + right) / 2, (bottom + top) / 2) == pytest.approx((0, 0), abs=1e-3)

    def test_a_fitted_glyph_fills_its_box(self):
        left, right, bottom, top = bounds(self.make_icon(fit_glyph=True))

        # The glyph keeps its proportions, its largest dimension relative to the box fills it
        assert right - left == pytest.approx(30, abs=1e-3) or top - bottom == pytest.approx(20, abs=1e-3)
        assert right - left <= 30 + 1e-3 and top - bottom <= 20 + 1e-3


class TestSkinState:
    def make_toggle(self, **kw):
        skin = make_skin(
            (None, {'background_color': BACKGROUND, 'border_radius': 4}),
            ('checked', {'background_color': CHECKED}),
        )
        return make_button(skin, text='OK', **kw)

    def test_the_look_follows_the_skin_state(self):
        button = self.make_toggle()

        button.set_skin_state('checked')

        assert button.skin_state == 'checked'
        assert button.decoration.decorations[0].background_color == CHECKED

    def test_the_look_comes_back_with_the_state(self):
        button = self.make_toggle()
        button.set_skin_state('checked')

        button.set_skin_state(None)

        assert button.decoration.decorations[0].background_color == BACKGROUND

    def test_the_initial_state_can_be_given(self):
        button = self.make_toggle(skin_state='checked')

        assert button.decoration.decorations[0].background_color == CHECKED

    def test_the_options_given_are_kept_across_states(self):
        button = self.make_toggle(text0_fg=CHECKED)
        button.set_skin_state('checked')

        assert button.component('text0').textNode.get_text_color() == CHECKED


class TestContextCommand:
    def test_the_right_button_calls_the_context_command(self):
        button = make_button(make_skin(), text='OK')
        called = []

        button.set_context_command(lambda: called.append(True))
        messenger.send(DGG.B3CLICK + button.guiId, [None])

        assert called == [True]
