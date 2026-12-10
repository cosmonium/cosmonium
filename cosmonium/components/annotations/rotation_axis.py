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
    LPoint3d,
    LQuaternion,
    NodePath,
    OmniBoundingVolume,
)

from ... import settings
from ...foundation import VisibleObject
from ...utils import srgb_to_linear
from .lines import FlatLinesShader, LineStrips


class RotationAxis(VisibleObject):
    lines_shader = None
    default_camera_mask = VisibleObject.AnnotationCameraFlag

    def __init__(self, body):
        VisibleObject.__init__(self, body.get_ascii_name() + '-axis')
        self.body = body

    @classmethod
    def create_shader(cls):
        cls.lines_shader = FlatLinesShader()

    def create_instance(self):
        if self.lines_shader is None:
            self.create_shader()
        self.vertexData = GeomVertexData('vertexData', GeomVertexFormat.getV3(), Geom.UHStatic)
        self.vertexWriter = GeomVertexWriter(self.vertexData, 'vertex')
        radius = 1.0
        top = LPoint3d(0, 0, radius * 1.25)
        north_pole = LPoint3d(0, 0, radius)
        south_pole = LPoint3d(0, 0, -radius)
        bottom = LPoint3d(0, 0, -radius * 1.25)
        self.vertexWriter.add_data3f(*top)
        self.vertexWriter.add_data3f(*north_pole)
        self.vertexWriter.add_data3f(*south_pole)
        self.vertexWriter.add_data3f(*bottom)
        strips = LineStrips()
        strips.add_strip(0, 2)
        strips.add_strip(2, 2)
        self.lines = self.lines_shader.make_primitive(strips)
        self.geom = Geom(self.vertexData)
        self.geom.addPrimitive(self.lines)
        self.node = GeomNode(self.body.get_ascii_name() + '-axis')
        self.node.addGeom(self.geom)
        self.instance = NodePath(self.node)
        # The axis has the color of the orbit of its body unless the skin sets one for the axis
        style = self.context.annotation_style
        orbit = style.get_element('orbit', self.body.body_class)
        color = style.get_line_color('rotation-axis', self.body.body_class, parent=orbit)
        self.instance.set_color(srgb_to_linear(color))
        self.lines_shader.apply(self, self.instance, style.get_line_width('rotation-axis', self.body.body_class))
        self.instance.reparent_to(self.scene_anchor.unshifted_instance)
        self.instance.set_light_off(1)
        self.instance.node().set_bounds(OmniBoundingVolume())
        self.instance.node().set_final(True)
        self.instance.hide(self.AllCamerasMask)
        self.instance.show(self.default_camera_mask)

    def check_settings(self):
        self.set_shown(settings.show_rotation_axis)

    def check_visibility(self, frustum, pixel_size):
        if self.parent.shown:
            distance_to_obs = self.body.anchor.distance_to_obs
            if distance_to_obs > 0.0:
                size = self.body.get_apparent_radius() / (distance_to_obs * pixel_size)
            else:
                size = 0.0
            self.visible = size > settings.axis_fade
        else:
            self.visible = False

    def update_instance(self, scene_manager, camera_pos, camera_rot):
        if self.instance is not None:
            self.instance.set_scale(*self.get_scale())
            self.instance.set_quat(LQuaternion(*self.body.anchor.get_absolute_orientation()))

    def get_scale(self):
        return self.body.surface.get_scale()
