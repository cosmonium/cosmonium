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


"""Pydantic models for UI configuration validation."""

from __future__ import annotations

from typing import Annotated, Any, Dict, List, Literal, Optional, Union

from pydantic import ConfigDict, Field, model_validator

from ...parsers.schemas.base import ConfigBase

# ============================================================================
# Type Aliases
# ============================================================================

# Global position of a dock or HUD widget on the screen, relative to the screen edges
AnchorLiteral = Literal['top', 'bottom', 'left', 'right', 'top-left', 'top-right', 'bottom-left', 'bottom-right']
CornerLiteral = Literal['top-left', 'top-right', 'bottom-left', 'bottom-right']

# Orientation of a layout or dock widget
OrientationLiteral = Literal['horizontal', 'vertical']

# Text alignment inside a widget
TextAlignLiteral = Literal['left', 'center', 'right']

# Alignment of a widget inside the cell it occupies in the layout
# 'stretch' means the widget will be stretched to fill the cell in that direction
# The other values place the widget without stretching.
AlignLiteral = Literal['start', 'end', 'center', 'stretch', 'top', 'bottom']
JustifyLiteral = Literal['start', 'end', 'center', 'stretch', 'left', 'right']

# Length: a number of pixels, or a string with a unit ("12px", "0.5em", "1.5rem")
LengthValue = Union[float, str]


# ============================================================================
# Widget Configuration Models
# ============================================================================


class StyleableConfig(ConfigBase):
    """Base class for UI configuration models that can be targeted by a skin selector.

    Adds the CSS-like `class` and `id` fields used for skin targeting.
    """

    model_config = ConfigDict(extra='forbid')

    class_: Optional[Union[str, List[str]]] = Field(
        None, alias='class', description="Extra CSS-like class name(s) for skin targeting"
    )
    id: Optional[str] = Field(None, description="Element ID for skin targeting")


class WidgetLayoutConfig(StyleableConfig):
    """Base class for the configuration of a widget placed in a layout.

    Adds the CSS-like properties describing how the widget is placed in the cell it occupies in
    the layout These properties are used to override skin configuration.
    """

    align: Optional[AlignLiteral] = Field(None, description="Vertical alignment of the widget in its cell")
    justify: Optional[JustifyLiteral] = Field(None, description="Horizontal alignment of the widget in its cell")
    margin: Optional[LengthValue] = Field(None, description="Space reserved around the widget")
    grow: Optional[float] = Field(
        None, ge=0, description="Share of the leftover space of the layout claimed by this widget"
    )


class ContainerLayoutConfig(StyleableConfig):
    """Base class for the configuration of a layout widget.

    Adds the CSS-like properties describing the inside of the container.
    These properties are used to override skin configuration.
    """

    padding: Optional[LengthValue] = Field(
        None, description="Space between the border of the container and its content"
    )
    gap: Optional[LengthValue] = Field(None, description="Space between the children of the container")


class ButtonWidgetConfig(WidgetLayoutConfig):
    """Configuration for button dock widgets."""

    type: Literal['button'] = Field(description="Widget type identifier")
    text: Optional[str] = Field(None, description="Button label text")
    code: Optional[str] = Field(None, pattern=r'^[0-9a-fA-F]+$', description="Unicode hex code for icon")
    code_checked: Optional[str] = Field(
        None,
        pattern=r'^[0-9a-fA-F]+$',
        description="Unicode hex code for icon when the button is in 'checked' state",
    )
    text_checked: Optional[str] = Field(None, description="Label shown when the button is in 'checked' state")
    event: Optional[str] = Field(None, description="Event name to send when clicked")
    menu: Optional[str] = Field(
        None, description="Name of a popup menu to open when clicked (mutually exclusive with 'event')"
    )
    context_menu: Optional[str] = Field(
        None,
        description=(
            "Name of a popup menu to open when right-clicked, to reach the options related to the action of the button"
        ),
    )
    rescale: Optional[bool] = Field(False, description="Auto-resize button to fit content")
    tooltip: Optional[str] = Field(None, description="Tooltip text")
    checked: Optional[str] = Field(
        None,
        description=(
            "Python expression evaluated every frame to determine if the button is in the 'checked' state or not"
        ),
    )
    enabled: Optional[str] = Field(
        None,
        description="Python expression evaluated every frame to determine if the button is enabled or disabled",
    )

    @model_validator(mode='after')
    def validate_text_or_code(self):
        """Button must have either text or code, but not both."""
        if self.text is None and self.code is None:
            raise ValueError("Button must have either 'text' or 'code' field")
        if self.text is not None and self.code is not None:
            raise ValueError("Button cannot have both 'text' and 'code' fields")
        return self

    @model_validator(mode='after')
    def validate_event_or_menu(self):
        """A button cannot both send an event and open a menu."""
        if self.event is not None and self.menu is not None:
            raise ValueError("Button cannot have both 'event' and 'menu' fields")
        return self

    @model_validator(mode='after')
    def validate_context_menu_without_menu(self):
        """A button that already opens a menu when clicked has no use for a second one."""
        if self.context_menu is not None and self.menu is not None:
            raise ValueError("Button cannot have both 'menu' and 'context_menu' fields")
        return self

    @model_validator(mode='after')
    def validate_checked_variants(self):
        """'code_checked' and 'text_checked' require 'checked' condition, and must match
        the field ('code' or 'text') the button actually uses."""
        if self.checked is None:
            if self.code_checked is not None:
                raise ValueError("Button 'code_checked' require 'checked' to also be set")
            if self.text_checked is not None:
                raise ValueError("Button 'text_checked' require 'checked' to also be set")
            return self
        if self.code_checked is not None and self.code is None:
            raise ValueError("Button 'code_checked' requires 'code' to also be set")
        if self.text_checked is not None and self.text is None:
            raise ValueError("Button 'text_checked' requires 'text' to also be set")
        return self


