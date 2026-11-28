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

"""Unit tests for the skinned slider."""

import pytest
from direct.gui import DirectGuiGlobals as DGG
from panda3d.core import NodePath

from cosmonium.ui.widgets.slider import SkinnedSlider

LENGTH = 200
THICKNESS = 6
THUMB = 16


def make_slider(value=0.5, radius=3, fill_radius=3, **kw):
    return SkinnedSlider(
        parent=NodePath('root'),
        range=(0, 1),
        value=value,
        relief=DGG.FLAT,
        borderWidth=(0, 0),
        frameColor=(0.2, 0.2, 0.2, 1),
        frameSize=(-LENGTH / 2, LENGTH / 2, -THUMB / 2, THUMB / 2),
        frameVisibleScale=(1, THICKNESS / THUMB),
        trackThickness=THICKNESS,
        trackRadius=radius,
        thumb_frameSize=(-THUMB / 2, THUMB / 2, -THUMB / 2, THUMB / 2),
        fill_frameColor=(0, 0.5, 1, 1),
        fillRadius=fill_radius,
        **kw,
    )


class TestFill:
    @pytest.mark.parametrize('value', [0.0, 0.25, 0.5, 1.0])
    def test_the_fill_ends_under_the_center_of_the_thumb(self, value):
        slider = make_slider(value=value)

        right = slider.fill['frameSize'][1]
        # The center of the thumb travels between half a thumb of both ends of the track
        thumb_center = -LENGTH / 2 + THUMB / 2 + value * (LENGTH - THUMB)
        assert slider.fill.get_x() + right == pytest.approx(thumb_center)

    def test_the_fill_starts_at_the_beginning_of_the_track(self):
        slider = make_slider()

        assert slider.fill.get_x() == -LENGTH / 2
        assert slider.fill['frameSize'][0] == 0

    def test_the_fill_is_as_thick_as_the_track_and_centered_on_it(self):
        slider = make_slider()

        _, _, bottom, top = slider.fill['frameSize']
        assert top - bottom == THICKNESS
        assert slider.fill.get_z() + bottom == pytest.approx(-THICKNESS / 2)

    def test_the_fill_follows_the_value(self):
        slider = make_slider(value=0.25)
        before = slider.fill['frameSize'][1]

        slider['value'] = 0.75
        slider.commandFunc()

        assert slider.fill['frameSize'][1] == pytest.approx(before + 0.5 * (LENGTH - THUMB))

    def test_the_fill_is_never_narrower_than_its_corners(self):
        slider = make_slider(value=0.0, fill_radius=3)

        assert slider.fill['frameSize'][1] >= 6

    def test_the_fill_is_a_flat_frame_without_corners(self):
        slider = make_slider(fill_radius=0)

        assert slider.fill['frameColor'] == (0, 0.5, 1, 1)
        assert slider.fill['geom'] is None

    def test_the_fill_of_a_rounded_slider_is_painted_by_its_geometry(self):
        slider = make_slider()

        assert slider.fill['geom'] is not None
        assert slider.fill['frameColor'] == (0, 0, 0, 0)

    def test_a_vertical_slider_has_no_fill(self):
        slider = SkinnedSlider(
            parent=NodePath('root'),
            orientation=DGG.VERTICAL,
            frameSize=(-8, 8, -100, 100),
            fill_frameColor=(0, 0.5, 1, 1),
        )

        assert slider.fill.is_hidden()


class TestTrack:
    def test_a_rounded_track_is_painted_by_its_geometry(self):
        slider = make_slider(radius=3)

        assert slider['geom'] is not None
        # The frame is only there to catch the mouse
        assert slider['frameColor'] == (0, 0, 0, 0)

    def test_a_square_track_is_painted_by_its_frame(self):
        slider = make_slider(radius=0)

        assert slider['geom'] is None
        assert slider['frameColor'] == (0.2, 0.2, 0.2, 1)

    def test_the_whole_height_of_the_thumb_is_clickable(self):
        slider = make_slider()

        assert slider['frameSize'] == (-LENGTH / 2, LENGTH / 2, -THUMB / 2, THUMB / 2)
        assert slider['frameVisibleScale'] == (1, THICKNESS / THUMB)


class TestThumb:
    def test_the_thumb_is_a_box_of_the_size_of_the_skin(self):
        slider = make_slider()

        assert slider.thumb['frameSize'] == (-THUMB / 2, THUMB / 2, -THUMB / 2, THUMB / 2)

    def test_the_glyph_of_the_thumb_is_centered_in_its_box(self):
        slider = make_slider(thumb_text='O', thumb_text_scale=18)

        low, high = slider.thumb.component('text0').get_tight_bounds()

        assert (low.x + high.x) / 2 == pytest.approx(0, abs=1e-3)
        assert (low.z + high.z) / 2 == pytest.approx(0, abs=1e-3)

    def test_the_value_is_kept(self):
        slider = make_slider(value=0.3)

        assert slider.getValue() == pytest.approx(0.3)


class TestResize:
    """A sizer lays a widget out by giving a new size to its frame, which starts at the origin of the widget."""

    def test_the_track_follows_the_frame(self):
        slider = make_slider()

        slider['frameSize'] = (0, 300, -THUMB / 2, THUMB / 2)

        low, high = slider.component('geom0').get_tight_bounds()
        assert (low.x, high.x) == pytest.approx((0, 300))

    def test_the_fill_follows_the_frame(self):
        slider = make_slider(value=0.5)

        slider['frameSize'] = (0, 300, -THUMB / 2, THUMB / 2)

        assert slider.fill.get_x() == 0
        assert slider.fill['frameSize'][1] == pytest.approx(THUMB / 2 + 0.5 * (300 - THUMB))

    def test_the_track_keeps_its_thickness_when_the_frame_is_taller(self):
        slider = make_slider()

        slider['frameSize'] = (0, 300, -20, 20)

        assert slider['frameVisibleScale'] == (1, THICKNESS / 40)
        low, high = slider.component('geom0').get_tight_bounds()
        assert high.z - low.z == pytest.approx(THICKNESS)

    def test_the_track_is_centered_in_the_frame(self):
        slider = make_slider()

        slider['frameSize'] = (0, 300, -30, 10)

        low, high = slider.component('geom0').get_tight_bounds()
        assert (low.z + high.z) / 2 == pytest.approx(-10)
        assert slider.fill.get_z() == pytest.approx(-10 + THICKNESS / 2)

    def test_the_visible_height_of_the_track_comes_from_the_frame_without_thickness(self):
        slider = SkinnedSlider(
            parent=NodePath('root'),
            frameSize=(-100, 100, -8, 8),
            frameVisibleScale=(1, 0.25),
            relief=DGG.FLAT,
            frameColor=(1, 1, 1, 1),
        )

        assert slider['frameVisibleScale'] == (1, 0.25)
        assert slider['frameColor'] == (1, 1, 1, 1)
