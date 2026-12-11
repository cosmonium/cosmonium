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


"""Unit tests for the CSS-like skin/selector."""

from direct.gui import DirectGuiGlobals as DGG

from cosmonium.ui.skin import ParentSelector, Selector, UIElement, UISkin, UISkinEntry


def make_entry(selector, **config):
    entry = UISkinEntry(selector, {})
    for key, value in config.items():
        setattr(entry, key, value)
    return entry


class TestSelector:
    def test_selector_with_all_none_matches_any_element(self):
        selector = Selector(type_=None, state=None, class_=None, id_=None)
        element = UIElement(type_='button', class_='primary', id_='ok')

        assert selector.applicable(element, state=None) is True

    def test_selector_matches_on_type(self):
        selector = Selector(type_='button', state=None, class_=None, id_=None)

        assert selector.applicable(UIElement(type_='button'), state=None) is True
        assert selector.applicable(UIElement(type_='label'), state=None) is False

    def test_selector_matches_on_class_and_id_together(self):
        selector = Selector(type_=None, state=None, class_='primary', id_='ok')

        assert selector.applicable(UIElement(type_='button', class_='primary', id_='ok'), state=None) is True
        assert selector.applicable(UIElement(type_='button', class_='primary', id_='cancel'), state=None) is False
        assert selector.applicable(UIElement(type_='button', class_='secondary', id_='ok'), state=None) is False

    def test_selector_matches_on_state(self):
        selector = Selector(type_='button', state='hover', class_=None, id_=None)
        element = UIElement(type_='button')

        assert selector.applicable(element, state='hover') is True
        assert selector.applicable(element, state=None) is False
        assert selector.applicable(element, state='active') is False

    def test_selector_requires_all_listed_states(self):
        """A compound pseudo-class selector, like a compound class selector, matches only when
        every listed state is currently active - e.g. ':checked:hover'."""
        selector = Selector(type_='button', state=['checked', 'hover'], class_=None, id_=None)
        element = UIElement(type_='button')

        assert selector.applicable(element, state=['checked', 'hover']) is True
        assert selector.applicable(element, state='checked') is False
        assert selector.applicable(element, state='hover') is False

    def test_element_may_be_in_extra_states_not_required_by_selector(self):
        selector = Selector(type_='button', state='hover', class_=None, id_=None)
        element = UIElement(type_='button')

        assert selector.applicable(element, state=['hover', 'checked']) is True


class TestParentSelector:
    def test_parent_selector_matches_when_an_ancestor_satisfies_the_parent_selector(self):
        parent_selector = Selector(type_='frame', state=None, class_=None, id_=None)
        own_selector = Selector(type_='button', state=None, class_=None, id_=None)
        selector = ParentSelector(parent_selector, own_selector)

        grandparent = UIElement(type_='frame')
        parent = UIElement(type_='sizer', parent=grandparent)
        element = UIElement(type_='button', parent=parent)

        assert selector.applicable(element, state=None) is True

    def test_parent_selector_does_not_match_when_own_selector_fails(self):
        parent_selector = Selector(type_='frame', state=None, class_=None, id_=None)
        own_selector = Selector(type_='label', state=None, class_=None, id_=None)
        selector = ParentSelector(parent_selector, own_selector)

        parent = UIElement(type_='frame')
        element = UIElement(type_='button', parent=parent)

        assert selector.applicable(element, state=None) is False

    def test_parent_selector_does_not_match_when_no_ancestor_satisfies_it(self):
        parent_selector = Selector(type_='frame', state=None, class_=None, id_=None)
        own_selector = Selector(type_='button', state=None, class_=None, id_=None)
        selector = ParentSelector(parent_selector, own_selector)

        root = UIElement(type_='window')
        element = UIElement(type_='button', parent=root)

        assert selector.applicable(element, state=None) is False

    def test_parent_selector_with_no_parent_at_all_does_not_match(self):
        parent_selector = Selector(type_='frame', state=None, class_=None, id_=None)
        own_selector = Selector(type_='button', state=None, class_=None, id_=None)
        selector = ParentSelector(parent_selector, own_selector)

        element = UIElement(type_='button', parent=None)

        assert selector.applicable(element, state=None) is False


class TestSelectorSpecificity:
    """Tests for Selector.specificity()."""

    def test_empty_selector_has_zero_specificity(self):
        selector = Selector(None, None, None, None)
        assert selector.specificity() == (0, 0, 0)

    def test_type_only(self):
        selector = Selector('button', None, None, None)
        assert selector.specificity() == (0, 0, 1)

    def test_class_only(self):
        selector = Selector(None, None, 'primary', None)
        assert selector.specificity() == (0, 1, 0)

    def test_state_only(self):
        selector = Selector(None, 'hover', None, None)
        assert selector.specificity() == (0, 1, 0)

    def test_compound_state_specificity_counts_each_state(self):
        single = Selector(None, 'hover', None, None)
        compound = Selector(None, ['hover', 'checked'], None, None)

        assert compound.specificity() > single.specificity()
        assert compound.specificity() == (0, 2, 0)

    def test_id_only(self):
        selector = Selector(None, None, None, 'ok')
        assert selector.specificity() == (1, 0, 0)

    def test_id_outweighs_class_and_type(self):
        id_selector = Selector(None, None, None, 'ok')
        class_and_type_selector = Selector('button', 'hover', 'primary', None)
        assert id_selector.specificity() > class_and_type_selector.specificity()

    def test_class_outweighs_type(self):
        class_selector = Selector(None, None, 'primary', None)
        type_selector = Selector('button', None, None, None)
        assert class_selector.specificity() > type_selector.specificity()

    def test_parent_selector_accumulates_specificity(self):
        selector = ParentSelector(Selector(None, None, None, 'hud'), Selector('button', None, None, None))
        # id (from parent) + type (from own selector)
        assert selector.specificity() == (1, 0, 1)


