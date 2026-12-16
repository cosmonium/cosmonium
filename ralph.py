#!/usr/bin/env python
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

# This demo is heavily based on the Ralph example of Panda3D
# Author: Ryan Myers
# Models: Jeff Styers, Reagan Heller
#


import logging
import os
import sys

from cosmonium.libdir import get_lib_dir

# Disable stdout block buffering
sys.stdout.flush()
sys.stdout = os.fdopen(sys.stdout.fileno(), 'w', buffering=1)

# Add the directory of the C++ libraries to the import path
sys.path.insert(1, get_lib_dir())
# Add third-party/ directory to import path to be able to load the external libraries
sys.path.insert(0, 'third-party')
# CEFPanda and glTF modules aree not at top level
sys.path.insert(0, 'third-party/cefpanda')
sys.path.insert(0, 'third-party/gltf')

import argparse  # noqa: E402
import builtins  # noqa: E402
from math import pi, pow  # noqa: E402

from direct.showbase.DirectObject import DirectObject  # noqa: E402
from direct.showbase.PythonUtil import clamp  # noqa: E402
from direct.showbase.ShowBaseGlobal import globalClock  # noqa: E402
from direct.task.TaskManagerGlobal import taskMgr  # noqa: E402
from panda3d.bullet import BulletHeightfieldShape, BulletRigidBodyNode, ZUp  # noqa: E402
from panda3d.core import BitMask32, ExecutionEnvironment, LPoint3d, LQuaternion, LQuaterniond, NodePath  # noqa: E402

from cosmonium.astro import units  # noqa: E402

# TODO: Change of base unit should be done properly
units.m = 1.0
units.Km = 1000.0

from cosmonium import mesh, settings  # noqa: E402
from cosmonium.camera.base import CameraHolder  # noqa: E402
from cosmonium.controllers.position import CartesianMovementController, FlatSurfaceMovementController  # noqa: E402
from cosmonium.cosmonium import CosmoniumBase  # noqa: E402
from cosmonium.engine.c_settings import c_settings  # noqa: E402
from cosmonium.foundation import BaseObject  # noqa: E402
from cosmonium.nav import ControlNav, KineticNav  # noqa: E402
from cosmonium.parsers.actorobjectparser import ActorObjectYamlParser  # noqa: E402
from cosmonium.parsers.bulletparser import BulletPhysicsShapeYamlParser  # noqa: E402
from cosmonium.parsers.cameraparser import CameraControllerYamlParser  # noqa: E402
from cosmonium.parsers.collisionparser import CollisionShapeYamlParser  # noqa: E402
from cosmonium.parsers.flatuniverseparser import FlatUniverseYamlParser  # noqa: E402
from cosmonium.parsers.yamlparser import YamlModuleParser  # noqa: E402
from cosmonium.patchedshapes.patchedshapes import PatchLayer  # noqa: E402
from cosmonium.patchedshapes.tiles import TerrainLayerFactoryInterface  # noqa: E402
from cosmonium.physics.bullet import BulletMovementController, BulletPhysics  # noqa: E402
from cosmonium.physics.collision import CollisionPhysics  # noqa: E402
from cosmonium.procedural.water import WaterNode  # noqa: E402
from cosmonium.scene.flatuniverse import FlatUniverse  # noqa: E402
from cosmonium.scene.scenemanager import C_CameraHolder, StaticSceneManager, remove_main_region  # noqa: E402
from cosmonium.scene.sceneworld import CartesianWorld, SceneWorld  # noqa: E402
from cosmonium.shadows.pssm import PSSMShadowMapShadowCaster  # noqa: E402
from cosmonium.shadows.shadowmap import CustomShadowMapShadowCaster  # noqa: E402
from cosmonium.ui.keybindings import KeyBindingsLoader, KeyBindingsMixin  # noqa: E402
from cosmonium.ui.splash import NoSplash  # noqa: E402


class WaterLayer(PatchLayer):
    def __init__(self, config):
        PatchLayer.__init__(self)
        self.config = config

    def check_settings(self):
        if self.instance is not None:
            if self.config.visible:
                self.instance.create_instance()
            else:
                self.instance.remove_instance()

    def create_instance(self, patch, tasks_tree):
        self.instance = WaterNode(patch.x0, patch.y0, patch.size, patch.surface_scale, patch)
        if self.config.visible:
            self.instance.create_instance()

    def patch_done(self, patch, early):
        pass

    def update_instance(self, patch):
        pass

    def remove_instance(self):
        if self.instance is not None:
            self.instance.remove_instance()
            self.instance = None


