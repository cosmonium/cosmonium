#!/usr/bin/env python3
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

"""
Demo of the widgets of the user int²erface, drawn with the skin of the given UI configuration.

This demo shows the sliders, spin boxes, check boxes, option menus, entries, scroll bars and tabbed frames.

It can be launched as an interactive demo, or take an screenshot of the widgets drawn with
the skin of the given UI configuration.
"""

import argparse
import os
import sys

from panda3d.core import TextNode, loadPrcFileData

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
# Add the parent directory to be able to load Cosmonium modules
sys.path.insert(0, ROOT)
# Add tha path of the C++ modules of Cosmonium (not needed but avoid warnings)
sys.path.insert(1, os.path.join(ROOT, 'lib'))
# Add tha path of the third-party modules
sys.path.insert(1, os.path.join(ROOT, 'third-party'))


DEFAULT_SKIN = os.path.join(ROOT, 'config', 'ui', 'default', 'skin.yaml')
# Size of the demo, before the scale of the UI is applied
WIDTH = 720
HEIGHT = 600


def parse_arguments():
    parser = argparse.ArgumentParser(description="Show the ui widgets of a skin.")
    parser.add_argument('--skin', default=DEFAULT_SKIN, help="skin file to use")
    parser.add_argument('--variant', help="variant file of the skin, to override its variables")
    parser.add_argument('--ui-scale', type=float, default=1.0, help="scale of the UI")
    parser.add_argument('--screenshot', metavar='FILE', help="save the demo to an image and exit")
    parser.add_argument('--open-menu', action='store_true', help="show the option menu opened")
    return parser.parse_args()


def start_panda(arguments):
    """Create the application, offscreen when only a screenshot is needed."""
    width, height = int(WIDTH * arguments.ui_scale), int(HEIGHT * arguments.ui_scale)
    config = [f'win-size {width} {height}', 'audio-library-name null', 'window-title Cosmonium UI widgets']
    if arguments.screenshot:
        config.append('window-type offscreen')
    loadPrcFileData('', '\n'.join(config))
    from direct.showbase.ShowBase import ShowBase

    base = ShowBase()
    return base


def load_skin(arguments):
    from cosmonium import settings
    from cosmonium.fonts import fontsManager
    from cosmonium.parsers.validator import ConfigValidator
    from cosmonium.ui.loaders.init import init_widget_loaders
    from cosmonium.ui.loaders.skin import SkinLoader

    settings.ui_scale = arguments.ui_scale
    fonts = os.path.join(ROOT, 'fonts')
    for name in sorted(os.listdir(fonts)):
        fontsManager.register_fonts(os.path.join(fonts, name))
    init_widget_loaders()
    return SkinLoader(None, ConfigValidator()).load(arguments.skin, arguments.variant)