class TestCascade:
    """Tests for UISkin.collect_entries_for's specificity-based cascade."""

    def test_id_selector_wins_over_later_type_selector(self):
        skin = UISkin()
        skin.add_entry(UISkinEntry(Selector('button', None, None, 'ok'), {'text_color': 'from-id'}))
        skin.add_entry(UISkinEntry(Selector('button', None, None, None), {'text_color': 'from-type'}))

        result = skin.get(UIElement(type_='button', id_='ok'))

        assert result.text_color == 'from-id'

    def test_class_selector_wins_over_type_selector_regardless_of_order(self):
        skin = UISkin()
        # Declared after the class rule, but less specific: must not win.
        skin.add_entry(UISkinEntry(Selector('button', None, 'primary', None), {'text_color': 'from-class'}))
        skin.add_entry(UISkinEntry(Selector('button', None, None, None), {'text_color': 'from-type'}))

        result = skin.get(UIElement(type_='button', class_='primary'))

        assert result.text_color == 'from-class'

    def test_equal_specificity_later_declaration_wins(self):
        skin = UISkin()
        skin.add_entry(UISkinEntry(Selector('button', None, None, None), {'text_color': 'first'}))
        skin.add_entry(UISkinEntry(Selector('button', None, None, None), {'text_color': 'second'}))

        result = skin.get(UIElement(type_='button'))

        assert result.text_color == 'second'

    def test_non_matching_entries_are_ignored(self):
        skin = UISkin()
        skin.add_entry(UISkinEntry(Selector('label', None, None, None), {'text_color': 'from-label'}))

        result = skin.get(UIElement(type_='button'))

        assert result.text_color is None

    def test_only_property_set_by_higher_specificity_entry_is_overridden(self):
        skin = UISkin()
        skin.add_entry(UISkinEntry(Selector(None, None, None, None), {'text_color': 'base', 'font_family': 'Sans'}))
        skin.add_entry(UISkinEntry(Selector('button', None, None, 'ok'), {'text_color': 'from-id'}))

        result = skin.get(UIElement(type_='button', id_='ok'))

        # Higher-specificity rule overrides text_color, but doesn't touch font_family.
        assert result.text_color == 'from-id'
        assert result.font_family == 'Sans'


class TestSkinEntry:
    def test_skin_entry_getattr_returns_none_for_unset_property(self):
        entry = UISkinEntry(Selector(None, None, None, None), {})

        assert entry.background_color is None

    def test_skin_entry_setattr_ignores_none_values(self):
        entry = UISkinEntry(Selector(None, None, None, None), {'text_color': 'red'})

        entry.text_color = None

        assert entry.text_color == 'red'

    def test_skin_entry_setattr_stores_non_none_values(self):
        entry = UISkinEntry(Selector(None, None, None, None), {})

        entry.text_color = 'blue'

        assert entry.text_color == 'blue'

    def test_skin_entry_update_merges_and_overrides_config_from_another_entry(self):
        base = UISkinEntry(Selector(None, None, None, None), {'text_color': 'red', 'font_family': 'sans'})
        override = UISkinEntry(Selector(None, None, None, None), {'text_color': 'blue'})

        base.update(override)

        assert base.text_color == 'blue'
        assert base.font_family == 'sans'


class TestSkinCascade:
    def test_collect_entries_for_merges_in_declaration_order_last_match_wins(self):
        skin = UISkin()
        skin.add_entry(make_entry(Selector('button', None, None, None), text_color='red', font_family='sans'))
        skin.add_entry(make_entry(Selector('button', None, 'primary', None), text_color='blue'))

        element = UIElement(type_='button', class_='primary')
        style = skin.collect_entries_for(element, state=None)

        assert style.text_color == 'blue'
        assert style.font_family == 'sans'

    def test_collect_entries_for_ignores_non_matching_entries(self):
        skin = UISkin()
        skin.add_entry(make_entry(Selector('label', None, None, None), text_color='green'))

        element = UIElement(type_='button')
        style = skin.collect_entries_for(element, state=None)

        assert style.text_color is None

    def test_get_returns_same_result_as_collect_entries_for(self):
        skin = UISkin()
        skin.add_entry(make_entry(Selector('button', None, None, None), text_color='red'))
        element = UIElement(type_='button')

        assert skin.get(element).text_color == skin.collect_entries_for(element, None).text_color


class TestInheritance:
    """Tests for the inheritance of text-related properties from ancestor elements."""

    def test_text_color_inherits_from_parent(self):
        skin = UISkin()
        skin.add_entry(UISkinEntry(Selector(None, None, 'hud', None), {'text_color': 'hud-color'}))
        parent = UIElement(type_='frame', class_='hud')
        child = UIElement(type_='button', parent=parent)

        result = skin.get(child)

        assert result.text_color == 'hud-color'

    def test_inheritance_recurses_through_multiple_ancestors(self):
        skin = UISkin()
        skin.add_entry(UISkinEntry(Selector(None, None, 'hud', None), {'font_family': 'Sans'}))
        grandparent = UIElement(type_='frame', class_='hud')
        parent = UIElement(type_='frame', parent=grandparent)
        child = UIElement(type_='button', parent=parent)

        result = skin.get(child)

        assert result.font_family == 'Sans'

    def test_own_matching_entry_takes_precedence_over_inheritance(self):
        skin = UISkin()
        skin.add_entry(UISkinEntry(Selector(None, None, 'hud', None), {'text_color': 'hud-color'}))
        skin.add_entry(UISkinEntry(Selector('button', None, None, None), {'text_color': 'button-color'}))
        parent = UIElement(type_='frame', class_='hud')
        child = UIElement(type_='button', parent=parent)

        result = skin.get(child)

        assert result.text_color == 'button-color'

    def test_line_color_inherits_from_parent(self):
        skin = UISkin()
        skin.add_entry(UISkinEntry(Selector('orbit', None, None, None), {'line_color': 'orbit-color'}))
        parent = UIElement(type_='orbit')
        child = UIElement(type_='rotation-axis', parent=parent)

        assert skin.get(child).line_color == 'orbit-color'

    def test_non_inheritable_properties_do_not_propagate(self):
        skin = UISkin()
        skin.add_entry(UISkinEntry(Selector(None, None, 'hud', None), {'background_color': 'hud-bg'}))
        parent = UIElement(type_='frame', class_='hud')
        child = UIElement(type_='button', parent=parent)

        result = skin.get(child)

        assert result.background_color is None

    def test_root_element_without_parent_has_no_inherited_value(self):
        skin = UISkin()
        result = skin.get(UIElement(type_='frame'))

        assert result.text_color is None

    def test_inheritance_ignores_the_child_state(self):
        skin = UISkin()
        skin.add_entry(UISkinEntry(Selector(None, None, 'hud', None), {'text_color': 'default'}))
        skin.add_entry(UISkinEntry(Selector(None, 'hover', 'hud', None), {'text_color': 'parent-hover'}))
        parent = UIElement(type_='frame', class_='hud')
        child = UIElement(type_='button', parent=parent)

        # The child is hovered, but that doesn't make the parent "hovered" too.
        result = skin.get(child, state='hover')

        assert result.text_color == 'default'