class OptionMenuWidgetConfig(WidgetLayoutConfig):
    """Configuration for option-menu dock widgets."""

    type: Literal['option-menu'] = Field(description="Widget type identifier")
    items: List[str] = Field(min_length=1, description="Selectable option labels")
    event: str = Field(description="Event name to send, with the selected label as argument, on selection")
    selected: Optional[str] = Field(None, description="Python expression evaluating to the initially selected item")
    enabled: Optional[str] = Field(
        None,
        description="Python expression evaluated every frame to determine if the option menu is enabled or disabled",
    )
    tooltip: Optional[str] = Field(None, description="Tooltip text")


class TextWidgetConfig(WidgetLayoutConfig):
    """Configuration for text dock widgets."""

    type: Literal['text'] = Field(description="Widget type identifier")
    text: str = Field(description="Template text to display")
    text_align: Optional[TextAlignLiteral] = Field(
        None, description="Alignment of the text inside the widget (left/center/right)"
    )


class SearchWidgetConfig(WidgetLayoutConfig):
    """Configuration for quick-search dock widgets."""

    type: Literal['search'] = Field(description="Widget type identifier")
    placeholder: Optional[str] = Field(None, description="Placeholder text shown in the empty entry")
    width: Optional[float] = Field(12, ge=1, description="Entry width, in characters")
    max_results: Optional[int] = Field(8, ge=1, description="Maximum number of suggestions shown in the dropdown")


class SpacerWidgetConfig(WidgetLayoutConfig):
    """Configuration for spacer dock widgets."""

    type: Literal['spacer'] = Field(description="Widget type identifier")
    size: Optional[List[LengthValue]] = Field(
        None, min_length=2, max_length=2, description="[width, height], as CSS lengths, overriding the skin"
    )


class LayoutWidgetConfig(WidgetLayoutConfig, ContainerLayoutConfig):
    """Configuration for layout dock widgets."""

    type: Literal['layout'] = Field(description="Widget type identifier")
    orientation: OrientationLiteral = Field('horizontal', description="Layout orientation")
    widgets: List['WidgetConfig'] = Field(default_factory=list, description="Child widgets")


# Union type for all widget configs
WidgetConfig = Union[
    ButtonWidgetConfig,
    TextWidgetConfig,
    SpacerWidgetConfig,
    LayoutWidgetConfig,
    OptionMenuWidgetConfig,
    SearchWidgetConfig,
]

LayoutWidgetConfig.model_rebuild()  # Rebuild to resolve forward reference


# ============================================================================
# Component Configuration Models
# ============================================================================


class DockConfig(ContainerLayoutConfig):
    """Configuration for dock widgets."""

    orientation: OrientationLiteral = Field('horizontal', description="Dock orientation")
    anchor: AnchorLiteral = Field('bottom', description="Screen location for the dock")
    widgets: List[WidgetConfig] = Field(default_factory=list, description="Widgets in the dock")


