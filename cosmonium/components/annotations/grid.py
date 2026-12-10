#
# This file is part of Cosmonium.
#
# Copyright (C) 2018-2022 Laurent Deru.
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

from math import cos, pi, sin

from panda3d.core import (
    ColorAttrib,
    Geom,
    GeomNode,
    GeomVertexData,
    GeomVertexFormat,
    GeomVertexWriter,
    LQuaternion,
    NodePath,
    OmniBoundingVolume,
    RenderState,
)

from ... import settings
from ...foundation import VisibleObject
from ...utils import srgb_to_linear
from .lines import FlatLinesShader, LineStrips


class Grid(VisibleObject):
    lines_shader = None
    default_camera_mask = VisibleObject.AnnotationCameraFlag

    def __init__(self, name, orientation):
        VisibleObject.__init__(self, name)
        self.nb_of_points = 360
        self.nb_of_rings = 17
        self.nb_of_sectors = 24
        self.points_to_remove = (self.nb_of_points // (self.nb_of_rings + 1)) // 2
        self.orientation = orientation
        self.settings_attr = 'show_' + name.lower() + '_grid'

    def check_settings(self):
        show = getattr(settings, self.settings_attr)
        if show is not None:
            self.set_shown(show)

    @classmethod
    def create_shader(cls):
        cls.lines_shader = FlatLinesShader()

    def create_instance(self):
        if self.lines_shader is None:
            self.create_shader()
        self.vertexData = GeomVertexData('vertexData', GeomVertexFormat.getV3(), Geom.UHStatic)
        self.vertexWriter = GeomVertexWriter(self.vertexData, 'vertex')
        # The equator and the origin meridian are highlighted
        strips = LineStrips()
        highlight_strips = LineStrips()
        # TODO: This sould be simply drawn in the background bin
        infinity = self.context.scene_manager.infinity
        index = 0
        for r in range(1, self.nb_of_rings + 1):
            for i in range(self.nb_of_points):
                angle = 2 * pi / self.nb_of_points * i
                x = cos(angle) * sin(pi * r / (self.nb_of_rings + 1))
                y = sin(angle) * sin(pi * r / (self.nb_of_rings + 1))
                z = sin(-pi / 2 + pi * r / (self.nb_of_rings + 1))
                self.vertexWriter.add_data3f(infinity * x, infinity * y, infinity * z)
            if r == self.nb_of_rings // 2 + 1:
                highlight_strips.add_strip(index, self.nb_of_points, closed=True)
            else:
                strips.add_strip(index, self.nb_of_points, closed=True)
            index += self.nb_of_points
        for s in range(self.nb_of_sectors):
            first = index
            for i in range(self.points_to_remove, self.nb_of_points // 2 - self.points_to_remove + 1):
                angle = 2 * pi / self.nb_of_points * i
                x = cos(2 * pi * s / self.nb_of_sectors) * sin(angle)
                y = sin(2 * pi * s / self.nb_of_sectors) * sin(angle)
                z = cos(angle)
                self.vertexWriter.add_data3f(infinity * x, infinity * y, infinity * z)
                index += 1
            if s == 0:
                highlight_strips.add_strip(first, index - first)
            else:
                strips.add_strip(first, index - first)
        self.node = GeomNode("grid")
        style = self.context.annotation_style
        grid_id = self.get_name().lower()
        base_color = style.get_line_color('grid', id_=grid_id)
        highlight_color = style.get_line_color('grid', class_='reference', id_=grid_id)
        for line_strips, color in ((strips, base_color), (highlight_strips, highlight_color)):
            geom = Geom(self.vertexData)
            geom.add_primitive(self.lines_shader.make_primitive(line_strips))
            self.node.add_geom(geom, RenderState.make(ColorAttrib.make_flat(srgb_to_linear(color))))
        self.instance = NodePath(self.node)
        self.lines_shader.apply(self, self.instance, style.get_line_width('grid', id_=grid_id))
        self.instance.reparent_to(self.scene_anchor.unshifted_instance)
        self.instance.set_quat(LQuaternion(*self.orientation))
        self.instance.set_bin('background', settings.grid_depth)
        self.instance.node().set_bounds(OmniBoundingVolume())
        self.instance.node().set_final(True)
        self.instance.hide(self.AllCamerasMask)
        self.instance.show(self.default_camera_mask)

    def set_orientation(self, orientation):
        self.orientation = orientation
        if self.instance:
            self.instance.set_quat(LQuaternion(*self.orientation))
