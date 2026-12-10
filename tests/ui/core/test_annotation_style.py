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


"""Unit tests for the style of the annotations."""

from panda3d.core import LColor

from cosmonium import settings
from cosmonium.parsers.validator import ConfigValidator
from cosmonium.ui.annotation_style import UNSTYLED_COLOR, UNSTYLED_LINE_WIDTH, AnnotationStyle
from cosmonium.ui.loaders.skin import SkinLoader
from cosmonium.ui.managers.theme_manager import ThemeManager
from cosmonium.ui.skin import Selector, UISkin, UISkinEntry

RED = LColor(1, 0, 0, 1)
GREEN = LColor(0, 1, 0, 1)
BLUE = LColor(0, 0, 1, 1)


def make_skin(*entries):
    """Build a skin from (element, class, id, state, properties) tuples."""
    skin = UISkin()
    for element, class_, id_, state, properties in entries:
        skin.add_entry(UISkinEntry(Selector(element, state, class_, id_), properties))
    return skin


class TestAnnotationStyle:
    def test_line_color_is_the_one_of_the_matching_entry(self):
        style = AnnotationStyle(make_skin(('orbit', 'planet', None, None, {'line_color': RED})))

        assert style.get_line_color('orbit', 'planet') == RED

    def test_class_selects_the_entry(self):
        style = AnnotationStyle(
            make_skin(
                ('orbit', 'planet', None, None, {'line_color': RED}),
                ('orbit', 'moon', None, None, {'line_color': GREEN}),
            )
        )

        assert style.get_line_color('orbit', 'moon') == GREEN

    def test_entry_without_class_is_the_default_of_the_other_classes(self):
        style = AnnotationStyle(
            make_skin(
                ('orbit', None, None, None, {'line_color': BLUE}),
                ('orbit', 'planet', None, None, {'line_color': RED}),
            )
        )

        assert style.get_line_color('orbit', 'planet') == RED
        assert style.get_line_color('orbit', 'comet') == BLUE
        assert style.get_line_color('orbit') == BLUE

    def test_id_selects_the_entry(self):
        style = AnnotationStyle(
            make_skin(
                ('grid', None, None, None, {'line_color': BLUE}),
                ('grid', None, 'ecliptic', None, {'line_color': RED}),
            )
        )

        assert style.get_line_color('grid', id_='ecliptic') == RED
        assert style.get_line_color('grid', id_='equatorial') == BLUE

    def test_state_is_only_applied_when_requested(self):
        style = AnnotationStyle(
            make_skin(
                ('orbit', 'planet', None, None, {'line_color': BLUE}),
                ('orbit', None, None, 'selected', {'line_color': RED}),
            )
        )

        assert style.get_line_color('orbit', 'planet') == BLUE
        assert style.get_line_color('orbit', 'planet', state='selected') == RED

    def test_text_color_font_size_and_font_family(self):
        style = AnnotationStyle(make_skin(('label', 'star', None, None, {'text_color': GREEN})))

        assert style.get_text_color('label', 'star') == GREEN

    def test_font_is_none_when_the_skin_has_no_font_family(self):
        style = AnnotationStyle(make_skin(('label', None, None, None, {'text_color': GREEN})))

        assert style.get_font('label') is None

    def test_font_size_is_scaled_by_the_ui_scale(self, monkeypatch):
        skin = SkinLoader(None, ConfigValidator()).load_skin_entries(
            [{'element': 'label', 'font-size': '12px'}, {'element': 'label', 'class': 'constellation', 'font-size': 16}]
        )
        style = AnnotationStyle(skin)
        monkeypatch.setattr(settings, 'ui_scale', 2.0)

        assert style.get_font_size('label', 'planet') == 24.0
        assert style.get_font_size('label', 'constellation') == 32.0

    def test_unset_color_is_reported_and_falls_back_to_a_neutral_color(self, caplog):
        style = AnnotationStyle(make_skin())

        assert style.get_line_color('orbit', 'planet') == UNSTYLED_COLOR
        assert style.get_text_color('label', 'planet') == UNSTYLED_COLOR
        assert "No line-color for annotation 'orbit'" in caplog.text
        assert "No text-color for annotation 'label'" in caplog.text

    def test_line_width_is_the_one_of_the_matching_entry(self):
        style = AnnotationStyle(
            make_skin(
                ('orbit', None, None, None, {'line_width': 0.6}),
                ('orbit', 'planet', None, None, {'line_width': 3}),
            )
        )

        assert style.get_line_width('orbit', 'comet') == 0.6
        assert style.get_line_width('orbit', 'planet') == 3

    def test_unset_line_width_is_reported_and_falls_back(self, caplog):
        style = AnnotationStyle(make_skin())

        assert style.get_line_width('orbit') == UNSTYLED_LINE_WIDTH
        assert "No line-width for annotation 'orbit'" in caplog.text

    def test_glow_is_the_one_of_the_matching_entry(self):
        style = AnnotationStyle(
            make_skin(
                ('orbit', None, None, None, {'glow_intensity': 0.5, 'glow_radius': 4.0, 'glow_coverage': 0.25}),
                ('orbit', 'comet', None, None, {'glow_radius': 0}),
            )
        )

        glow = style.get_glow('orbit', 'planet')
        assert (glow.intensity, glow.radius, glow.coverage) == (0.5, 4.0, 0.25)
        assert glow.enabled
        assert not style.get_glow('orbit', 'comet').enabled

    def test_no_glow_when_the_skin_does_not_set_one(self):
        glow = AnnotationStyle(make_skin()).get_glow('orbit', 'planet')

        assert not glow.enabled
        assert glow.intensity == 0.0
        assert glow.radius == 0.0
        assert glow.coverage == 1.0

    def test_missing_skin_is_an_empty_skin(self):
        style = AnnotationStyle(None)

        assert style.get_line_color('orbit') == UNSTYLED_COLOR
        assert style.get_font('label') is None

    def test_rotation_axis_inherits_the_color_of_the_orbit(self):
        style = AnnotationStyle(make_skin(('orbit', 'moon', None, None, {'line_color': GREEN})))

        orbit = style.get_element('orbit', 'moon')

        assert style.get_line_color('rotation-axis', 'moon', parent=orbit) == GREEN

    def test_rotation_axis_own_entry_overrides_the_orbit_color(self):
        style = AnnotationStyle(
            make_skin(
                ('orbit', 'moon', None, None, {'line_color': GREEN}),
                ('rotation-axis', None, None, None, {'line_color': RED}),
            )
        )

        orbit = style.get_element('orbit', 'moon')

        assert style.get_line_color('rotation-axis', 'moon', parent=orbit) == RED

    def test_rotation_axis_color_depends_on_the_class_of_its_orbit(self):
        style = AnnotationStyle(
            make_skin(
                ('orbit', 'moon', None, None, {'line_color': GREEN}),
                ('orbit', 'planet', None, None, {'line_color': BLUE}),
            )
        )

        moon = style.get_element('orbit', 'moon')
        planet = style.get_element('orbit', 'planet')

        assert style.get_line_color('rotation-axis', 'moon', parent=moon) == GREEN
        assert style.get_line_color('rotation-axis', 'planet', parent=planet) == BLUE

    def test_set_skin_replaces_the_style_and_drops_the_cache(self):
        style = AnnotationStyle(make_skin(('orbit', None, None, None, {'line_color': RED})))
        assert style.get_line_color('orbit') == RED

        style.set_skin(make_skin(('orbit', None, None, None, {'line_color': GREEN})))

        assert style.get_line_color('orbit') == GREEN


class TestThemeManagerAnnotations:
    def test_theme_manager_exposes_the_style_of_its_annotation_skin(self):
        skin = make_skin(('orbit', None, None, None, {'line_color': RED}))

        theme_manager = ThemeManager(None, None, {}, None, skin)

        assert theme_manager.annotation_style.get_line_color('orbit') == RED

    def test_theme_manager_without_annotation_skin_has_an_empty_style(self):
        theme_manager = ThemeManager(None, None, {}, None)

        assert theme_manager.annotation_style.get_line_color('orbit') == UNSTYLED_COLOR

    def test_loading_an_annotation_skin_updates_the_style(self):
        theme_manager = ThemeManager(None, None, {}, None, make_skin(('orbit', None, None, None, {'line_color': RED})))
        style = theme_manager.annotation_style

        theme_manager.load_annotation_skin(make_skin(('orbit', None, None, None, {'line_color': GREEN})))

        # The objects keep the style they got, so it has to be updated in place
        assert theme_manager.annotation_style is style
        assert style.get_line_color('orbit') == GREEN
