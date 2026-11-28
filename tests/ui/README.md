# User Interface Unit Tests

This directory contains unit tests covering functionalities related to the user interface of Cosmonium.

## Test Coverage


### 1. Core Tests (`core`)

This directory contains unit tests covering functionalities related to the core module.

- **core/test_skin.py**: Unit tests for CSS-like skin/selector module.


### 2. Dock Tests (`dock`)

This directory contains unit tests covering functionalities related to the dock module.

- **dock/test_layouts.py**: Unit tests for the dock layouts, their sizing and their box model.


### 3. Widgets Tests (`widgets`)

This directory contains unit tests covering the widgets decorated by the skin (borders, rounded corners and icon font glyphs).

- **widgets/test_button.py**: Unit tests for the button styled by its skin: decoration, icon glyphs, skin state and label changes.
- **widgets/test_decorated_frame.py**: Unit tests for the border, rounded corners and padding of the DirectGUI widgets.
- **widgets/test_glyph_widgets.py**: Unit tests for the glyph helpers (centering, hover color).
- **widgets/test_option_menu.py**: Unit tests for the option menu: rounded button, drop-down list kept inside the screen and highlight.
- **widgets/test_rounded_geom.py**: Unit tests for the rounded rectangles drawn behind the widgets.
- **widgets/test_scrolled_frame.py**: Unit tests for the scrolled frame, whose scroll bars are rounded and have glyph buttons.
- **widgets/test_slider.py**: Unit tests for the slider: track, fill and thumb, and how they follow a layout.


### 4. Loaders Tests (`loaders`)

This directory contains unit tests covering functionalities related to the loaders module.

- **loaders/test_parsers.py**: Unit tests for parser classes.
- **loaders/test_integration.py**:  Integration tests for UI configuration loaders.


### 5. Markdown Tests (`markdown`)

This directory contains unit tests covering functionalities related to the markdown rendering module.