class Demo:
    """Lay out one of each widget in rows, as the parameter editors do."""

    def __init__(self, base, skin, scale):
        from cosmonium.ui.skin import UIElement

        self.base = base
        self.skin = skin
        self.scale = scale
        self.tabbed_frame = UIElement('tabbed-frame', class_='editor')
        # The widgets of the editors are on the page of a tabbed frame
        self.parent = UIElement('frame', class_='editor-canvas', parent=self.tabbed_frame)
        self.row = 0
        self.option_menu = None
        self.create_background()

    def create_background(self):
        from direct.gui.DirectFrame import DirectFrame

        from cosmonium.ui.skin import UIElement

        # The editors are drawn on the background of their window, their pages may be transparent, and the
        # windows are translucent over the simulation
        self.base.set_background_color(0, 0, 0, 1)
        window = self.skin.get(UIElement('borders', class_='border'))
        DirectFrame(
            parent=self.base.pixel2d,
            frameSize=(0, WIDTH * self.scale, -HEIGHT * self.scale, 0),
            frameColor=window.background_color,
        )
        DirectFrame(
            parent=self.base.pixel2d,
            frameSize=(0, WIDTH * self.scale, -HEIGHT * self.scale, 0),
            **self.skin.get_style(self.parent),
        )

    def next_row(self, label, height=32):
        """Add the label of a new row and return the position of its widget, in pixels."""
        from direct.gui.DirectLabel import DirectLabel

        from cosmonium.ui.skin import UIElement

        y = self.row + height / 2
        self.row += height
        style = self.skin.get_style(UIElement('label', class_='editor-entry-label', parent=self.parent))
        DirectLabel(
            parent=self.base.pixel2d,
            text=label,
            text_align=TextNode.A_left,
            pos=(24 * self.scale, 0, -(y + 4) * self.scale),
            **style,
        )
        return y

    def element(self, element_type, **kw):
        from cosmonium.ui.skin import UIElement

        return UIElement(element_type, parent=self.parent, **kw)

    def style(self, element_type, **kw):
        return self.skin.get_style(self.element(element_type, **kw))

    def add_slider(self, label, value):
        from cosmonium.ui.widgets.slider import SkinnedSlider

        y = self.next_row(label)
        style = self.style('slider')
        # A slider is centered on its position
        length = style['frameSize'][1] - style['frameSize'][0]
        SkinnedSlider(
            parent=self.base.pixel2d,
            pos=(160 * self.scale + length / 2, 0, -y * self.scale),
            value=value,
            range=(0, 1),
            **style,
        )

    def add_spin_box(self, label, value):
        from cosmonium.ui.widgets.decorated_frame import decorate_widget
        from cosmonium.ui.widgets.spin_box import SkinnedSpinBox

        y = self.next_row(label)
        spin_box = SkinnedSpinBox(
            parent=self.base.pixel2d,
            pos=(160 * self.scale, 0, -(y + 4) * self.scale),
            value=value,
            valueType=float,
            textFormat='{}',
            minValue=0,
            maxValue=10,
            stepSize=0.5,
            valueEntry_width=10,
            valueEntry_text_align=TextNode.A_left,
            **self.style('spin-box'),
        )
        decorate_widget(spin_box, self.element('spin-box'), self.skin)

    def add_check_button(self, label, checked):
        from cosmonium.ui.widgets.check_button import SkinnedCheckButton
        from cosmonium.ui.widgets.decorated_frame import decorate_check_button

        y = self.next_row(label, height=28)
        button = SkinnedCheckButton(
            parent=self.base.pixel2d,
            pos=(170 * self.scale, 0, -(y + 4) * self.scale),
            text_align=TextNode.A_left,
            boxPlacement='left',
            indicator_text='A',
            indicator_text_pos=(0, 4),
            indicator_borderWidth=(2, 2),
            pressEffect=False,
            **self.style('check-button'),
        )
        button['indicatorValue'] = checked
        decorate_check_button(button, self.element('check-button'), self.skin)

    def add_option_menu(self, label, items):
        from cosmonium.ui.widgets.option_menu import SkinnedOptionMenu

        y = self.next_row(label)
        style = self.style('option-menu')
        style.setdefault('text_align', TextNode.A_left)
        style.setdefault('item_text_align', TextNode.A_left)
        self.option_menu = SkinnedOptionMenu(
            parent=self.base.pixel2d,
            pos=(160 * self.scale, 0, -(y + 4) * self.scale),
            items=items,
            initialitem=0,
            textMayChange=True,
            **style,
        )

    def add_entry(self, label, text):
        from direct.gui.DirectEntry import DirectEntry

        from cosmonium.ui.widgets.decorated_frame import ENTRY_STATES, decorate_widget

        y = self.next_row(label)
        entry = DirectEntry(
            parent=self.base.pixel2d,
            pos=(160 * self.scale, 0, -(y + 4) * self.scale),
            initialText=text,
            numLines=1,
            width=10,
            text_align=TextNode.A_left,
            **self.style('entry'),
        )
        decorate_widget(entry, self.element('entry'), self.skin, ENTRY_STATES)

    def add_buttons(self, label, texts):
        from cosmonium.ui.widgets.button import SkinnedButton

        y = self.next_row(label)
        x = 160
        for text in texts:
            SkinnedButton(
                self.base.pixel2d,
                element=self.element('button', class_='ok-button'),
                skin=self.skin,
                pos=(x * self.scale, 0, -(y + 4) * self.scale),
                text=text,
                text_align=TextNode.A_left,
            )
            x += 90

    def add_scroll_bars(self):
        from direct.gui.DirectLabel import DirectLabel

        from cosmonium.ui.widgets.scrolled_frame import SkinnedScrolledFrame

        y = self.next_row("Scroll bars", height=100)
        frame = SkinnedScrolledFrame(
            parent=self.base.pixel2d,
            pos=(160 * self.scale, 0, -(y - 40) * self.scale),
            frameSize=(0, 360 * self.scale, -90 * self.scale, 0),
            canvasSize=(0, 720 * self.scale, -240 * self.scale, 0),
            **self.style('scrolled-frame', class_='demo'),
        )
        label = DirectLabel(
            parent=frame.getCanvas(),
            text="A canvas bigger than the frame",
            text_align=TextNode.A_left,
            pos=(12 * self.scale, 0, -30 * self.scale),
            **self.skin.get_style(self.element('label')),
        )
        label['frameColor'] = (0, 0, 0, 0)

    def add_tabbed_frame(self, pages):
        from direct.gui.DirectFrame import DirectFrame
        from direct.gui.DirectLabel import DirectLabel

        from cosmonium.ui.widgets.tabbed_frame import SkinnedTabbedFrame

        y = self.next_row("Tabbed frame", height=120)
        width, height = 360 * self.scale, 60 * self.scale
        tabbed_frame = SkinnedTabbedFrame(
            parent=self.base.pixel2d,
            element=self.tabbed_frame,
            skin=self.skin,
            frameSize=(0, width, -height, 0),
        )
        for name in pages:
            page = DirectFrame(frameSize=(0, width, -height, 0), **self.skin.get_style(self.parent))
            DirectLabel(
                parent=page,
                text=f"The page {name}",
                text_align=TextNode.A_left,
                pos=(12 * self.scale, 0, -30 * self.scale),
                **self.skin.get_style(self.element('label')),
            )
            tabbed_frame.addPage(page, name)
        # The tabs are above the frame, the top of the row is the top of the tab bar
        top = y - 40
        tabbed_frame.set_pos(160 * self.scale, 0, -top * self.scale - tabbed_frame.tab_bar_height)

    def build(self):
        self.row = 16
        self.add_slider("Slider", 0.0)
        self.add_slider("Slider", 0.3)
        self.add_slider("Slider", 1.0)
        self.add_spin_box("Spin box", 5.0)
        self.add_check_button("Unchecked", False)
        self.add_check_button("Checked", True)
        self.add_option_menu("Option menu", ['Linear', 'Logarithmic', 'Exponential'])
        self.add_entry("Entry", "Some text")
        self.add_buttons("Buttons", ["OK", "Cancel"])
        self.add_scroll_bars()
        self.add_tabbed_frame(["Surface", "Atmosphere", "Rings"])

    def open_menu(self):
        """Show the list of the option menu, with its second item under the mouse."""
        self.option_menu.showPopupMenu()
        self.option_menu._highlightItem(self.option_menu.component('item1'), 1)


def main():
    arguments = parse_arguments()
    base = start_panda(arguments)
    skin = load_skin(arguments)
    demo = Demo(base, skin, arguments.ui_scale)
    demo.build()
    if arguments.open_menu:
        demo.open_menu()
    if arguments.screenshot:
        # Let the events of the widgets, which move the fill of the sliders, be processed
        # before taking the screenshot.
        for _ in range(4):
            base.taskMgr.step()
            base.graphicsEngine.render_frame()
        base.screenshot(arguments.screenshot, defaultFilename=False, source=base.win)
        print(f"Saved {arguments.screenshot}")
    else:
        base.run()


if __name__ == '__main__':
    main()