class TestMultiClassSelectors:
    """Tests for compound class selectors."""

    def test_element_with_single_class_string_still_matches(self):
        selector = Selector('button', None, 'primary', None)
        element = UIElement(type_='button', class_='primary')

        assert selector.applicable(element, None)

    def test_selector_requires_all_listed_classes(self):
        selector = Selector('button', None, ['primary', 'large'], None)

        assert selector.applicable(UIElement(type_='button', class_=['primary', 'large']), None)
        assert not selector.applicable(UIElement(type_='button', class_='primary'), None)
        assert not selector.applicable(UIElement(type_='button', class_=None), None)

    def test_element_may_have_extra_classes_not_required_by_selector(self):
        selector = Selector('button', None, 'primary', None)
        element = UIElement(type_='button', class_=['primary', 'large'])

        assert selector.applicable(element, None)

    def test_compound_class_specificity_counts_each_class(self):
        single = Selector('button', None, 'primary', None)
        compound = Selector('button', None, ['primary', 'large'], None)

        assert compound.specificity() > single.specificity()
        assert compound.specificity() == (0, 2, 1)

    def test_compound_selector_wins_cascade_over_single_class_selector(self):
        skin = UISkin()
        skin.add_entry(UISkinEntry(Selector('button', None, 'primary', None), {'text_color': 'single'}))
        skin.add_entry(UISkinEntry(Selector('button', None, ['primary', 'large'], None), {'text_color': 'compound'}))

        result = skin.get(UIElement(type_='button', class_=['primary', 'large']))

        assert result.text_color == 'compound'


def _fixed(value):
    return lambda element, skin: value


class TestSkinGetStyle:
    def test_get_style_for_button_maps_colors_and_font(self):
        skin = UISkin()
        skin.add_entry(
            make_entry(
                Selector('button', None, None, None),
                background_color='bg',
                text_color='fg',
                font_family='sans',
                font_style='normal',
                font_weight='normal',
                font_size=_fixed(12),
            )
        )
        element = UIElement(type_='button')

        params = skin.get_style(element)

        # No hover/active/disabled override is declared, so all 4 native visual states
        # are set to the base color.
        assert params['frameColor'] == ['bg', 'bg', 'bg', 'bg']
        assert params['text0_fg'] == 'fg'
        assert params['text1_fg'] == 'fg'
        assert params['text2_fg'] == 'fg'
        assert params['text3_fg'] == 'fg'

    def test_get_style_for_textless_button_omits_text_color(self):
        """A button with no label (e.g. a scrollbar thumb) must not get text0_fg..text3_fg."""
        skin = UISkin()
        skin.add_entry(
            make_entry(
                Selector('button', None, None, None), background_color='bg', text_color='fg', font_size=_fixed(12)
            )
        )
        element = UIElement(type_='button')

        params = skin.get_style(element, has_text=False)

        assert params['frameColor'] == ['bg', 'bg', 'bg', 'bg']
        assert 'text_fg' not in params
        assert 'text0_fg' not in params
        assert 'text1_fg' not in params
        assert 'text2_fg' not in params
        assert 'text3_fg' not in params

    def test_get_style_for_check_button_indicator_sets_two_text_states(self):
        """A DirectCheckButton's indicator is a DirectButton with only 2 states (unchecked/checked)."""
        skin = UISkin()
        skin.add_entry(
            make_entry(
                Selector('button', None, None, None), background_color='bg', text_color='fg', font_size=_fixed(12)
            )
        )
        element = UIElement(type_='check-button')

        params = skin.get_style(element)

        assert params['indicator_text0_fg'] == 'fg'
        assert params['indicator_text1_fg'] == 'fg'
        assert 'indicator_text2_fg' not in params
        assert 'indicator_text3_fg' not in params

    def test_get_style_for_frame_only_maps_background_color(self):
        skin = UISkin()
        skin.add_entry(make_entry(Selector('frame', None, None, None), background_color='bg', font_size=_fixed(12)))
        element = UIElement(type_='frame')

        params = skin.get_style(element)

        assert params == {'frameColor': 'bg'}

    def test_get_style_applies_prefix_to_every_parameter_key(self):
        skin = UISkin()
        skin.add_entry(make_entry(Selector('frame', None, None, None), background_color='bg', font_size=_fixed(12)))
        element = UIElement(type_='frame')

        params = skin.get_style(element, prefix='inner_')

        assert params == {'inner_frameColor': 'bg'}

    def test_get_style_for_button_resolves_native_states_independently(self):
        """The frameColor of a DirectButton is a list of color [ready, press, rollover, disabled] list,
        one per native visual state, each independently overridable from the skin."""
        skin = UISkin()
        skin.add_entry(make_entry(Selector('button', None, None, None), background_color='up', font_size=_fixed(12)))
        skin.add_entry(make_entry(Selector('button', 'hover', None, None), background_color='hovered'))
        skin.add_entry(make_entry(Selector('button', 'disabled', None, None), background_color='off'))
        element = UIElement(type_='button')

        params = skin.get_style(element)

        # press/rollover/disabled fall back to the base color unless overridden.
        assert params['frameColor'] == ['up', 'up', 'hovered', 'off']

    def test_get_style_for_button_combines_custom_state_with_native_states(self):
        """A custom pseudo-class (e.g. 'checked') combines with the native hover/press/disabled
        states, like CSS compound pseudo-classes (':checked:hover')."""
        skin = UISkin()
        skin.add_entry(make_entry(Selector('button', None, None, None), background_color='up'))
        skin.add_entry(make_entry(Selector('button', 'checked', None, None), background_color='checked-up'))
        skin.add_entry(
            make_entry(Selector('button', ['checked', 'hover'], None, None), background_color='checked-hover')
        )
        element = UIElement(type_='button')

        params = skin.get_style(element, state='checked')

        assert params['frameColor'] == ['checked-up', 'checked-up', 'checked-hover', 'checked-up']