class HUDEntryConfig(ConfigBase):
    """Configuration for a HUD text entry."""

    model_config = ConfigDict(extra='forbid')

    condition: Optional[str] = Field(None, description="Python expression for visibility condition")
    title: Optional[str] = Field(None, description="Entry title")
    text: Optional[str] = Field(None, description="Template text to display")
    entries: Optional[List['HUDEntryConfig']] = Field(None, description="Nested entries")

    @model_validator(mode='after')
    def validate_text_or_entries(self):
        """Entry must have either text or entries, but not both."""
        if self.text is None and self.entries is None:
            raise ValueError("HUD entry must have either 'text' or 'entries' field")
        if self.text is not None and self.entries is not None:
            raise ValueError("HUD entry cannot have both 'text' and 'entries' fields")
        return self


HUDEntryConfig.model_rebuild()  # Rebuild to resolve forward reference


class HUDWidgetConfig(StyleableConfig):
    """Configuration for HUD widgets."""

    anchor: CornerLiteral = Field(description="Screen anchor position")
    size: int = Field(5, ge=1, description="Maximum number of lines to display")
    entries: List[HUDEntryConfig] = Field(default_factory=list, description="HUD entries to display")
    type: Optional[str] = Field(None, description="Type of HUD widget")


class UIDocksConfig(ConfigBase):
    """Configuration for dock file."""

    dock: List[DockConfig] = Field(default_factory=list)


class UIHudsConfig(ConfigBase):
    """Configuration for hud file."""

    hud: List[HUDWidgetConfig] = Field(default_factory=list)


# ============================================================================
# Menu Configuration Models
# ============================================================================


class MenuEntryConfig(ConfigBase):
    """Configuration for a menu entry."""

    model_config = ConfigDict(extra='forbid')

    title: Optional[str] = Field(None, description="Menu entry title (only if sub entries)")
    event: Optional[Union[str, Literal[0]]] = Field(None, description="Event to send when activated (0 to deactivate)")
    menu: Optional[str] = Field(None, description="Named submenu reference")
    entries: Optional[List[Union['MenuEntryConfig', None]]] = Field(
        None, description="Inline submenu entries (None for separator)"
    )
    checked: Optional[str] = Field(
        None,
        description="Optional python expression;if set, an entry is checked when the expression evaluates to true",
    )
    enabled: Optional[str] = Field(None, description="Python expression for enabled condition")
    visible: Optional[str] = Field(None, description="Python expression for visibility condition")

    @model_validator(mode='after')
    def validate_text_or_entries(self):
        """Entry with entries must have a title and no event nor checked."""
        if self.menu is not None and self.entries is not None:
            raise ValueError("Menu entry cannot have both 'menu' and 'entries' fields")
        if self.entries is not None or self.menu is not None:
            if self.title is None:
                raise ValueError("Menu entry with sub entries must have a 'title' field")
            if self.event is not None:
                raise ValueError("Menu entry with sub entries can not have an 'event' field")
            if self.checked is not None:
                raise ValueError("Menu entry with sub entries can not have a 'checked' field")
        return self


MenuEntryConfig.model_rebuild()  # Rebuild to resolve forward reference


class MenusConfigModel(ConfigBase):
    """Configuration for the named menus."""

    model_config = ConfigDict(extra='forbid')

    menus: Dict[str, List[Union[MenuEntryConfig, None]]] = Field(default_factory=dict, description="Named menus")


class ShortcutKeyConfig(ConfigBase):
    """A single key combination bound to a shortcut, with its own arguments."""

    model_config = ConfigDict(extra='forbid')

    key: str = Field(description="Key combination")
    args: List[Any] = Field(default_factory=list, description="Arguments sent with the event for this key")


class ShortcutConfig(ConfigBase):
    """Configuration for a keyboard shortcut.

    A shortcut binds one or more keys to an event. All keys share the same
    `args` unless a key overrides them with its own.
    """

    model_config = ConfigDict(extra='forbid')

    event: str = Field(description="Event name to trigger")
    description: Optional[str] = Field(
        None,
        description="Human readable description of the action, shown in the control help. Defaults to the "
        "event's description in code; set this to override it for this shortcut",
    )
    keys: List[Union[str, ShortcutKeyConfig]] = Field(
        min_length=1, description="Key combination, or list of key combinations, bound to this shortcut"
    )
    args: List[Any] = Field(
        default_factory=list, description="Arguments sent with the event, unless overridden per-key"
    )
    link: Optional[str] = Field(
        None,
        description="Identifier used to merge this shortcut with other related ones into a single entry "
        "in the generated control help",
    )

    @model_validator(mode='before')
    @classmethod
    def _wrap_single_key(cls, data):
        # Convert a single key string into a valid data structure with a list of keys.
        if isinstance(data, dict) and isinstance(data.get('keys'), (str, dict)):
            data = {**data, 'keys': [data['keys']]}
        return data