class WaterLayerFactory(TerrainLayerFactoryInterface):
    def __init__(self, water):
        self.water = water

    def create_layer(self, patch):
        return WaterLayer(self.water)


class PhysicsLayer(PatchLayer):
    def __init__(self, physics):
        PatchLayer.__init__(self)
        self.physics = physics

    def patch_done(self, patch, early):
        if early:
            return
        terrain = patch.owner.owner.surface
        heightmap = terrain.heightmap
        heightmap_patch = heightmap.get_patch_data(patch, strict=True)
        terrain_scale = terrain.get_scale()
        patch_scale = patch.get_scale()
        assert heightmap_patch.width == heightmap_patch.height
        assert patch_scale[0] == patch_scale[1]
        shape = BulletHeightfieldShape(heightmap_patch.texture, heightmap.max_height * terrain_scale[2], ZUp)
        shape.setUseDiamondSubdivision(True)
        self.instance = NodePath(BulletRigidBodyNode('Heightfield ' + patch.str_id()))
        self.instance.node().add_shape(shape)
        x = terrain_scale[0] * (patch.x0 + patch.x1) / 2.0
        y = terrain_scale[1] * (patch.y0 + patch.y1) / 2.0
        self.instance.set_pos(x, y, heightmap.max_height / 2 * terrain_scale[2])
        self.instance.set_scale(
            terrain_scale[0] * patch_scale[0] / (heightmap_patch.width - 1),
            terrain_scale[1] * patch_scale[1] / (heightmap_patch.height - 1),
            1,
        )
        self.instance.setCollideMask(BitMask32.allOn())
        self.physics.add_object(self, self.instance)

    def remove_instance(self):
        if self.instance is None:
            return
        self.physics.remove_object(self, self.instance)
        self.instance.remove_node()
        self.instance = None


class PhysicsLayerFactory(TerrainLayerFactoryInterface):
    def __init__(self, physics):
        self.physics = physics

    def create_layer(self, patch):
        return PhysicsLayer(self.physics)


class PhysicsBox:
    def __init__(self, model, physics, mass, limit):
        self.model = model
        self.physics = physics
        self.mass = mass
        self.limit = limit
        self.instance = None
        self.physics_instance = None

    def create_instance(self, observer):
        self.mesh = builtins.base.loader.loadModel(self.model)
        self.mesh.clearModelNodes()
        self.instance = NodePath("BoxHolder")
        self.mesh.reparent_to(self.instance)
        self.instance.reparent_to(builtins.base.render)

        self.physics_instance = self.physics.build_from_geom(self.mesh)[0]
        self.physics.set_mass(self.physics_instance, self.mass)
        self.physics_instance.setCollideMask(BitMask32.allOn())
        # TODO: Replace with calc_absolute_...
        position = observer.get_local_position() + observer.get_absolute_orientation().xform(LPoint3d(0, 10, 5))
        self.physics_instance.set_pos(*position)
        self.physics.add_object(self, self.physics_instance)

    def remove_instance(self):
        if self.instance is not None:
            self.instance.remove_node()
            self.instance = None
            self.physics.remove_object(self, self.physics_instance)
            self.physics_instance = None

    def update(self, observer):
        if self.instance is None:
            return False
        local_position = LPoint3d(*self.physics_instance.get_pos())
        local_rotation = LQuaterniond(*self.physics_instance.get_quat())
        if settings.camera_at_origin:
            scene_rel_position = local_position - observer.get_local_position()
        else:
            scene_rel_position = local_position
        self.instance.set_pos(*scene_rel_position)
        self.instance.set_quat(LQuaternion(*local_rotation))
        if (local_position - observer.get_local_position()).length() > self.limit:
            print("Object is too far, removing it")
            self.remove_instance()
            return False
        else:
            return True


class WaterConfig:
    def __init__(self, level, visible, scale):
        self.level = level
        self.visible = visible
        self.scale = scale


