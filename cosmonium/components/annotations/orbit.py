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
    GeomVertexRewriter,
    GeomVertexWriter,
    InternalName,
    LColor,
    NodePath,
    OmniBoundingVolume,
)

from ... import settings
from ...appearances import ModelAppearance
from ...astro.orbits import FixedPosition
from ...bodyclass import bodyClasses
from ...foundation import VisibleObject
from ...shaders.geometry.wideline import WideLineGeometryControl
from ...shaders.lighting.wideline import WideLineLightingModel
from ...shaders.rendering import RenderingShader
from ...shaders.vertex_control.spread_object import LargeObjectVertexControl
from ...utils import TransparencyBlend, srgb_to_linear, srgb_to_linear_channel
from .lines import LineStrips


class Orbit(VisibleObject):
    # Appearance and shader of the orbits, by glow mode
    shaders = {}
    default_camera_mask = VisibleObject.AnnotationCameraFlag

    def __init__(self, anchor):
        VisibleObject.__init__(self, anchor.get_ascii_name() + '-orbit')
        self.anchor = anchor
        self.nbOfPoints = 360
        self.orbit = self.find_orbit(self.anchor)
        self.color = None
        self.fade = 0.0
        self.geom_time = None
        if not self.orbit:
            print("No orbit for", self.get_name())
            self.visible = False

    def get_oid_color(self):
        if self.anchor is not None:
            return self.anchor.oid_color
        else:
            return LColor()

    @classmethod
    def create_shader(cls, glow_mode):
        """Create the appearance and the shader of the orbits, with or without a glow, as set by the skin."""
        # The color of the orbit is the flat color of the node
        appearance = ModelAppearance(vertex_color=False, attribute_color=True)
        appearance.transparency = True
        # The line keeps its color over bright objects, and overlapping lines do not saturate
        appearance.transparency_blend = TransparencyBlend.TB_PremultipliedAlpha
        appearance.transparency_level = 0
        if settings.use_depth_scaling:
            vertex_control = LargeObjectVertexControl()
        else:
            vertex_control = None
        lighting_model = WideLineLightingModel(appearance.transparency_blend, glow_mode=glow_mode)
        geometry_control = WideLineGeometryControl(enable_fade=False, adjacency=True)
        shader = RenderingShader(
            lighting_model=lighting_model, vertex_control=vertex_control, geometry_control=geometry_control
        )
        shader.create(None, appearance)
        cls.shaders[glow_mode] = (appearance, shader)

    def get_instance_color(self):
        color = srgb_to_linear(self.color)
        # The fade is applied through the alpha channel, so the line becomes transparent instead of dark
        color[3] *= srgb_to_linear_channel(self.fade)
        return color

    def check_settings(self):
        if self.anchor.body_class is None:
            print("No class for", self.anchor.get_name())
            return
        self.set_shown(settings.show_orbits and bodyClasses.get_show_orbit(self.anchor.body_class))

    def find_orbit(self, anchor):
        if anchor is not None:
            if not isinstance(anchor.orbit, FixedPosition):
                return anchor.orbit
            else:
                return None
        else:
            return None

    def get_orbit_color(self, selected):
        return self.context.annotation_style.get_line_color(
            'orbit', self.anchor.body_class, state='selected' if selected else None
        )

    def set_selected(self, selected):
        self.color = self.get_orbit_color(selected)
        if self.instance:
            self.instance.setColor(self.get_instance_color())

    def is_closed(self):
        return self.orbit.is_periodic() and self.orbit.is_closed()

    def get_sampling(self, time):
        """
        Return the time of the first point and the time step between the points of the orbit.
        """
        if self.orbit.is_periodic():
            if self.is_closed():
                # The last point is linked back to the first one, the body is on the first point
                return time, self.orbit.period / self.nbOfPoints
            else:
                return time - self.orbit.period, self.orbit.period / (self.nbOfPoints - 1)
        else:
            # TODO: Properly calculate orbit start and end time
            epoch = self.orbit.get_time_of_perihelion() - self.orbit.period * 5.0
            return epoch, self.orbit.period * 10.0 / (self.nbOfPoints - 1)

    def write_points(self, writer):
        self.geom_time = self.context.time.time_full
        epoch, step = self.get_sampling(self.geom_time)
        delta = self.anchor.parent.get_local_position()
        for i in range(self.nbOfPoints):
            time = epoch + step * i
            pos = self.orbit.get_local_position_at(time) - delta
            writer.set_data3f(*pos)

    def create_instance(self):
        self.vertexData = GeomVertexData('vertexData', GeomVertexFormat.getV3(), Geom.UHStatic)
        self.vertexData.unclean_set_num_rows(self.nbOfPoints)
        self.write_points(GeomVertexWriter(self.vertexData, 'vertex'))
        strips = LineStrips()
        strips.add_strip(0, self.nbOfPoints, closed=self.is_closed())
        # The adjacent points are used to join the segments together
        self.lines = strips.make_primitive()
        self.geom = Geom(self.vertexData)
        self.geom.addPrimitive(self.lines)
        self.node = GeomNode(self.anchor.get_ascii_name() + '-orbit')
        self.node.add_geom(self.geom)
        self.instance = NodePath(self.node)
        self.instance.set_collide_mask(GeomNode.getDefaultCollideMask())
        style = self.context.annotation_style
        glow = style.get_glow('orbit', self.anchor.body_class)
        self.instance.set_shader_input(
            "wide_line_parameters",
            (
                style.get_line_width('orbit', self.anchor.body_class),
                glow.intensity if glow.enabled else 0.0,
                glow.radius if glow.enabled else 0.0,
                glow.coverage,
            ),
        )
        # The quads are generated facing the camera, they must not be culled if the transform is mirrored
        self.instance.set_two_sided(True)
        self.instance.set_depth_write(False)
        self.instance.set_transparency(True)
        if settings.color_picking and self.anchor.oid_color is not None:
            self.instance.set_shader_input("color_picking", self.anchor.oid_color)
        self.instance.reparent_to(self.anchor.parent.scene_anchor.unshifted_instance)
        if self.color is None:
            self.color = self.get_orbit_color(False)
        self.instance.set_color(self.get_instance_color())
        self.instance_ready = True
        if glow.enabled not in self.shaders:
            self.create_shader(glow.enabled)
        appearance, shader = self.shaders[glow.enabled]
        shader.apply(self.instance)
        appearance.apply(self, self.instance)
        TransparencyBlend.apply(appearance.transparency_blend, self.instance)
        self.instance.node().setBounds(OmniBoundingVolume())
        self.instance.node().set_final(True)
        self.instance.hide(self.AllCamerasMask)
        self.instance.show(self.default_camera_mask)

    def update_geom(self):
        geom = self.node.modify_geom(0)
        vdata = geom.modify_vertex_data()
        self.write_points(GeomVertexRewriter(vdata, InternalName.get_vertex()))

    def check_visibility(self, frustum, pixel_size):
        if (
            self.anchor.parent.visible
            and self.anchor.parent.scene_anchor.instance is not None
            # TODO: shown flag is owned by body
            and self.anchor.body.shown
            and self.orbit
        ):
            distance_to_obs = self.anchor.distance_to_obs
            if distance_to_obs > 0.0:
                size = self.orbit.get_bounding_radius() / (distance_to_obs * pixel_size)
            else:
                size = 0.0
            self.visible = size > settings.orbit_fade
            self.fade = min(1.0, max(0.0, (size - settings.orbit_fade) / settings.orbit_fade))
            if self.color is not None and self.instance is not None:
                self.instance.setColor(self.get_instance_color())
        else:
            self.visible = False

    def update_user_parameters(self):
        if self.instance is not None:
            self.update_geom()