class ShortcutCategoryConfig(ConfigBase):
    """A named group of shortcuts, used to organize the control help document."""

    model_config = ConfigDict(extra='forbid')

    category: str = Field(description="Category name, used to group shortcuts in the control help")
    shortcuts: List[ShortcutConfig] = Field(default_factory=list)


# ============================================================================
# Skin Configuration Models
# ============================================================================


class SkinSelectorConfig(ConfigBase):
    """Configuration for a skin selector."""

    model_config = ConfigDict(extra='forbid')

    element: Optional[str] = Field(None, description="Element type (e.g., 'button', 'label')")
    state: Optional[Union[str, List[str]]] = Field(
        None,
        description=(
            "Element state (e.g., 'hover', 'active') as a CSS-like pseudo-class, or as a list of pseudo-classes "
            "all required to be active at once."
        ),
    )
    class_: Optional[Union[str, List[str]]] = Field(
        None, alias='class', description="CSS-like class name, or list of class names all required to match"
    )
    id: Optional[str] = Field(None, description="Element ID")
    parent: Optional['SkinSelectorConfig'] = Field(None, description="Parent selector for nesting")


SkinSelectorConfig.model_rebuild()  # Rebuild to resolve forward reference


class SkinEntryConfig(ConfigBase):
    """Configuration for a skin style entry."""

    model_config = ConfigDict(extra='forbid')

    element: Optional[str] = Field(None, description="Element type")
    state: Optional[Union[str, List[str]]] = Field(
        None,
        description=(
            "Element state (e.g., 'hover', 'active') as a CSS-like pseudo-class, or as a list of pseudo-classes "
            "all required to be active at once."
        ),
    )
    class_: Optional[Union[str, List[str]]] = Field(
        None, alias='class', description="CSS class, or list of class names all required to match"
    )
    id: Optional[str] = Field(None, description="Element ID")
    parent: Optional[SkinSelectorConfig] = Field(None, description="Parent selector")

    # Style properties
    background_color: Optional[Union[str, List[float]]] = Field(
        None, description="Background color (hex string or RGB list)"
    )
    text_color: Optional[Union[str, List[float]]] = Field(None, description="Text color (hex string or RGB list)")
    border_color: Optional[Union[str, List[float]]] = Field(None, description="Border color (hex string or RGB list)")
    line_color: Optional[Union[str, List[float]]] = Field(
        None, description="Color of the lines and shapes drawn in the 3D scene (hex string or RGB list)"
    )
    line_width: Optional[float] = Field(
        None, description="Width in pixels of the lines drawn in the 3D scene, not scaled by the UI scale"
    )
    glow_intensity: Optional[float] = Field(
        None, description="Brightness of the glow at the center of the lines of the 3D scene, relative to the line"
    )
    glow_radius: Optional[float] = Field(
        None, description="Extent in pixels of the glow beyond the lines of the 3D scene, no glow if 0"
    )
    glow_coverage: Optional[float] = Field(
        None,
        description=(
            "How much the glow hides the objects behind the lines of the 3D scene, from 0 (the glow is added to them) "
            "to 1 (the glow covers them)"
        ),
    )
    border_radius: Optional[Union[float, str]] = Field(None, description="Border radius (CSS value)")
    border_width: Optional[Union[float, str]] = Field(None, description="Border width (CSS value)")
    font_family: Optional[str] = Field(None, description="Font family name")
    font_size: Optional[Union[float, str]] = Field(None, description="Font size (numeric or CSS string)")
    font_style: Optional[str] = Field(None, description="Font style (e.g., 'italic')")
    font_weight: Optional[str] = Field(None, description="Font weight (e.g., 'bold')")
    text_align: Optional[TextAlignLiteral] = Field(None, description="Alignment of the text inside the element")
    text_shadow: Optional[Union[str, List[float]]] = Field(
        None, description="Color of the shadow drawn behind on-screen texts (hex string or RGB list)"
    )
    align: Optional[AlignLiteral] = Field(None, description="Vertical alignment of the element in its cell")
    justify: Optional[JustifyLiteral] = Field(None, description="Horizontal alignment of the element in its cell")
    margin: Optional[Union[LengthValue, List[LengthValue]]] = Field(
        None, description="Space reserved around the element"
    )
    padding: Optional[Union[LengthValue, List[LengthValue]]] = Field(
        None, description="Space between the border of the element and its content"
    )
    gap: Optional[Union[LengthValue, List[LengthValue]]] = Field(
        None,
        description="Space between the children of the element, only applicable to layout elements and tab bars",
    )
    width: Optional[LengthValue] = Field(None, description="Element width (CSS value)")
    height: Optional[LengthValue] = Field(None, description="Element height (CSS value)")
    content: Optional[str] = Field(
        None, description=("Text or icon glyph drawn by the element, like the CSS `content` property")
    )