class PhysicsConfig:
    def __init__(self, gravity, model, mass, limit, debug):
        self.gravity = gravity
        self.model = model
        self.mass = mass
        self.limit = limit
        self.debug = debug


class RalphConfigParser(YamlModuleParser):
    def __init__(self, worlds):
        YamlModuleParser.__init__(self)
        self.worlds = worlds

    def decode(self, data):
        water = data.get('water', None)
        physics = data.get('physics', {})

        parser = FlatUniverseYamlParser(self.worlds)
        parser.decode(data)
        terrain = data.get('terrain', {})
        self.tile_size = terrain.get("tile-size", 1024)

        self.shadow_size = terrain.get('shadow-size', 16)
        self.shadow_box_length = terrain.get('shadow-depth', self.tile_size)

        if water is not None:
            level = water.get('level', 0)
            visible = water.get('visible', False)
            scale = water.get('scale', 8.0)
            self.water = WaterConfig(level, visible, scale)
        else:
            self.water = WaterConfig(0, False, 1.0)

        has_physics = physics.get('enable', False)
        debug = physics.get('debug', False)
        if has_physics:
            engine_name = physics.get('engine', 'bullet')
            gravity = physics.get('gravity', 9.81)
            if engine_name == 'bullet':
                engine = BulletPhysics(debug)
            else:
                engine = CollisionPhysics()
            model = physics.get('model', None)
            mass = physics.get('mass', 0.01)
            limit = physics.get('limit', 100)
        else:
            engine = None
        self.physics = engine
        if has_physics:
            self.physics_config = PhysicsConfig(gravity, model, mass, limit, debug)

        ralph = data.get('ralph', {})
        if 'actor' in ralph:
            self.ralph_shape_object = ActorObjectYamlParser.decode(ralph['actor'])
        else:
            self.ralph_shape_object = None
        if has_physics:
            if 'physics-shape' in ralph:
                if engine_name == 'bullet':
                    self.ralph_physics_shape = BulletPhysicsShapeYamlParser.decode(ralph['physics-shape'])
                else:
                    self.ralph_physics_shape = CollisionShapeYamlParser.decode(ralph['physics-shape'])
            else:
                self.ralph_physics_shape = None
        else:
            self.ralph_physics_shape = None
        self.start_position = ralph.get('position')

        self.camera_controller = CameraControllerYamlParser.decode(data.get('camera'))
        return True


class RalphWord(CartesianWorld):
    def __init__(self, name, ship_object, physics_shape, radius, physics):
        CartesianWorld.__init__(self, name)
        self.add_component(ship_object)
        self.ship_object = ship_object
        self.physics_shape = physics_shape
        self.current_state = None
        self.physics_node = None
        self.physics_instance = None
        self.physics = physics
        self.anchor.set_bounding_radius(radius)

    def set_state(self, new_state):
        if self.ship_object is None:
            return
        if self.current_state == new_state:
            return
        if new_state == 'moving':
            self.ship_object.shape.loop("run")
        if new_state == 'idle':
            self.ship_object.shape.stop()
            self.ship_object.shape.pose("walk", 5)
        self.current_state = new_state

    def check_and_update_instance(self, scene_manager, camera_pos, camera_rot):
        CartesianWorld.check_and_update_instance(self, scene_manager, camera_pos, camera_rot)
        if self.physics is not None and self.physics_instance is None:
            if self.physics_shape is None and self.ship_object is not None and self.ship_object.instance is not None:
                physics_shape = self.physics.create_capsule_shape_for(self.ship_object.instance)
            else:
                physics_shape = self.physics_shape
            if physics_shape is not None:
                self.physics_node = self.physics.create_controller_for(physics_shape)
                if self.ship_object is not None:
                    instance = self.ship_object.instance
                else:
                    instance = self.scene_anchor.instance
                self.physics_instance = builtins.base.physics.add_controller(self, instance, self.physics_node)

    def update(self, time, dt):
        CartesianWorld.update(self, time, dt)
        if self.physics_instance is not None:
            offset = LPoint3d(0, 0, 0)
            self.physics_instance.set_pos(*(self.anchor.get_local_position() + offset))
            self.physics_instance.set_quat(LQuaternion(*self.anchor.get_absolute_orientation()))


