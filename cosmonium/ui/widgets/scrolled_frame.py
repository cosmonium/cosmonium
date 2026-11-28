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

"""A scrolled frame whose scroll bars have rounded corners and glyph buttons."""

from __future__ import annotations

from direct.gui.DirectScrolledFrame import DirectScrolledFrame

from .glyph import center_glyph
from .rounded_geom import enable_frame_alpha


class SkinnedScrolledFrame(DirectScrolledFrame):
    """
    A DirectScrolledFrame whose scroll bars are decorated by the skin
    """

    def __init__(self, parent=None, **kw):
        """
        Args:
            parent: The node the scrolled frame is attached to
            kw: The options of a DirectScrolledFrame
        """
        DirectScrolledFrame.__init__(self, parent, **kw)
        self.initialiseoptions(SkinnedScrolledFrame)
        for scroll_bar in (self.verticalScroll, self.horizontalScroll):
            # Enable transparency for the round corners and the round thumb of the scroll bar
            enable_frame_alpha(scroll_bar)
            for button in (scroll_bar.incButton, scroll_bar.decButton):
                if button['frameSize'] is not None:
                    center_glyph(button)
