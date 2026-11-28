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

"""A check button whose indicator is a pair of glyphs of an icon font."""

from __future__ import annotations

from direct.gui import DirectGuiGlobals as DGG
from direct.gui.DirectCheckButton import DirectCheckButton

from .glyph import center_glyph


class SkinnedCheckButton(DirectCheckButton):
    """
    A DirectButton styled and decorated by its skin:
    - The unchecked and checked states of the indicator is rendered with the two glyphs of `indicatorGlyphs`
    """

    def __init__(self, parent=None, **kw):
        """
        Args:
            parent: The node the check button is attached to
            kw: The options of a DirectCheckButton, plus `indicatorGlyphs`
        """
        optiondefs = (
            # The glyphs of the unchecked and of the checked states of the indicator
            ('indicatorGlyphs', None, DGG.INITOPT),
        )
        self.defineoptions(kw, optiondefs)
        DirectCheckButton.__init__(self, parent, **kw)
        self.initialiseoptions(SkinnedCheckButton)
        glyphs = self['indicatorGlyphs']
        if glyphs is not None:
            # The size of the indicator is set by the skin, the glyphs are only drawn in it
            self.indicator['text'] = glyphs
            center_glyph(self.indicator)