class RalphControl(KeyBindingsMixin, DirectObject):
    bindings_description = 'ralph controller'

    def __init__(self, sun, engine):
        self.base = builtins.base
        self.init_bindings()
        self.sun = sun
        self.engine = engine

    def register_events(self):
        self.register_bindings(self)
        self.accept("escape", sys.exit)
        self.accept("control-q", sys.exit)
        self.accept("w", self.engine.toggle_water)
        self.accept("h", self.engine.print_debug)
        self.accept("f2", self.engine.connect_pstats)
        self.accept("f3", self.engine.toggle_filled_wireframe)
        self.accept("shift-f3", self.engine.toggle_wireframe)
        self.accept("f5", self.engine.bufferViewer.toggleEnable)
        self.accept('f8', self.toggle_lod_freeze)
        if self.engine.terrain_shape is not None:
            self.accept("shift-f8", self.engine.terrain_shape.dump_tree)
            self.accept("shift-control-f8", self.engine.terrain_shape.dump_patches)
        self.accept('control-f8', self.toggle_split_merge_debug)
        self.accept('f9', self.toggle_shader_debug_coord)
        self.accept('shift-f9', self.toggle_bb)
        self.accept('control-f9', self.toggle_frustum)
        self.accept("f10", self.engine.save_screenshot)
        self.accept("shift-f11", self.debug_ls)
        self.accept("shift-f12", self.debug_print_tasks)
        self.accept('alt-enter', self.engine.toggle_fullscreen)
        self.accept('{', self.engine.incr_ambient, [-0.05])
        self.accept('}', self.engine.incr_ambient, [+0.05])
        self.accept('space', self.engine.spawn_box)

        self.accept("o", self._set_key, ["sun-left", True])  # , direct=True)
        self.accept("o-up", self._set_key, ["sun-left", False])
        self.accept("p", self._set_key, ["sun-right", True])  # , direct=True)
        self.accept("p-up", self._set_key, ["sun-right", False])

    def remove_events(self):
        self.remove_bindings(self)
        self.ignore_all()

    def toggle_lod_freeze(self):
        settings.debug_lod_freeze = not settings.debug_lod_freeze

    def toggle_split_merge_debug(self):
        settings.debug_lod_split_merge = not settings.debug_lod_split_merge

    def toggle_shader_debug_coord(self):
        settings.shader_debug_coord = not settings.shader_debug_coord
        self.engine.trigger_check_settings = True

    def toggle_bb(self):
        settings.debug_lod_show_bb = not settings.debug_lod_show_bb
        self.engine.trigger_check_settings = True

    def toggle_frustum(self):
        settings.debug_lod_frustum = not settings.debug_lod_frustum
        self.engine.trigger_check_settings = True

    def debug_ls(self):
        self.engine.scene_manager.ls()
        if self.engine.physics is not None:
            self.engine.physics.ls()

    def debug_print_tasks(self):
        print(taskMgr)

    def update(self, time, dt):
        if self.key_map.get("sun-left"):
            self.sun.set_light_angle(self.sun.light_angle + 30 * dt)
        if self.key_map.get("sun-right"):
            self.sun.set_light_angle(self.sun.light_angle - 30 * dt)

    def get_point_radiance(self, distance):
        return 1 / pi


class SimpleShadowCaster(CustomShadowMapShadowCaster):
    def update(self):
        pass


class RalphAppConfig:
    def __init__(self):
        base_path = ExecutionEnvironment.getEnvironmentVariable("MAIN_DIR")
        self.main_dir = base_path
        self.config_file = "ralph-data/ralph.yaml"
        self.prc_file = None
        self.test_start = False

    def update_from_args(self, args):
        if args.config is not None:
            self.config_file = args.config


