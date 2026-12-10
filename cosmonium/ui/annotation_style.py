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

"""Style of the annotations drawn in the 3D scene."""

from __future__ import annotations

from typing import Dict, FrozenSet, NamedTuple, Optional, Tuple, Union

from panda3d.core import LColor

from .skin import UIElement, UISkin, UISkinEntry, normalize_classes, report_error

# Default values for properties that the annotations skin does not set.
UNSTYLED_COLOR = LColor(1, 1, 1, 1)
UNSTYLED_LINE_WIDTH = 1.0


class LineGlow(NamedTuple):
    """Glow around a line: brightness relative to the line, extent in pixels and how much it covers the scene."""

    intensity: float
    radius: float
    coverage: float

    @property
    def enabled(self) -> bool:
        return self.intensity > 0.0 and self.radius > 0.0


class AnnotationStyle:
    """
    Resolves the style of the annotations from an annotations skin.

    An annotations skin uses the same format as the UI, with the folliwing conventions:
    - The `class` of an element is the body class of the annotated object
    - The `id` is the name of the annotation when there is several of the same kind
    - the `state` is used for the temporary variants
    """

    def __init__(self, skin: Optional[UISkin] = None) -> None:
        self.skin = skin if skin is not None else UISkin()
        self._cache: Dict[Tuple, UISkinEntry] = {}

    def set_skin(self, skin: Optional[UISkin]) -> None:
        """
        Replace the annotations skin.

        Args:
            skin: The new annotations skin, or None for an empty one
        """
        self.skin = skin if skin is not None else UISkin()
        self._cache.clear()

    def get(
        self,
        type_: str,
        class_: Union[None, str, FrozenSet[str]] = None,
        id_: Optional[str] = None,
        state: Optional[str] = None,
        parent: Optional[UIElement] = None,
    ) -> UISkinEntry:
        """
        Resolve the style of an annotation.

        Args:
            type_: Type of the annotation
            class_: Class of the annotation, usually the body class of the annotated object
            id_: Id of the annotation
            state: State of the annotation
            parent: Element the annotation inherits its unset properties from

        Returns:
            The resolved style
        """
        parent_key = (parent.type_, parent.class_, parent.id_) if parent is not None else None
        key = (type_, normalize_classes(class_), id_, state, parent_key)
        style = self._cache.get(key)
        if style is None:
            element = UIElement(type_=type_, class_=class_, id_=id_, parent=parent)
            style = self.skin.get(element, state)
            self._cache[key] = style
        return style

    def get_element(
        self, type_: str, class_: Union[None, str, FrozenSet[str]] = None, id_: Optional[str] = None
    ) -> UIElement:
        """
        Build the element of an annotation, to be used as the parent of another annotation.

        Args:
            type_: Type of the annotation
            class_: Class of the annotation
            id_: Id of the annotation

        Returns:
            The element
        """
        return UIElement(type_=type_, class_=class_, id_=id_)

    def get_line_color(
        self,
        type_: str,
        class_: Union[None, str, FrozenSet[str]] = None,
        id_: Optional[str] = None,
        state: Optional[str] = None,
        parent: Optional[UIElement] = None,
    ) -> LColor:
        """The `line-color` of an annotation."""
        color = self.get(type_, class_, id_, state, parent).line_color
        if color is None:
            report_error(f"No line-color for annotation '{type_}'", f"class={class_!r} id={id_!r} state={state!r}")
            return UNSTYLED_COLOR
        return color

    def _get_number(self, name, fallback, type_, class_, id_, state) -> float:
        value = getattr(self.get(type_, class_, id_, state), name)
        if value is None:
            report_error(
                f"No {name.replace('_', '-')} for annotation '{type_}'", f"class={class_!r} id={id_!r} state={state!r}"
            )
            return fallback
        return value

    def get_line_width(
        self,
        type_: str,
        class_: Union[None, str, FrozenSet[str]] = None,
        id_: Optional[str] = None,
        state: Optional[str] = None,
    ) -> float:
        """The `line-width` of an annotation, in pixels."""
        return self._get_number('line_width', UNSTYLED_LINE_WIDTH, type_, class_, id_, state)

    def get_glow(
        self,
        type_: str,
        class_: Union[None, str, FrozenSet[str]] = None,
        id_: Optional[str] = None,
        state: Optional[str] = None,
    ) -> LineGlow:
        """The optional glow around the lines of an annotation.
        Combine the following properties: `glow-intensity`, `glow-radius`, `glow-coverage`."""
        style = self.get(type_, class_, id_, state)
        return LineGlow(
            intensity=style.glow_intensity or 0.0,
            radius=style.glow_radius or 0.0,
            coverage=style.glow_coverage if style.glow_coverage is not None else 1.0,
        )

    def get_text_color(
        self,
        type_: str,
        class_: Union[None, str, FrozenSet[str]] = None,
        id_: Optional[str] = None,
        state: Optional[str] = None,
    ) -> LColor:
        """The `text-color` of an annotation."""
        color = self.get(type_, class_, id_, state).text_color
        if color is None:
            report_error(f"No text-color for annotation '{type_}'", f"class={class_!r} id={id_!r} state={state!r}")
            return UNSTYLED_COLOR
        return color

    def get_font(self, type_: str, class_: Union[None, str, FrozenSet[str]] = None, id_: Optional[str] = None):
        """The font of an annotation, or None to use the default font of the text."""
        style = self.get(type_, class_, id_)
        if style.font_family is None:
            return None
        return style.load_font()

    def get_font_size(
        self, type_: str, class_: Union[None, str, FrozenSet[str]] = None, id_: Optional[str] = None
    ) -> float:
        """The `font-size` of an annotation, in pixels, scaled by the global UI scale factor."""
        return self.get(type_, class_, id_).resolved_font_size(UIElement(type_=type_), self.skin)