class TestResolvedSizes:
    """Tests for the resolution of the font size and of the `width`/`height` properties."""

    def test_font_size_falls_back_to_the_root_font_size(self):
        """An element no entry gives a font size to uses the skin root font size, as in CSS."""
        skin = UISkin()
        skin.root_font_size = 20

        style = skin.get(UIElement(type_='button'))

        assert style.resolved_font_size(UIElement(type_='button'), skin) == 20

    def test_size_defaults_to_the_font_size(self):
        """Unset `width` and `height` default to the element's font size, i.e. to "1em"."""
        skin = UISkin()
        skin.add_entry(make_entry(Selector('button', None, None, None), font_size=_fixed(12)))
        element = UIElement(type_='button')

        assert skin.get(element).resolved_size(element, skin) == (12, 12)

    def test_size_uses_the_given_default_for_the_unset_dimensions(self):
        """A container passing a default of 0 is sized by its content on the unset dimensions."""
        skin = UISkin()
        skin.add_entry(make_entry(Selector('frame', None, None, None), font_size=_fixed(12), height=_fixed(48)))
        element = UIElement(type_='frame')

        assert skin.get(element).resolved_size(element, skin, default=0) == (0, 48)

    def test_size_is_taken_from_the_matching_entries(self):
        skin = UISkin()
        skin.add_entry(
            make_entry(Selector('button', None, None, None), font_size=_fixed(12), width=_fixed(24), height=_fixed(32))
        )
        element = UIElement(type_='button')

        assert skin.get(element).resolved_size(element, skin) == (24, 32)

    def test_size_is_targeted_by_the_cascade_like_any_other_property(self):
        """A descendant selector sizes every icon of a dock, however deeply nested."""
        skin = UISkin()
        skin.add_entry(make_entry(Selector('button', None, None, None), font_size=_fixed(12)))
        skin.add_entry(
            make_entry(
                ParentSelector(Selector(None, None, 'dock', None), Selector('button', None, None, None)),
                width=_fixed(24),
                height=_fixed(24),
            )
        )
        dock = UIElement(type_='frame', class_='dock')
        nested = UIElement(type_='frame', class_='layout', parent=dock)
        element = UIElement(type_='button', parent=nested)

        assert skin.get(element).resolved_size(element, skin) == (24, 24)
        # A button outside of any dock keeps the default size
        outside = UIElement(type_='button')
        assert skin.get(outside).resolved_size(outside, skin) == (12, 12)


class TestBoxProperties:
    """Tests for the resolution of the CSS-like box properties of a style."""

    def test_margin_and_padding_resolve_to_the_four_edges(self):
        skin = UISkin()
        skin.add_entry(
            make_entry(
                Selector('frame', None, None, None),
                margin=[_fixed(1), _fixed(2), _fixed(3), _fixed(4)],
                padding=[_fixed(5), _fixed(6), _fixed(7), _fixed(8)],
            )
        )
        element = UIElement(type_='frame')
        style = skin.get(element)

        assert style.get_edge_lengths('margin', element, skin) == (1, 2, 3, 4)
        assert style.get_edge_lengths('padding', element, skin) == (5, 6, 7, 8)

    def test_unset_edges_resolve_to_zero(self):
        skin = UISkin()
        element = UIElement(type_='frame')
        style = skin.get(element)

        assert style.get_edge_lengths('margin', element, skin) == (0, 0, 0, 0)

    def test_gap_resolves_to_the_column_and_row_spacing(self):
        skin = UISkin()
        skin.add_entry(make_entry(Selector('frame', None, None, None), gap=(_fixed(8), _fixed(4))))
        element = UIElement(type_='frame')

        assert skin.get(element).get_gap(element, skin) == (8, 4)

    def test_unset_gap_resolves_to_zero(self):
        skin = UISkin()
        element = UIElement(type_='frame')

        assert skin.get(element).get_gap(element, skin) == (0, 0)

    def test_get_length_falls_back_on_the_default(self):
        skin = UISkin()
        element = UIElement(type_='frame')
        style = skin.get(element)

        assert style.get_length('border_width', element, skin) == 0
        assert style.get_length('border_width', element, skin, default=3) == 3


class TestTextAlign:
    """Tests for the `text-align` property."""

    def test_text_align_is_added_to_the_style_of_a_label(self):
        skin = UISkin()
        skin.add_entry(make_entry(Selector('label', None, None, None), text_align='center', font_size=_fixed(12)))
        element = UIElement(type_='label')

        assert skin.get_style(element)['text_align'] == 'center'

    def test_text_align_is_left_out_when_unset(self):
        """The widget keeps its own default when the skin says nothing."""
        skin = UISkin()
        skin.add_entry(make_entry(Selector('label', None, None, None), font_size=_fixed(12)))
        element = UIElement(type_='label')

        assert 'text_align' not in skin.get_style(element)

    def test_text_align_inherits_from_an_ancestor(self):
        skin = UISkin()
        skin.add_entry(make_entry(Selector(None, None, 'dock', None), text_align='right'))
        parent = UIElement(type_='frame', class_='dock')
        element = UIElement(type_='label', parent=parent)

        assert skin.get(element).text_align == 'right'


