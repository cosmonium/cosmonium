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

"""Helpers to render the line based annotations.

The lines are rendered as wide antialiased lines using a geometry shader, see WideLineGeometryControl.

The lines are described as strips of consecutive vertices, so that the wide lines can join the
segments of a line together.
"""

from __future__ import annotations

from panda3d.core import Geom, GeomLinestripsAdjacency, GeomPrimitive


class LineStrips:
    """List of line strips, each one made of consecutive vertices of a vertex data."""

    def __init__(self) -> None:
        self.strips: list[tuple[int, int, bool]] = []

    def add_strip(self, first: int, count: int, closed: bool = False) -> None:
        """Add a line strip made of the vertices first to first + count - 1.

        If closed is True, the last vertex is linked back to the first one.
        """
        if count < 2:
            return
        self.strips.append((first, count, closed and count > 2))

    def make_primitive(self) -> GeomPrimitive:
        """Create the primitive drawing the line strips.

        The line strips have adjacency, the adjacent vertices are used by the wide lines
        to join the segments together. A duplicated end vertex indicates the absence of neighbour.
        """
        primitive = GeomLinestripsAdjacency(Geom.UH_static)
        for first, count, closed in self.strips:
            last = first + count - 1
            if closed:
                primitive.add_vertex(last)
                primitive.add_consecutive_vertices(first, count)
                primitive.add_vertices(first, first + 1)
            else:
                primitive.add_vertex(first)
                primitive.add_consecutive_vertices(first, count)
                primitive.add_vertex(last)
            primitive.close_primitive()
        return primitive
