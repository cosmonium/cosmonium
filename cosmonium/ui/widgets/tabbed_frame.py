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

"""A tabbed frame whose tabs, tab bar and body are drawn by the skin, with rounded corners."""

from __future__ import annotations

from typing import Optional, Tuple

from direct.gui import DirectGuiGlobals as DGG
from direct.gui.DirectFrame import DirectFrame
from panda3d.core import LPoint3
from tabbedframe.TabbedFrame import TabbedFrame

from ..skin import UIElement, UISkin
from .button import SkinnedButton
from .decorated_frame import TRANSPARENT, FrameDecoration
from .direct_widget_container import DirectWidgetContainer
from .scrolled_frame import SkinnedScrolledFrame

# Skin state of the tab of the page shown
SELECTED = 'selected'


def fit_line_box(button: DirectFrame) -> None:
    """
    Size the frame of a button to the font size of its label instead of the bounds of the label.

    The frame of a DirectGui widget is the bounds of its label, so buttons may have different heights.
    Using the font size make buttons side by side keep the same height, and their labels the same baseline.

    Args:
        button: The button to resize, its decoration, if any, is updated accordingly
    """
    if not button.hascomponent('text0'):
        return
    text_node = button.component('text0').textNode
    # The scale and the position of the label are in the transform of the text node
    mat = text_node.get_transform()
    low = mat.xform_point(LPoint3(text_node.get_left(), 0, text_node.get_bottom()))
    high = mat.xform_point(LPoint3(text_node.get_right(), 0, text_node.get_top()))
    button['frameSize'] = (low.x, high.x, low.z, high.z)
    # The decoration of a skinned button follows the frame when it is reset
    button.resetFrameSize()