class TestTextShadow:
    """Tests for the `text-shadow` property."""

    def test_text_shadow_is_added_to_the_style_of_an_onscreen_text(self):
        skin = UISkin()
        skin.add_entry(
            make_entry(Selector('onscreen-text', None, None, None), text_shadow=(0, 0, 0, 1), font_size=_fixed(12))
        )

        assert skin.get_style(UIElement(type_='onscreen-text'))['shadow'] == (0, 0, 0, 1)

    def test_text_shadow_is_left_out_when_unset(self):
        skin = UISkin()
        skin.add_entry(make_entry(Selector('onscreen-text', None, None, None), font_size=_fixed(12)))

        assert 'shadow' not in skin.get_style(UIElement(type_='onscreen-text'))

    def test_text_shadow_inherits_from_an_ancestor(self):
        skin = UISkin()
        skin.add_entry(make_entry(Selector(None, None, 'hud', None), text_shadow=(0, 0, 0, 1)))
        parent = UIElement(type_='frame', class_='hud')
        element = UIElement(type_='onscreen-text', parent=parent)

        assert skin.get(element).text_shadow == (0, 0, 0, 1)


class TestSizerStyle:
    """Tests for the layout parameters a sizer and its cells take from the skin."""

    def test_the_gap_of_a_sizer_comes_from_its_gap_property(self):
        skin = UISkin()
        skin.add_entry(make_entry(Selector('sizer', None, None, None), gap=(_fixed(8), _fixed(4))))
        element = UIElement(type_='sizer')

        assert skin.get_style(element) == {'gaps': (8, 4)}

    def test_the_borders_of_a_cell_come_from_the_margin_property(self):
        skin = UISkin()
        skin.add_entry(
            make_entry(Selector('sizer', None, None, None), margin=[_fixed(1), _fixed(2), _fixed(3), _fixed(4)])
        )
        element = UIElement(type_='sizer')

        assert skin.get_style(element, usage='cell') == {'borders': (1, 2, 3, 4)}


class TestContent:
    """Tests for the `content` property, the text or icon glyph drawn by an element."""

    def test_the_content_of_a_button_is_its_text(self):
        skin = UISkin()
        skin.add_entry(make_entry(Selector('button', None, None, None), content='\U000f0140', font_size=_fixed(12)))

        assert skin.get_style(UIElement(type_='button'))['text'] == '\U000f0140'

    def test_a_button_without_content_keeps_the_text_given_by_its_widget(self):
        skin = UISkin()
        skin.add_entry(make_entry(Selector('button', None, None, None), font_size=_fixed(12)))

        assert 'text' not in skin.get_style(UIElement(type_='button'))

    def test_a_button_without_text_ignores_its_content(self):
        skin = UISkin()
        skin.add_entry(make_entry(Selector('button', None, None, None), content='\U000f0140', font_size=_fixed(12)))

        assert 'text' not in skin.get_style(UIElement(type_='button'), has_text=False)

    def test_the_content_of_an_onscreen_text_is_its_text(self):
        skin = UISkin()
        skin.add_entry(
            make_entry(Selector('onscreen-text', None, 'close-text', None), content='\U000f0156', font_size=_fixed(12))
        )

        params = skin.get_style(UIElement(type_='onscreen-text', class_='close-text'))

        assert params['text'] == '\U000f0156'

    def test_an_onscreen_text_without_content_keeps_the_text_given_by_its_widget(self):
        skin = UISkin()
        skin.add_entry(make_entry(Selector('onscreen-text', None, None, None), font_size=_fixed(12)))

        assert 'text' not in skin.get_style(UIElement(type_='onscreen-text'))

    def test_content_is_not_inherited(self):
        skin = UISkin()
        skin.add_entry(make_entry(Selector(None, None, 'icons', None), content='x', font_size=_fixed(12)))
        parent = UIElement(type_='frame', class_='icons')

        assert skin.get(UIElement(type_='button', parent=parent)).content is None


def _slider_skin(**thumb):
    """A skin with a 200x6 slider, a 16x16 thumb and a rounded filled track."""
    skin = UISkin()
    skin.add_entry(
        make_entry(
            Selector('slider', None, None, None),
            background_color='track',
            border_radius=_fixed(3),
            width=_fixed(200),
            height=_fixed(6),
            font_size=_fixed(12),
        )
    )
    skin.add_entry(
        make_entry(
            Selector('button', None, 'thumb', None),
            background_color='thumb-bg',
            text_color='thumb-fg',
            width=_fixed(16),
            height=_fixed(16),
            font_size=_fixed(18),
            **thumb,
        )
    )
    skin.add_entry(
        make_entry(
            Selector('frame', None, 'fill', None),
            background_color='fill',
            border_radius=_fixed(2),
            font_size=_fixed(12),
        )
    )
    return skin


