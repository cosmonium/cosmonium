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

"""Unit tests for the widgets drawing their indicators with the glyphs of an icon font."""

import builtins
from types import SimpleNamespace

import pytest
from direct.gui import DirectGuiGlobals as DGG
from direct.gui.DirectButton import DirectButton
from direct.gui.DirectFrame import DirectFrame
from direct.gui.OnscreenText import OnscreenText
from direct.showbase.MessengerGlobal import messenger
from panda3d.core import NodePath

from cosmonium.ui.skin import Selector, UIElement, UISkin, UISkinEntry
from cosmonium.ui.widgets.check_button import SkinnedCheckButton
from cosmonium.ui.widgets.glyph import bind_hover_color, center_glyph
from cosmonium.ui.widgets.spin_box import SkinnedSpinBox


@pytest.fixture(autouse=True)
def loader(monkeypatch):
    """DirectSpinBox loads its own font with the global loader of ShowBase."""
    monkeypatch.setattr(builtins, 'loader', SimpleNamespace(loadFont=lambda name: None), raising=False)


def bounds_center(widget, component='text0'):
    low, high = widget.component(component).get_tight_bounds()
    return ((low.x + high.x) / 2, (low.z + high.z) / 2)


class TestCenterGlyph:
    def test_the_obunds_of_the_glyph_is_moved_to_the_origin(self):
        button = DirectButton(parent=NodePath('root'), text='O', text_scale=20)
        # On the baseline of its text, a glyph is above the origin
        assert bounds_center(button)[1] > 1

        assert center_glyph(button) is True

        assert bounds_center(button) == pytest.approx((0, 0), abs=1e-3)

    def test_every_state_of_a_button_shows_the_centered_glyph(self):
        button = DirectButton(parent=NodePath('root'), text='O', text_scale=20)

        center_glyph(button)

        for state in range(4):
            assert bounds_center(button, f'text{state}') == pytest.approx((0, 0), abs=1e-3)

    def test_the_glyph_is_centered_again_when_it_changes(self):
        button = DirectButton(parent=NodePath('root'), text='O', text_scale=20)
        center_glyph(button)

        button['text'] = 'j'
        center_glyph(button)

        assert bounds_center(button) == pytest.approx((0, 0), abs=1e-3)

    def test_a_widget_without_text_is_left_alone(self):
        frame = DirectFrame(parent=NodePath('root'))

        assert center_glyph(frame) is False


class TestCheckButton:
    def make(self, **kw):
        return SkinnedCheckButton(
            parent=NodePath('root'),
            boxPlacement='left',
            indicator_frameSize=(-9, 9, -7, 7),
            indicator_text_scale=16,
            **kw,
        )

    def test_the_indicator_shows_one_glyph_for_each_state(self):
        button = self.make(indicatorGlyphs=('O', 'X'))

        texts = [button.indicator.component(f'text{state}').textNode.get_text() for state in range(2)]

        assert texts == ['O', 'X']

    def test_the_glyphs_are_centered_in_the_indicator(self):
        button = self.make(indicatorGlyphs=('O', 'O'))

        for state in range(2):
            assert bounds_center(button.indicator, f'text{state}') == pytest.approx((0, 0), abs=1e-3)

    def test_the_indicator_has_the_size_of_the_skin_whatever_its_glyphs(self):
        button = self.make(indicatorGlyphs=('O', 'X'))

        assert button.indicator['frameSize'] == (-9, 9, -7, 7)

    def test_the_glyphs_follow_the_state_of_the_check_button(self):
        button = self.make(indicatorGlyphs=('O', 'X'), indicatorValue=1)

        assert button.indicator.guiItem.getState() == 1

    def test_without_glyphs_the_indicator_is_the_one_of_a_check_button(self):
        button = self.make()

        texts = [button.indicator.component(f'text{state}').textNode.get_text() for state in range(2)]
        assert texts == [' ', '*']

    def test_the_command_receives_the_new_value(self):
        values = []
        button = self.make(indicatorGlyphs=('O', 'X'), command=values.append)

        button.commandFunc(None)
        button.commandFunc(None)

        assert values == [1, 0]