class SkinnedTabbedFrame(TabbedFrame):
    """
    A TabbedFrame which tabs, tab bar and body are styled and decorated by the skin.

    The look of the tabbed frame is given by the following skin elements:
    - `tabbed-frame`, body of the tabbed frame: its background, border, rounded corners and the padding between them
      and the page shown
    - `frame.tab-bar`, the bar holding the tabs: its background, border and rounded corners, its padding around the
      tabs, its `gap` between the tabs and the bottom of its `margin` for the space between the bar and the body
    - `button.tab`, the tabs: they are `SkinnedButton`, as high as a line of text and as wide as their label, plus
      their padding. The tab of the page shown is in the `selected` state.
    - `scrolled-frame`, the scrolled frame showing the current page.

    Note: The options given to the tabbed frame override the ones set by the skin, the `tab_` options override the
    ones of the tabs.
    """

    def __init__(self, parent=None, *, element: UIElement, skin: UISkin, **kw):
        """
        Args:
            parent: The node the tabbed frame is attached to
            element: The skin element of the tabbed frame
            skin: The skin of the ui
            kw: Extra options for TabbedFrame, overriding the ones of the skin
        """
        self.element = element
        self.skin = skin
        self.tab_element = UIElement('button', class_='tab', parent=element)
        self.tab_bar_element = UIElement('frame', class_='tab-bar', parent=element)
        bar_style = skin.get(self.tab_bar_element)
        self.tab_bar_decoration = FrameDecoration(self.tab_bar_element, skin)
        self.tab_bar_padding = bar_style.get_edge_lengths('padding', self.tab_bar_element, skin)
        self.tab_gap = bar_style.get_gap(self.tab_bar_element, skin)[0]
        # The margin of the bar is the room above it and the space between the bar and the body
        _, _, self.tab_bar_spacing, self.tab_bar_margin = bar_style.get_edge_lengths(
            'margin', self.tab_bar_element, skin
        )
        self.body_decoration = FrameDecoration(element, skin)
        self.body_padding = skin.get(element).get_edge_lengths('padding', element, skin)
        self.tab_bar: Optional[DirectFrame] = None
        self.tab_bar_height = 0.0
        options = {'scrollFrameConstructor': SkinnedScrolledFrame, **skin.get_style(element), **kw}
        if self.body_decoration.corner_radius:
            # The rounded body is drawn by its geometry, a square frame would show past its corners
            options['frameColor'] = TRANSPARENT
        optiondefs = (
            # The tabs are sized and laid out by the skin, in the units of the tabbed frame, unlike the ones created
            # by TabbedFrame which have a fixed size, in units of their scale
            ('tab_scale', 1, None),
            ('tab_frameSize', None, None),
        )
        # TabbedFrame takes the options of its scrolled frame out of its keywords before defining its own options.
        # They are kept out of the options defined here too, or they would be reported as unknown
        scroll_options = {
            key: options.pop(key)
            for key in list(options)
            if key.startswith('scroll_') or key in ('scrollFrameConstructor', 'pageChangeCallback')
        }
        self.defineoptions(options, optiondefs)
        TabbedFrame.__init__(self, parent, **options, **scroll_options)
        self.initialiseoptions(SkinnedTabbedFrame)

    def makeButton(self, pageName, pageIndex):
        """Create the tab of a page, a skinned button, unselected."""
        options = {key: value for key, value in self.tabArgs.items() if key not in ('scale', 'frameSize')}
        tab = self.createcomponent(
            f'tab{len(self.pageButtons)}',
            (),
            'tab',
            SkinnedButton,
            (self,),
            element=self.tab_element,
            skin=self.skin,
            command=self.setPage,
            text=pageName,
            extraArgs=[pageIndex],
            **options,
        )
        fit_line_box(tab)
        return tab

    def _set_tab_state(self, index: int, state: Optional[str]) -> None:
        """Set the state of the tab of a page, selected or unselected and update the layout."""
        if not -len(self.pageButtons) <= index < len(self.pageButtons):
            return
        tab = self.pageButtons[index]
        if tab.skin_state == state:
            return
        tab.set_skin_state(state)
        # The selected tab may have another font or font size
        fit_line_box(tab)
        self.layoutButtons()

    def highlightButton(self, index):
        """Show the tab as the one of the page shown."""
        self._set_tab_state(index, SELECTED)

    def dehighlightButton(self, index):
        """Show the tab as the one of a hidden page."""
        self._set_tab_state(index, None)

    def _create_tab_bar(self) -> DirectFrame:
        """Create the raw frame of the tab bar"""
        # The bar is a child of the tabbed frame, drawn behind the tabs
        return self.createcomponent(
            'tabBar',
            (),
            None,
            DirectFrame,
            (self,),
            state=DGG.NORMAL,
            relief=DGG.FLAT,
            sortOrder=-1,
        )

    def layoutButtons(self):
        """Lay out the tab buttons from left to right in the tab bar, above the body of the frame."""
        if self.tab_bar is None:
            self.tab_bar = self._create_tab_bar()
        frames = [tuple(tab.guiItem.getFrame()) for tab in self.pageButtons]
        pad_left, _, pad_bottom, pad_top = self.tab_bar_padding
        tabs_height = max((top - bottom for (_, _, bottom, top) in frames), default=0.0)
        bar_height = tabs_height + pad_bottom + pad_top
        left, right, _, top = self['frameSize']
        bar_bottom = top + self.tab_bar_spacing
        x = left + pad_left
        for tab, (tab_left, tab_right, tab_bottom, _) in zip(self.pageButtons, frames):
            tab.set_pos(x - tab_left, 0, bar_bottom + pad_bottom - tab_bottom)
            x += tab_right - tab_left + self.tab_gap
        self.tab_bar.set_pos(left, 0, bar_bottom + bar_height)
        self.tab_bar_decoration.apply(self.tab_bar, (right - left, bar_height))
        self.tab_bar_height = self.tab_bar_spacing + bar_height + self.tab_bar_margin

    def _content_frame(self) -> Tuple[float, float, float, float]:
        """Compute the frame of the page shown, inside the border and the padding of the body."""
        inset = self.body_decoration.content_inset
        left, right, bottom, top = self['frameSize']
        pad_left, pad_right, pad_bottom, pad_top = self.body_padding
        return (left + inset + pad_left, right - inset - pad_right, bottom + inset + pad_bottom, top - inset - pad_top)

    def setFrameSize(self, fClearFrame=0):
        """Resize the body and the page shown, and lay out the tabs above them."""
        TabbedFrame.setFrameSize(self, fClearFrame)
        # The page is shown inside the border and the padding of the body
        self.viewingArea['frameSize'] = self._content_frame()
        self.layoutPage(self.pages[self.currentPageIndex][0])
        if self.body_decoration.has_geom:
            left, right, bottom, top = self['frameSize']
            self['geom'] = self.body_decoration.build_geom((right - left, top - bottom), origin=(left, top))


class TabbedFrameContainer(DirectWidgetContainer):
    """Container of a skinned tabbed frame, whose frame includes the tab bar above the body."""

    def __init__(self, widget: SkinnedTabbedFrame):
        """
        Args:
            widget: The tabbed frame, moved down so that its tab bar is inside the container
        """
        super().__init__(widget)
        self.height_offset = widget.tab_bar_height
        self.frame.set_pos(LPoint3(0, 0, -self.height_offset))

    def frameSize(self):
        """Return the frame of the tabbed frame, tab bar included."""
        fs = self.frame['frameSize']
        frame_size = (fs[0], fs[1], fs[2] - self.height_offset, fs[3])
        return frame_size

    def setPos(self, *args):
        """Move the top left corner of the tab bar to the given position."""
        if len(args) == 1:
            pos = args[0]
        else:
            pos = LPoint3(*args)
        self.frame.set_pos(LPoint3(pos[0], 0, pos[2] - self.height_offset))

    frame_size = frameSize
    set_pos = setPos