class TestSliderStyle:
    """Tests for the style of a slider."""

    def test_the_slider_is_as_long_as_its_width_and_as_high_as_its_thumb(self):
        params = _slider_skin().get_style(UIElement(type_='slider'))

        assert params['frameSize'] == (-100, 100, -8, 8)

    def test_the_track_is_as_thick_as_the_height_of_the_slider(self):
        params = _slider_skin().get_style(UIElement(type_='slider'))

        assert params['frameVisibleScale'] == (1, 6 / 16)
        assert params['trackThickness'] == 6

    def test_the_widget_is_as_high_as_its_track_when_the_thumb_is_smaller(self):
        skin = _slider_skin()
        skin.add_entry(make_entry(Selector('button', None, 'thumb', None), height=_fixed(4)))

        params = skin.get_style(UIElement(type_='slider'))

        assert params['frameSize'] == (-100, 100, -3, 3)
        assert params['frameVisibleScale'] == (1, 1)

    def test_the_colors_and_corners_of_the_track_and_of_its_fill_come_from_the_skin(self):
        params = _slider_skin().get_style(UIElement(type_='slider'))

        assert params['frameColor'] == 'track'
        assert params['trackRadius'] == 3
        assert params['fill_frameColor'] == 'fill'
        assert params['fillRadius'] == 2

    def test_the_thumb_is_a_box_of_its_own_size(self):
        params = _slider_skin().get_style(UIElement(type_='slider'))

        assert params['thumb_frameSize'] == (-8, 8, -8, 8)
        assert params['thumb_frameColor'] == ['thumb-bg'] * 4
        assert 'thumb_text' not in params
        assert 'thumb_text0_fg' not in params

    def test_a_box_thumb_with_a_border_is_beveled(self):
        params = _slider_skin(border_width=_fixed(2)).get_style(UIElement(type_='slider'))

        assert params['thumb_relief'] == DGG.RAISED
        assert params['thumb_borderWidth'] == (2, 2)

    def test_a_glyph_thumb_is_flat_whatever_its_border(self):
        params = _slider_skin(border_width=_fixed(2), content='\U000f0765').get_style(UIElement(type_='slider'))

        assert params['thumb_relief'] == DGG.FLAT
        assert params['thumb_borderWidth'] == (0, 0)

    def test_the_thumb_is_a_glyph_when_it_has_a_content(self):
        params = _slider_skin(content='\U000f0765').get_style(UIElement(type_='slider'))

        assert params['thumb_text'] == '\U000f0765'
        assert params['thumb_text0_fg'] == 'thumb-fg'
        assert params['thumb_text_scale'] == (18, 18)

    def test_the_thumb_only_follows_the_slider_it_belongs_to(self):
        skin = _slider_skin()
        skin.add_entry(
            make_entry(
                Selector('button', None, 'thumb', None),
                background_color='bar-thumb',
            )
        )
        skin.add_entry(
            make_entry(
                ParentSelector(Selector('slider', None, None, None), Selector('button', None, 'thumb', None)),
                background_color='slider-thumb',
            )
        )

        slider_params = skin.get_style(UIElement(type_='slider'))
        bar_thumb = UIElement(type_='button', class_='thumb', parent=UIElement(type_='scroll-bar'))

        assert slider_params['thumb_frameColor'] == ['slider-thumb'] * 4
        assert skin.get_style(bar_thumb, has_text=False)['frameColor'] == ['bar-thumb'] * 4

    def test_the_fill_is_left_out_when_the_skin_has_none(self):
        skin = UISkin()
        skin.add_entry(make_entry(Selector('slider', None, None, None), width=_fixed(200), height=_fixed(6)))
        skin.add_entry(make_entry(Selector('button', None, 'thumb', None), width=_fixed(16), height=_fixed(16)))

        params = skin.get_style(UIElement(type_='slider'))

        assert 'fill_frameColor' not in params
        assert 'fillRadius' not in params


def _option_menu_skin(**marker):
    """A skin with a rounded option menu, a rounded list and a glyph marker."""
    skin = UISkin()
    skin.add_entry(
        make_entry(
            Selector('option-menu', None, None, None),
            background_color='menu-bg',
            text_color='menu-fg',
            border_radius=_fixed(4),
            font_size=_fixed(12),
        )
    )
    skin.add_entry(
        make_entry(
            Selector('frame', None, 'popup', None),
            background_color='popup-bg',
            border_color='popup-border',
            border_width=_fixed(1),
            border_radius=_fixed(6),
            padding=[_fixed(2), _fixed(4), _fixed(6), _fixed(8)],
            margin=[_fixed(0), _fixed(0), _fixed(0), _fixed(5)],
            font_size=_fixed(12),
        )
    )
    skin.add_entry(
        make_entry(
            Selector('button', None, 'item', None),
            background_color='item-bg',
            text_color='item-fg',
            padding=[_fixed(6), _fixed(6), _fixed(3), _fixed(3)],
            font_size=_fixed(12),
        )
    )
    skin.add_entry(
        make_entry(
            Selector('button', 'hover', 'item', None),
            background_color='item-hover-bg',
            text_color='item-hover-fg',
        )
    )
    skin.add_entry(
        make_entry(
            Selector('label', None, 'popup-marker', None),
            text_color='marker-fg',
            width=_fixed(24),
            height=_fixed(12),
            margin=[_fixed(6), _fixed(6), _fixed(0), _fixed(0)],
            font_size=_fixed(24),
            **marker,
        )
    )
    return skin


class TestOptionMenuStyle:
    """Tests for the style of an option menu, scaled to its font size."""

    def test_the_corners_of_the_button_and_of_the_list_come_from_the_skin(self):
        params = _option_menu_skin().get_style(UIElement(type_='option-menu'))

        assert params['buttonRadius'] == 4
        assert params['popupRadius'] == 6

    def test_the_button_gets_its_border_and_padding_from_the_option_menu(self):
        skin = _option_menu_skin()
        skin.add_entry(
            make_entry(
                Selector('option-menu', None, None, None),
                border_color='menu-border',
                border_width=_fixed(2),
                padding=[_fixed(1), _fixed(2), _fixed(3), _fixed(4)],
            )
        )

        params = skin.get_style(UIElement(type_='option-menu'))

        assert params['buttonBorderWidth'] == 2
        assert params['buttonBorderColor'] == 'menu-border'
        assert params['buttonPadding'] == (1, 2, 3, 4)

    def test_the_list_gets_its_colors_border_and_padding_from_the_popup_frame(self):
        params = _option_menu_skin().get_style(UIElement(type_='option-menu'))

        assert params['popupMenu_frameColor'] == 'popup-bg'
        assert params['popupBorderColor'] == 'popup-border'
        assert params['popupBorderWidth'] == 1
        # Horizontal and vertical padding, as the average of both sides
        assert params['popupPadding'] == (3, 7)

    def test_the_gap_between_the_button_and_the_list_is_the_margin_over_the_list(self):
        params = _option_menu_skin().get_style(UIElement(type_='option-menu'))

        assert params['popupGap'] == 5

    def test_items_have_their_own_colors_and_padding_relative_to_the_font_size(self):
        params = _option_menu_skin().get_style(UIElement(type_='option-menu'))

        assert params['item_frameColor'] == 'item-bg'
        assert params['item_text_fg'] == 'item-fg'
        assert params['item_pad'] == (0.5, 0.25)

    def test_the_highlighted_item_has_its_own_colors(self):
        params = _option_menu_skin().get_style(UIElement(type_='option-menu'))

        assert params['highlightColor'] == 'item-hover-bg'
        assert params['highlightTextColor'] == 'item-hover-fg'

    def test_items_are_flat_when_the_list_is_rounded(self):
        params = _option_menu_skin().get_style(UIElement(type_='option-menu'))

        assert params['item_relief'] == DGG.FLAT

    def test_items_keep_their_relief_when_nothing_is_rounded(self):
        skin = UISkin()
        skin.add_entry(make_entry(Selector('option-menu', None, None, None), font_size=_fixed(12)))

        params = skin.get_style(UIElement(type_='option-menu'))

        assert 'item_relief' not in params
        assert params['buttonRadius'] == 0
        assert params['popupRadius'] == 0

    def test_the_popup_marker_is_left_alone_without_content(self):
        params = _option_menu_skin().get_style(UIElement(type_='option-menu'))

        assert not [key for key in params if key.startswith('popupMarker')]

    def test_the_popup_marker_is_a_glyph_with_content(self):
        params = _option_menu_skin(content='\U000f0140').get_style(UIElement(type_='option-menu'))

        assert params['popupMarker_text'] == '\U000f0140'
        assert params['popupMarker_text_fg'] == 'marker-fg'
        assert params['popupMarker_relief'] is None
        assert params['popupMarker_scale'] == 1
        # 24x12 px box in a menu scaled to 12px, with a 6px margin on each side
        assert params['popupMarker_frameSize'] == (-1.0, 1.0, -0.5, 0.5)
        assert params['popupMarkerBorder'] == (0.5, 0)
        # The 24px glyph is twice as big as the font of the menu
        assert params['popupMarker_text_scale'] == 2