class SkinRootConfig(ConfigBase):
    """Configuration for the CSS-like `root` pseudo-element.

    A skin entry targeting the `root` pseudo-element configures root-level skin
    properties instead of styling a widget`.
    """

    model_config = ConfigDict(extra='forbid')

    element: Literal['root'] = Field(description="Must be 'root' to target the root pseudo-element")
    font_size: Optional[Union[float, str]] = Field(None, description="Root font size (plain number or px value)")


class SkinVariablesConfig(ConfigBase):
    """Configuration for a `variables:` block, declaring skin variables shared across entries."""

    model_config = ConfigDict(extra='forbid')

    variables: Dict[str, Any] = Field(description="Named variables, referenced elsewhere via var(name)")


# An item in a skin file is a variables declaration, a `root` directive, or a regular styling entry;
# tried in that order (left to right) since a root-only entry `{element: root, font-size: ...}`
# would also satisfy SkinEntryConfig's (all-optional) fields.
SkinFileEntryConfig = Annotated[
    Union[SkinVariablesConfig, SkinRootConfig, SkinEntryConfig], Field(union_mode='left_to_right')
]


class SkinVariantConfig(ConfigBase):
    """
    Configuration for a skin variant file.

    A variant is a lightweight skin: it only overrides a subset of the base skin's `variables`.
    It allows a UI configuration to offer several color themes without duplicating the whole skin.
    """

    model_config = ConfigDict(extra='forbid')

    label: Optional[str] = Field(None, description="Variant description")
    variables: Dict[str, Any] = Field(
        default_factory=dict, description="Variable overrides, merged on top of the base skin"
    )


class UISkinConfig(ConfigBase):
    """Configuration for a skin style."""

    entries: List[SkinEntryConfig] = Field(default_factory=list)


class TipConfig(ConfigBase):
    """Configuration for a single first-run tip."""

    model_config = ConfigDict(extra='forbid')

    title: str = Field(description="Short heading for the tip")
    text: str = Field(description="Body of the tip, shown as plain, word-wrapped text")


# ============================================================================
# Main UI Configuration Model
# ============================================================================


class UIConfigModel(ConfigBase):
    """Main UI configuration file model."""

    model_config = ConfigDict(extra='forbid')

    skin: Optional[str] = Field(None, description="Path to skin YAML file")
    skin_variants: Optional[Dict[str, str]] = Field(
        None,
        description="Mapping of variant id to path of a skin variant YAML file",
    )
    default_skin_variant: Optional[str] = Field(
        None, description="Id (from skin_variants) of the variant applied by default"
    )
    annotations: Optional[str] = Field(
        None,
        description="Path to the skin YAML file dedicated to annotations",
    )
    shortcuts: Optional[str] = Field(None, description="Path to shortcuts YAML file")
    nav: Optional[Dict[str, str]] = Field(
        None,
        description="Mapping of navigation mode id to path of the YAML file with the key bindings of the mode",
    )
    camera: Optional[Dict[str, str]] = Field(
        None,
        description="Path to the YAML file with the key bindings of the given controller",
    )
    menus: Optional[str] = Field(
        None,
        description="Path to a YAML file with the menus definitions",
    )
    menubar: Optional[str] = Field(None, description="Name of the named menu to use as the menubar")
    popup: Optional[str] = Field(None, description="Name of the named menu to use as the popup menu")
    dock: Optional[str] = Field(None, description="Path to dock YAML file")
    hud: Optional[str] = Field(None, description="Path to HUD YAML file")
    tips: Optional[str] = Field(None, description="Path to a YAML file with the first-run tips")
    locale: Optional[str] = Field(None, description="Path to locale directory")