class TestSpinBox:
    def make(self, **kw):
        return SkinnedSpinBox(
            parent=NodePath('root'),
            value=5,
            valueType=int,
            textFormat='{}',
            minValue=0,
            maxValue=10,
            stepSize=1,
            **kw,
        )

    def test_the_buttons_show_the_glyphs_of_the_skin(self):
        spin_box = self.make(
            incButton_text='U',
            decButton_text='D',
            incButton_frameSize=(-1, 1, -0.5, 0.5),
            decButton_frameSize=(-1, 1, -0.5, 0.5),
            incButton_relief=DGG.FLAT,
            decButton_relief=DGG.FLAT,
        )

        assert spin_box.incButton.component('text0').textNode.get_text() == 'U'
        assert spin_box.decButton.component('text0').textNode.get_text() == 'D'

    def test_the_glyphs_are_centered_in_their_buttons(self):
        spin_box = self.make(
            incButton_text='O',
            decButton_text='O',
            incButton_text_scale=1.5,
            decButton_text_scale=1.5,
            incButton_frameSize=(-1, 1, -0.5, 0.5),
            decButton_frameSize=(-1, 1, -0.5, 0.5),
        )

        assert bounds_center(spin_box.incButton) == pytest.approx((0, 0), abs=1e-3)
        assert bounds_center(spin_box.decButton) == pytest.approx((0, 0), abs=1e-3)

    def test_a_button_sized_on_its_text_keeps_its_text_where_it_is(self):
        """The arrows of the original font are already in the middle of the button, which is sized on them."""
        spin_box = self.make(incButton_text='O', decButton_text='O')

        assert spin_box.incButton['frameSize'] is None
        assert spin_box.incButton.component('text0').getTextPos() == (0, 0)

    def test_the_buttons_are_stacked_next_to_the_entry(self):
        spin_box = self.make(
            incButton_text='O',
            decButton_text='O',
            incButton_frameSize=(-1, 1, -0.5, 0.5),
            decButton_frameSize=(-1, 1, -0.5, 0.5),
        )

        assert spin_box.incButton.get_z() > spin_box.decButton.get_z()
        assert spin_box.incButton.get_x() == pytest.approx(spin_box.decButton.get_x())
        assert spin_box.incButton.get_x() > spin_box.valueEntry.get_x()

    def test_the_value_is_stepped_by_the_buttons_as_before(self):
        spin_box = self.make()

        spin_box.doStep(1)
        spin_box.doStep(1)
        spin_box.doStep(-1)

        assert spin_box.getValue() == 6


def text_skin(normal, hover):
    skin = UISkin()
    base = UISkinEntry(Selector('onscreen-text', None, None, None), {})
    base.text_color = normal
    skin.add_entry(base)
    if hover is not None:
        over = UISkinEntry(Selector('onscreen-text', 'hover', None, None), {})
        over.text_color = hover
        skin.add_entry(over)
    return skin


def foreground(text):
    return tuple(text.textNode.get_text_color())


class TestBindHoverColor:
    NORMAL = (0.5, 0.5, 0.5, 1)
    HOVER = (1, 1, 1, 1)

    def make(self, skin):
        frame = DirectFrame(parent=NodePath('root'), state=DGG.NORMAL)
        text = OnscreenText(parent=frame, text='X', fg=self.NORMAL)
        return frame, text, bind_hover_color(frame, text, UIElement('onscreen-text'), skin)

    def test_the_text_has_the_color_of_the_hover_state_under_the_mouse(self):
        frame, text, bound = self.make(text_skin(self.NORMAL, self.HOVER))

        messenger.send(DGG.WITHIN + frame.guiId, [None])

        assert bound is True
        assert foreground(text) == self.HOVER

    def test_the_text_gets_its_color_back_when_the_mouse_leaves(self):
        frame, text, _ = self.make(text_skin(self.NORMAL, self.HOVER))

        messenger.send(DGG.WITHIN + frame.guiId, [None])
        messenger.send(DGG.WITHOUT + frame.guiId, [None])

        assert foreground(text) == self.NORMAL

    def test_nothing_is_bound_when_the_skin_has_no_hover_color(self):
        frame, text, bound = self.make(text_skin(self.NORMAL, None))

        messenger.send(DGG.WITHIN + frame.guiId, [None])

        assert bound is False
        assert foreground(text) == self.NORMAL

    def test_nothing_is_bound_when_the_hover_color_is_the_normal_one(self):
        _, _, bound = self.make(text_skin(self.NORMAL, self.NORMAL))

        assert bound is False