class TestCheckButtonStyle:
    """Tests for the glyph indicator of a check button."""

    def _skin(self, checked_content='checked'):
        skin = UISkin()
        skin.add_entry(
            make_entry(
                Selector('button', None, 'indicator', None),
                background_color='bg',
                text_color='fg',
                width=_fixed(18),
                height=_fixed(14),
                content='unchecked',
                font_size=_fixed(12),
            )
        )
        if checked_content is not None:
            skin.add_entry(
                make_entry(Selector('button', 'active', 'indicator', None), content=checked_content, text_color='on')
            )
        return skin

    def test_the_indicator_glyphs_are_the_content_of_the_indicator_and_of_its_active_state(self):
        params = self._skin().get_style(UIElement(type_='check-button'))

        assert params['indicatorGlyphs'] == ('unchecked', 'checked')

    def test_the_indicator_glyph_is_the_same_for_both_states_when_the_skin_has_one(self):
        params = self._skin(checked_content=None).get_style(UIElement(type_='check-button'))

        assert params['indicatorGlyphs'] == ('unchecked', 'unchecked')

    def test_the_indicator_has_the_size_of_the_skin(self):
        params = self._skin().get_style(UIElement(type_='check-button'))

        assert params['indicator_frameSize'] == (-9, 9, -7, 7)
        assert params['boxRelief'] == DGG.FLAT

    def test_each_state_of_the_indicator_has_its_own_color(self):
        params = self._skin().get_style(UIElement(type_='check-button'))

        assert params['indicator_text0_fg'] == 'fg'
        assert params['indicator_text1_fg'] == 'on'

    def test_the_indicator_text_is_not_a_plain_string(self):
        """DirectCheckButton resets it, the glyphs are given by the indicatorGlyphs of the widget."""
        params = self._skin().get_style(UIElement(type_='check-button'))

        assert 'indicator_text' not in params

    def test_the_indicator_is_left_alone_without_content(self):
        skin = UISkin()
        skin.add_entry(
            make_entry(Selector('button', None, 'indicator', None), background_color='bg', font_size=_fixed(12))
        )

        params = skin.get_style(UIElement(type_='check-button'))

        assert 'indicatorGlyphs' not in params
        assert 'indicator_frameSize' not in params
        assert 'boxRelief' not in params


class TestSpinBoxStyle:
    """Tests for the buttons of a spin box, scaled to its font size."""

    def _skin(self, with_content=True):
        skin = UISkin()
        skin.add_entry(make_entry(Selector('spin-box', None, None, None), background_color='bg', font_size=_fixed(12)))
        for class_, content in (('inc-button', 'up'), ('dec-button', 'down')):
            skin.add_entry(
                make_entry(
                    Selector('button', None, class_, None),
                    background_color='button-bg',
                    text_color='button-fg',
                    width=_fixed(24),
                    height=_fixed(12),
                    font_size=_fixed(24),
                    content=content if with_content else None,
                )
            )
        return skin

    def test_the_buttons_are_glyphs_in_a_box_relative_to_the_font_size(self):
        params = self._skin().get_style(UIElement(type_='spin-box'))

        assert params['incButton_text'] == 'up'
        assert params['decButton_text'] == 'down'
        assert params['incButton_frameSize'] == (-1.0, 1.0, -0.5, 0.5)
        assert params['decButton_frameSize'] == (-1.0, 1.0, -0.5, 0.5)
        assert params['incButton_text_scale'] == 2
        assert params['incButton_relief'] == DGG.FLAT

    def test_the_glyph_of_a_button_has_a_color_for_each_state(self):
        params = self._skin().get_style(UIElement(type_='spin-box'))

        assert params['incButton_text0_fg'] == 'button-fg'
        assert params['incButton_frameColor'] == ['button-bg'] * 4

    def test_the_buttons_are_left_alone_without_content(self):
        params = self._skin(with_content=False).get_style(UIElement(type_='spin-box'))

        assert params['incButton_frameColor'] == ['button-bg'] * 4
        assert 'incButton_text' not in params
        assert 'incButton_frameSize' not in params
        assert 'incButton_text0_fg' not in params


TRACK = (0.1, 0.1, 0.1, 1)
THUMB = (0.5, 0.5, 0.5, 1)
THUMB_HOVER = (0.7, 0.7, 0.7, 1)
GLYPH = (0.9, 0.9, 0.9, 1)


def _scroll_bar_skin(radius=5, with_content=True):
    """A skin for a scroll bar with buttons with content."""
    skin = UISkin()
    skin.add_entry(
        make_entry(
            Selector('scroll-bar', None, None, None),
            background_color=TRACK,
            border_radius=_fixed(radius),
            font_size=_fixed(12),
        )
    )
    skin.add_entry(
        make_entry(
            Selector('button', None, 'thumb', None),
            background_color=THUMB,
            border_radius=_fixed(radius),
            font_size=_fixed(12),
        )
    )
    skin.add_entry(make_entry(Selector('button', 'hover', 'thumb', None), background_color=THUMB_HOVER))
    skin.add_entry(make_entry(Selector('scrolled-frame', None, None, None), width=_fixed(14), font_size=_fixed(12)))
    if with_content:
        for class_, orientation, content in (
            ('dec-button', 'vertical-scroll', 'up'),
            ('inc-button', 'vertical-scroll', 'down'),
            ('dec-button', 'horizontal-scroll', 'left'),
            ('inc-button', 'horizontal-scroll', 'right'),
        ):
            skin.add_entry(
                make_entry(
                    ParentSelector(Selector(None, None, orientation, None), Selector('button', None, class_, None)),
                    content=content,
                    text_color=GLYPH,
                    font_size=_fixed(16),
                )
            )
    return skin


