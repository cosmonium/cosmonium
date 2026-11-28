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

"""Unit tests for the scrolled frame with skinned scroll bars."""

import pytest
from direct.gui import DirectGuiGlobals as DGG
from panda3d.core import NodePath, TransparencyAttrib

from cosmonium.ui.widgets.rounded_geom import rounded_frame_options
from cosmonium.ui.widgets.scrolled_frame import SkinnedScrolledFrame

TRACK = (0.1, 0.1, 0.1, 1)
THUMB = [(0.5, 0.5, 0.5, 1)] * 4


def bar_options(prefix, glyph):
    """The options of a scroll bar with rounded track and thumb, and a glyph for each button."""
    options = {f'{prefix}{key}': value for key, value in rounded_frame_options(4, [TRACK]).items()}
    options.update({f'{prefix}thumb_{key}': value for key, value in rounded_frame_options(4, THUMB).items()})
    for button in ('incButton', 'decButton'):
        options[f'{prefix}{button}_frameSize'] = (-7, 7, -7, 7)
        options[f'{prefix}{button}_text'] = glyph
        options[f'{prefix}{button}_text_scale'] = 12
        options[f'{prefix}{button}_relief'] = DGG.FLAT
    return options


def make_frame(**kw):
    options = dict(
        parent=NodePath('root'),
        frameSize=(0, 100, -80, 0),
        canvasSize=(0, 300, -300, 0),
        scrollBarWidth=14,
        **bar_options('verticalScroll_', 'O'),
        **bar_options('horizontalScroll_', 'O'),
    )
    options.update(kw)
    return SkinnedScrolledFrame(**options)


class TestScrolledFrame:
    def test_the_canvas_size_is_applied(self):
        frame = make_frame()

        assert tuple(frame.guiItem.getVirtualFrame()) == (0, 300, -300, 0)

    def test_the_scroll_bars_are_created_with_the_options_of_the_skin(self):
        frame = make_frame()

        assert frame.verticalScroll['relief'] == DGG.TEXTUREBORDER
        assert frame.horizontalScroll.thumb['relief'] == DGG.TEXTUREBORDER
        assert frame.verticalScroll.incButton['frameSize'] == (-7, 7, -7, 7)

    @pytest.mark.parametrize('name', ['verticalScroll', 'horizontalScroll'])
    def test_the_scroll_bars_are_drawn_with_transparency(self, name):
        """The corners of the textures of the rounded frames are transparent."""
        scroll_bar = getattr(make_frame(), name)

        assert scroll_bar.get_transparency() == TransparencyAttrib.M_alpha

    def test_the_glyphs_of_the_buttons_are_centered_in_them(self):
        frame = make_frame()

        for button in (frame.verticalScroll.incButton, frame.verticalScroll.decButton):
            low, high = button.component('text0').get_tight_bounds()
            assert (low.x + high.x) / 2 == pytest.approx(0, abs=1e-3)
            assert (low.z + high.z) / 2 == pytest.approx(0, abs=1e-3)

    def test_the_buttons_sized_on_their_text_are_left_alone(self):
        frame = make_frame(
            **{
                'verticalScroll_incButton_frameSize': None,
                'verticalScroll_incButton_text': 'O',
            }
        )

        assert frame.verticalScroll.incButton.component('text0').getTextPos() == (0, 0)

    def test_the_thumb_stays_rounded_when_the_canvas_changes(self):
        frame = make_frame()

        frame['canvasSize'] = (0, 100, -1000, 0)

        # The scroll bar resizes the thumb, which has no geometry of its own to update
        assert frame.verticalScroll.thumb['relief'] == DGG.TEXTUREBORDER
        assert frame.verticalScroll.thumb['borderWidth'] == (4, 4)