class RoamingRalphDemo(CosmoniumBase):
    def create_tile(self, x, y):
        self.terrain_shape.add_root_patch(x, y)

    def create_terrain(self):
        self.terrain_world = self.worlds.terrain
        if self.terrain_world is not None:
            self.terrain_surface = self.terrain_world.surface
            self.terrain_shape = self.terrain_surface.shape
            if self.has_water:
                self.terrain_shape.factory.add_layer_factory(WaterLayerFactory(self.water))
            if self.physics is not None and self.physics.support_heightmap:
                self.terrain_shape.factory.add_layer_factory(PhysicsLayerFactory(self.physics))
        else:
            self.terrain_shape = None

    async def create_instance(self):
        # TODO: Should do init correctly
        WaterNode.z = self.water.level
        WaterNode.observer = self.observer
        if self.has_water:
            WaterNode.create_cam()

    def spawn_box(self):
        if not self.physics:
            return
        if self.ralph_config.physics_config.model is None:
            return
        box = PhysicsBox(
            self.ralph_config.physics_config.model,
            self.physics,
            self.ralph_config.physics_config.mass,
            self.ralph_config.physics_config.limit,
        )
        box.create_instance(self.ralph_world.anchor)
        self.physic_objects.append(box)

    def toggle_water(self):
        if not self.has_water:
            return
        self.water.visible = not self.water.visible
        if self.water.visible:
            WaterNode.create_cam()
        else:
            WaterNode.remove_cam()
        self.terrain_shape.check_settings()

    def get_height(self, position):
        height = self.terrain_surface.get_height_under(position)
        if self.has_water and self.water.visible and height < self.water.level:
            height = self.water.level
        return height

    # Used by populator
    def get_height_patch(self, patch, u, v):
        height = self.terrain_surface.get_height_patch(patch, u, v)
        if self.has_water and self.water.visible and height < self.water.level:
            height = self.water.level
        return height

    def set_ambient(self, ambient):
        settings.global_ambient = clamp(ambient, 0.0, 1.0)
        if settings.use_srgb:
            corrected_ambient = pow(settings.global_ambient, 2.2)
        else:
            corrected_ambient = settings.global_ambient
        settings.corrected_global_ambient = corrected_ambient
        builtins.base.render.set_shader_input("global_ambient", settings.corrected_global_ambient)
        print("Ambient light level:  %.2f" % settings.global_ambient)

    def incr_ambient(self, ambient_incr):
        self.set_ambient(settings.global_ambient + ambient_incr)

    # TODO: Needed by patchedshapes.py update_lod()
    def get_min_radius(self):
        return 0

    def __init__(self, app_config):
        CosmoniumBase.__init__(self, app_config)
        SceneWorld.context = self

        self.update_id = 0
        settings.color_picking = False
        settings.scale = 1.0
        settings.use_depth_scaling = False
        settings.infinite_far_plane = False
        self.gui = None

        self.worlds = FlatUniverse()

        self.splash = NoSplash()
        self.ralph_config = RalphConfigParser(self.worlds)
        if self.ralph_config.load_and_parse(self.app_config.config_file) is None:
            sys.exit(1)

        self.has_water = True
        self.water = self.ralph_config.water

        self.physics = self.ralph_config.physics
        if self.physics:
            self.physics.enable()
            self.physics.set_gravity(self.ralph_config.physics_config.gravity)
            if self.ralph_config.physics_config.debug:
                print("Disabling camera at origin")
                settings.camera_at_origin = False
            mesh.set_physics_engine('bullet')
        self.physic_objects = []

        self.fullscreen = False
        self.shadow_caster = None
        self.set_ambient(settings.global_ambient)
        self.shadows = True
        self.pssm_shadows = True
        self.init_c_settings()

        self.cam.node().set_camera_mask(BaseObject.DefaultCameraFlag | BaseObject.NearCameraFlag)
        self.observer = CameraHolder()
        self.observer.init()
        if C_CameraHolder is not None:
            self.c_camera_holder = C_CameraHolder(self.observer.anchor, self.observer.camera_np, self.observer.lens)
        else:
            self.c_camera_holder = self.observer
        self.update_c_settings()
        self.scene_manager = StaticSceneManager(builtins.base.render)
        self.scene_manager.init_camera(self.c_camera_holder, self.cam)
        remove_main_region(self.cam)
        self.scene_manager.scale = 1.0
        self.pipeline.create()
        self.pipeline.set_scene_manager(self.scene_manager)

        self.context = self
        self.oid_color = 0
        self.oid_texture = None

        builtins.base.setFrameRateMeter(True)

        taskMgr.add(self.init())

    def init_c_settings(self):
        if c_settings is not None:
            c_settings.offset_body_center = settings.offset_body_center
            c_settings.camera_at_origin = settings.camera_at_origin
            c_settings.use_depth_scaling = settings.use_depth_scaling
            c_settings.use_inv_scaling = settings.use_inv_scaling
            c_settings.use_log_scaling = settings.use_log_scaling
            c_settings.inverse_z = settings.use_inverse_z
            c_settings.default_near_plane = settings.near_plane
            c_settings.infinite_far_plane = settings.infinite_far_plane
            c_settings.default_far_plane = settings.far_plane
            c_settings.infinite_plane = settings.infinite_plane
            c_settings.auto_infinite_plane = settings.auto_infinite_plane
            c_settings.lens_far_limit = settings.lens_far_limit

    def update_c_settings(self):
        if self.c_camera_holder is not None:
            self.c_camera_holder.cos_fov2 = self.observer.cos_fov2

    async def init(self):
        self.create_terrain()

        await self.create_instance()
        if self.terrain_world is not None:
            self.create_tile(0, 0)

        # Create the main character, Ralph

        self.ralph_shape_object = self.ralph_config.ralph_shape_object
        self.ralph_world = RalphWord(
            'ralph', self.ralph_shape_object, self.ralph_config.ralph_physics_shape, 1.5, self.physics
        )
        self.worlds.add_world(self.ralph_world)
        self.worlds.add_special(self.ralph_world)
        self.ralph_world.anchor.do_update()

        if self.shadows:
            if self.pssm_shadows:
                self.worlds.set_global_shadows(
                    PSSMShadowMapShadowCaster(self.worlds.lights.lights[0], self.ralph_world)
                )
            else:
                self.shadow_caster = SimpleShadowCaster(self.light, self.terrain_world)
                self.shadow_caster.create()
                self.shadow_caster.shadow_map.set_lens(
                    self.ralph_config.shadow_size,
                    -self.ralph_config.shadow_box_length / 2.0,
                    self.ralph_config.shadow_box_length / 2.0,
                    self.skybox.light_dir,
                )
                self.shadow_caster.shadow_map.snap_cam = True
        else:
            self.shadow_caster = None

        self.camera_controller = self.ralph_config.camera_controller
        self.camera_controller.set_terrain(self.terrain_world)
        self.load_bindings(self.camera_controller, 'camera')
        self.camera_controller.activate(self.observer, self.ralph_world.anchor)

        self.controller = RalphControl(self.worlds.lights.lights[0], self)
        self.controller.register_events()

        if self.physics is None or not self.physics.support_heightmap:
            if self.terrain_world:
                self.mover = FlatSurfaceMovementController(self.ralph_world.anchor, self.terrain_world)
            else:
                self.mover = CartesianMovementController(self.ralph_world.anchor)
        else:
            self.mover = BulletMovementController(self.ralph_world)
        self.mover.activate()
        if self.ralph_config.start_position is not None:
            self.mover.set_local_position(LPoint3d(*self.ralph_config.start_position))

        if self.mover.kinetic_mover:
            self.nav = KineticNav()
        else:
            self.nav = ControlNav()
        self.nav.set_controller(self.mover)
        self.load_bindings(self.nav, 'nav')
        self.nav.register_events(self)
        self.nav.speed = 2
        self.nav.rot_step_per_sec = 2
        self.ralph_world.mover = self.mover

        self.worlds.init()

        self.taskMgr.add(self.main_update_task, "main-update-task", sort=settings.main_update_task_sort)
        self.taskMgr.add(self.update_lod_task, "update_lod-task", sort=settings.update_lod_task_sort)
        self.taskMgr.add(self.update_instances_task, "update-instances-task", sort=settings.update_instances_task_sort)

    def load_bindings(self, controller, group):
        # Ralph has no UI configuration, use the key bindings of the default one
        if not controller.actions:
            return
        bindings_file = os.path.join(
            self.app_config.main_dir, 'config/ui/default', group, controller.get_id() + '.yaml'
        )
        controller.set_bindings(KeyBindingsLoader().load(bindings_file), bindings_file)

    def main_update_task(self, task):
        dt = globalClock.get_dt()
        self.update_id += 1

        self.pipeline.process_last_frame(dt)

        if self.trigger_check_settings:
            self.worlds.check_settings()
            self.trigger_check_settings = False

        self.mover.feedback()

        self.worlds.start_update()
        self.worlds.update_specials(0, self.update_id)
        self.nav.update(0, dt)
        self.controller.update(0, dt)
        self.mover.update(0, dt)

        if self.physics:
            to_remove = []
            self.physics.update(0, dt)
            for physic_object in self.physic_objects:
                keep = physic_object.update(self.observer)
                if not keep:
                    to_remove.append(physic_object)
            for physic_object in to_remove:
                self.physic_objects.remove(physic_object)

        self.worlds.update_specials_after_physics(0, self.update_id)

        self.camera_controller.update(0, dt)
        self.worlds.update_specials_observer(self.observer, self.update_id)

        self.worlds.update(0, dt, self.update_id, self.observer)
        self.worlds.update_height_under(self.observer)

        if self.shadow_caster is not None:
            if self.pssm_shadows:
                pass  # self.shadow_caster.update(self.scene_manager)
            else:
                vec = self.ralph_world.anchor.get_local_position() - self.observer.anchor.get_local_position()
                vec.set_z(0)
                dist = vec.length()
                vec.normalize()
                # TODO: Should use the directional light to set the pos
                self.shadow_caster.shadow_map.set_direction(self.skybox.light_dir)
                self.shadow_caster.shadow_map.set_pos(
                    self.ralph_world.anchor.get_local_position() - vec * dist + vec * self.ralph_config.shadow_size / 2
                )

        self.scene_manager.update_scene_and_camera(0, self.c_camera_holder)

        self.worlds.update_states()
        self.worlds.update_scene_anchors(self.scene_manager)
        # self.worlds.check_scattering()

        self.worlds.find_shadows()
        self.worlds.update_instances_state(self.scene_manager)
        self.worlds.create_instances(self.scene_manager, self.observer)

        return task.cont

    def update_lod_task(self, task):
        self.worlds.update_lod(self.observer)
        return task.cont

    def update_instances_task(self, task):
        self.worlds.update_instances(self.scene_manager, self.observer)
        self.scene_manager.build_scene(
            self.common_state,
            self.c_camera_holder,
            self.worlds.visible_scene_anchors,
            self.worlds.resolved_scene_anchors,
        )

        return task.cont

    def print_debug(self):
        if self.terrain_world is not None:
            print(
                "Height:",
                self.get_height(self.ralph_world.anchor.get_local_position()),
                self.terrain_surface.get_height_under(self.ralph_world.anchor.get_local_position()),
            )
        print(
            "Ralph:",
            self.ralph_world.anchor.get_local_position(),
            self.ralph_world.anchor.get_frame_position(),
            self.ralph_world.anchor.get_frame_orientation().get_hpr(),
            self.ralph_world.anchor.get_absolute_orientation().get_hpr(),
        )
        print("Camera:", self.observer.get_local_position(), self.observer.get_absolute_orientation().get_hpr())
        position = self.ralph_world.anchor.get_local_position()
        coord = self.terrain_surface.shape.parametric_to_shape_coord(position[0], position[1])
        patch = self.terrain_surface.shape.find_patch_at(coord)
        if patch is not None:
            print("Ralph patch:", patch.str_id())
        position = self.observer.anchor.get_local_position()
        coord = self.terrain_surface.shape.parametric_to_shape_coord(position[0], position[1])
        patch = self.terrain_surface.shape.find_patch_at(coord)
        if patch is not None:
            print("Camera patch:", patch.str_id())


parser = argparse.ArgumentParser()
parser.add_argument("--debug", help="Set all loggers to DEBUG level", action='store_true', default=False)
parser.add_argument("--config", help="Path to the file with the configuration", default=None)
if sys.platform == "darwin":
    # Ignore -psn_<app_id> from MacOS
    parser.add_argument('-p', help=argparse.SUPPRESS)
args = parser.parse_args()
if args.debug:
    # Ensure at least one handler exists so debug messages are visible
    if not logging.root.handlers:
        logging.basicConfig()
    logging.root.setLevel(logging.DEBUG)
app_config = RalphAppConfig()
app_config.update_from_args(args)

demo = RoamingRalphDemo(app_config)
demo.run()