class TestScrollBarStyle:
    def test_a_scroll_bar_without_radius_is_flat(self):
        params = _scroll_bar_skin(radius=0).get_style(UIElement(type_='scroll-bar'))

        assert params['relief'] == DGG.FLAT
        assert params['frameColor'] == TRACK
        assert params['thumb_relief'] == DGG.FLAT
        assert params['thumb_frameColor'] == [THUMB, THUMB, THUMB_HOVER, THUMB]
        assert 'frameTexture' not in params

    def test_a_rounded_scroll_bar_is_a_textured_frame(self):
        params = _scroll_bar_skin().get_style(UIElement(type_='scroll-bar'))

        assert params['relief'] == DGG.TEXTUREBORDER
        assert params['borderWidth'] == (5, 5)
        assert params['borderUvWidth'] == (0.5, 0.5)
        assert params['frameColor'] == (1, 1, 1, 1)

    def test_the_thumb_has_a_texture_for_each_of_its_states(self):
        params = _scroll_bar_skin().get_style(UIElement(type_='scroll-bar'))

        textures = params['thumb_frameTexture']
        assert len(textures) == 4
        # The ready, pressed and disabled states look the same, the hovered one does not
        assert textures[0] == textures[1] == textures[3]
        assert textures[2] != textures[0]
        assert params['thumb_relief'] == DGG.TEXTUREBORDER

    def test_the_buttons_are_glyphs_with_a_color_for_each_state(self):
        bar = UIElement(type_='scroll-bar', class_='vertical-scroll')

        params = _scroll_bar_skin().get_style(bar)

        assert params['incButton_text'] == 'down'
        assert params['decButton_text'] == 'up'
        assert params['incButton_text0_fg'] == GLYPH
        assert params['incButton_relief'] == DGG.FLAT

    def test_the_glyphs_of_the_buttons_follow_the_orientation(self):
        horizontal = UIElement(type_='scroll-bar', class_='horizontal-scroll')

        params = _scroll_bar_skin().get_style(horizontal)

        assert (params['decButton_text'], params['incButton_text']) == ('left', 'right')

    def test_a_flat_scroll_bar_is_beveled_when_its_thumb_has_a_border(self):
        skin = _scroll_bar_skin(radius=0)
        skin.add_entry(make_entry(Selector('button', None, 'thumb', None), border_width=_fixed(2)))

        params = skin.get_style(UIElement(type_='scroll-bar'))

        assert params['thumb_relief'] == DGG.RAISED
        assert params['thumb_borderWidth'] == (2, 2)
        assert params['thumb_frameColor'] == [THUMB, THUMB, THUMB_HOVER, THUMB]

    def test_a_rounded_thumb_ignores_its_border(self):
        skin = _scroll_bar_skin()
        skin.add_entry(make_entry(Selector('button', None, 'thumb', None), border_width=_fixed(2)))

        params = skin.get_style(UIElement(type_='scroll-bar'))

        assert params['thumb_relief'] == DGG.TEXTUREBORDER

    def test_the_buttons_with_a_glyph_are_beveled_when_they_have_a_border(self):
        skin = _scroll_bar_skin(radius=0)
        skin.add_entry(make_entry(Selector('button', None, 'inc-button', None), border_width=_fixed(2)))
        bar = UIElement(type_='scroll-bar', class_='vertical-scroll')

        params = skin.get_style(bar)

        assert params['incButton_relief'] == DGG.RAISED
        assert params['incButton_borderWidth'] == (2, 2)
        # The other button has no border
        assert params['decButton_relief'] == DGG.FLAT
        assert params['decButton_borderWidth'] == (0, 0)

    def test_the_buttons_are_left_alone_without_content(self):
        params = _scroll_bar_skin(with_content=False).get_style(UIElement(type_='scroll-bar'))

        assert 'incButton_text' not in params
        assert 'incButton_relief' not in params
        assert 'incButton_text0_fg' not in params


class TestScrolledFrameStyle:
    def test_the_width_of_the_scroll_bars_is_the_width_of_the_scrolled_frame(self):
        params = _scroll_bar_skin().get_style(UIElement(type_='scrolled-frame'))

        assert params['scrollBarWidth'] == 14

    def test_the_buttons_with_a_glyph_are_squares_as_wide_as_the_scroll_bar(self):
        params = _scroll_bar_skin().get_style(UIElement(type_='scrolled-frame'))

        for bar in ('horizontalScroll_', 'verticalScroll_'):
            for button in ('incButton', 'decButton'):
                assert params[f'{bar}{button}_frameSize'] == (-7, 7, -7, 7)

    def test_the_buttons_without_glyph_keep_their_size(self):
        params = _scroll_bar_skin(with_content=False).get_style(UIElement(type_='scrolled-frame'))

        assert not [key for key in params if key.endswith('Button_frameSize')]

    def test_each_scroll_bar_gets_the_glyphs_of_its_orientation(self):
        params = _scroll_bar_skin().get_style(UIElement(type_='scrolled-frame'))

        assert params['verticalScroll_decButton_text'] == 'up'
        assert params['horizontalScroll_decButton_text'] == 'left'

    def test_the_scroll_bars_are_prefixed_once(self):
        """The prefix of the scrolled frame must not leak into the one of its scroll bars."""
        params = _scroll_bar_skin().get_style(UIElement(type_='scrolled-frame'))

        assert 'scrollBarWidth' in params
        assert not [key for key in params if key.count('Scroll_') > 1]
        assert [key for key in params if key.startswith(('horizontalScroll_', 'verticalScroll_'))]
