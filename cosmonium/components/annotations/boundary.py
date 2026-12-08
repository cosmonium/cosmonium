#
# This file is part of Cosmonium.
#
# Copyright (C) 2018-2024 Laurent Deru.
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


from panda3d.core import (
    Geom,
    GeomNode,
    GeomVertexData,
    GeomVertexFormat,
    GeomVertexWriter,
    NodePath,
    OmniBoundingVolume,
)

from ... import settings
from ...bodyclass import bodyClasses
from ...foundation import VisibleObject
from ...utils import srgb_to_linear
from .lines import FlatLinesShader, LineStrips


class Boundary(VisibleObject):
    lines_shader = None

    def __init__(self, name, points=[], color=None):
        VisibleObject.__init__(self, name)
        if color is None:
            color = bodyClasses.get_orbit_color('boundary')
        self.color = color
        self.points = points

    def check_settings(self):
        self.set_shown(settings.show_boundaries)

    @classmethod
    def create_shader(cls):
        cls.lines_shader = FlatLinesShader()

    def set_points_list(self, points):
        self.points = points

    def create_instance(self):
        if self.lines_shader is None:
            self.create_shader()
        self.vertexData = GeomVertexData('vertexData', GeomVertexFormat.getV3(), Geom.UHStatic)
        self.vertexWriter = GeomVertexWriter(self.vertexData, 'vertex')
        infinity = self.context.scene_manager.infinity
        for point in self.points:
            position = point.project(0, self.context.observer.get_absolute_position(), infinity)
            self.vertexWriter.add_data3f(*position)
        strips = LineStrips()
        strips.add_strip(0, len(self.points))
        self.lines = self.lines_shader.make_primitive(strips)
        self.geom = Geom(self.vertexData)
        self.geom.add_primitive(self.lines)
        self.node = GeomNode("boundary")
        self.node.add_geom(self.geom)
        self.instance = NodePath(self.node)
        self.instance.set_color(srgb_to_linear(self.color))
        self.lines_shader.apply(self, self.instance, settings.boundary_thickness)
        self.instance.reparent_to(self.scene_anchor.unshifted_instance)
        self.instance.set_bin('background', settings.boundaries_depth)
        self.instance.node().set_bounds(OmniBoundingVolume())
        self.instance.node().set_final(True)
