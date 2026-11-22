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

from __future__ import annotations

from typing import Optional, Tuple

from direct.gui import DirectGuiGlobals as DGG
from direct.gui.DirectFrame import DirectFrame
from directguilayout.gui import Sizer

from ..skin import UIElement, UISkin, resolve_edge_lengths, resolve_gap
from ..widgets.decorated_frame import FrameDecoration


class DecoratedSizer(Sizer):
    """A sizer drawing a skinned frame (background, border and rounded corners) around its content.

    The frame covers the whole area of the sizer, and the content of the container is inset by the border
    width and by the padding.
    """

    def __init__(self, element: UIElement, direction: str, gap=None, padding=None):
        """
        Args:
            element: The skin element of the container
            direction: Direction in which the content is laid out, horizontal or vertical
            gap: Space between the children, overriding the skin, or None
            padding: Edge lengths of the padding, overriding the skin, or None
        """
        Sizer.__init__(self, direction)
        self.element = element
        self.gap = gap
        self.padding = padding
        # The children of the container are added to this sizer, not to the decorated sizer itself
        self.content = Sizer(direction)
        self.frame = None
        self.decoration: Optional[FrameDecoration] = None
        self.frame_size = None

    def get_content_inset(self, skin: UISkin) -> Tuple[float, float, float, float]:
        """
        Compute the space between the edges of the frame and the content area.

        The content is inset by the border of the frame, with the clearance of its rounded corners, and then by
        its padding.

        Args:
            skin: The skin of the ui

        Returns:
            The four edge lengths in pixels, in DirectGUI order (left, right, bottom, top)
        """
        style = skin.get(self.element)
        border = self.decoration.content_inset
        padding = self.padding if self.padding is not None else style.padding
        return tuple(border + length for length in resolve_edge_lengths(padding, self.element, skin))

    def set_declared_size(self, size):
        """
        Apply the size declared by the skin

        Args:
            size: The (width, height) declared by the skin, in pixels
        """
        # default_size is a property managed by the Sizer base class, which is used as the minimal size
        # in each direction.
        self.default_size = size
        # Tell the content to use all the available space in the secondary direction, so that the
        # children are placed relative to the declared size and not to their own natural size.
        if self.prim_dim == 0:
            # Horizontal direction of growing
            self.content.set_row_proportion(0, 1.0)
        else:
            # Vertical direction of growing
            self.content.set_column_proportion(0, 1.0)

    def resolve_style(self, skin: UISkin) -> None:
        """
        Resolve the skin properties defining the box of this container.

        Args:
            skin: The skin of the ui
        """
        style = skin.get(self.element)
        self.decoration = FrameDecoration(self.element, skin)
        gap = self.gap if self.gap is not None else style.gap
        self.content.gaps = resolve_gap(gap, self.element, skin)
        # A container with no declared size is sized by its content.
        self.set_declared_size(style.resolved_size(self.element, skin, default=0))

    def setup_content(self, skin: UISkin) -> None:
        """
        Resolve the box of this container and place its content area inside it.

        Args:
            skin: The skin of the ui
        """
        self.resolve_style(skin)
        # The content fills the whole area left over by the border and the padding of the frame.
        self.add(
            self.content,
            proportions=(1.0, 1.0),
            alignments=("expand", "expand"),
            borders=self.get_content_inset(skin),
        )

    def create(self, dock, parent, skin: UISkin) -> None:
        """
        Create the frame of the container and set up its content area.

        Args:
            dock: The dock this container belongs to
            parent: The layout, or the dock, this container is placed in
            skin: The skin of the ui
        """
        self.setup_content(skin)
        frame_style = skin.get_style(self.element)
        # The frame must exist, even when it draws nothing, to catch the mouse events
        frame_style['frameColor'] = self.decoration.frame_color() or (0, 0, 0, 0)
        self.frame = DirectFrame(
            **frame_style,
            parent=parent.instance,
            state=DGG.NORMAL,
        )

    def update_frame(self):
        if self.frame is None:
            # The container is laid out before its frame is created, there is nothing to draw yet.
            return
        size = self.get_size()
        if self.frame_size == size:
            return
        # The frame covers the whole sizer, border box included, the content being inset by the cell
        # holding it, so the size can be used as-is here.
        self.frame['frameSize'] = (0, size[0], -size[1], 0)
        self.frame['geom'] = self.decoration.build_geom(size)
        self.frame_size = size

    def set_pos(self, pos):
        Sizer.set_pos(self, pos)
        if self.frame is not None:
            x, y = pos
            self.frame.set_pos(x, 0, -y)

    def set_size(self, size, force=False):
        Sizer.set_size(self, size, force)
        self.update_frame()
