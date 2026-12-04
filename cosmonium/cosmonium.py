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


import os
import platform
import sys
from itertools import chain
from math import pi

from direct.showbase.PythonUtil import clamp
from direct.showbase.ShowBase import ShowBase
from direct.showbase.ShowBaseGlobal import globalClock
from direct.task.Task import Task
from direct.task.TaskManagerGlobal import taskMgr
from panda3d.core import (
    AntialiasAttrib,
    Camera,
    CullBinManager,
    Filename,
    LColor,
    NodePath,
    PandaSystem,
    PerspectiveLens,
    PStatClient,
    Texture,
    loadPrcFile,
    loadPrcFileData,
)

from . import cache, mesh, pstats, settings, version, workers
from .appstate import AppState
from .astro import tables as astro_tables
from .astro import units
from .astro.astro import abs_mag_to_lum
from .astro.frame import (
    AbsoluteReferenceFrame,
    AnchorReferenceFrame,
    BodyReferenceFrames,
    OrbitReferenceFrame,
    SynchroneReferenceFrame,
)
from .astro.units import J200_EclipticOrientation, J2000_Orientation
from .autopilot import AutoPilot
from .bodyclass import bodyClasses
from .camera.base import CameraController, CameraHolder
from .camera.fixed_controller import FixedCameraController
from .camera.follow_controller import FollowCameraController
from .camera.lookaround_controller import LookAroundCameraController
from .camera.track_controller import TrackCameraController
from .celestia import (
    asterisms_parser,
    boundaries_parser,
    cel_engine,
    cel_parser,
    dsc_parser,
    ssc_parser,
    star_parser,
    stc_parser,
)
from .celestia import textures as celestia_textures
from .celestia.cel_url import CelUrl
from .components.annotations.grid import Grid
from .controllers.base import MovementController
from .controllers.position import CartesianMovementController, SurfaceMovementController
from .debug import Debug
from .dircontext import defaultDirContext, init_default_context
from .engine.anchors import StellarAnchor
from .engine.c_settings import c_settings
from .engine.traversers import (
    FindClosestSystemTraverser,
    FindLightSourceTraverser,
    FindShadowCastersTraverser,
    UpdateTraverser,
)
from .events import EventsDispatcher
from .fonts import fontsManager
from .foundation import BaseObject
from .lights import GlobalLight, LightSources
from .nav import ControlNav, FreeNav, WalkNav
from .objects.stellarobject import StellarObject
from .objects.universe import Universe
from .opengl import OpenGLConfig
from .parsers.catalogsparser import load_catalogs
from .parsers.configparser import configParser
from .parsers.objectparser import ObjectYamlParser, universeYamlParser
from .parsers.parsers import register_parsers
from .parsers.yamlloader import YamlLoader
from .parsers.yamlparser import YamlModuleParser
from .pipeline.scenepipeline import BasicScenePipeline, ScenePipeline
from .pstats import pstat
from .rendering.axes import Axes
from .rendering.halos import Halos
from .rendering.labels import Labels
from .rendering.markers import Markers
from .rendering.orbits import Orbits
from .rendering.pointsset import PointsSetShapeObject
from .rendering.pointsset_adaptors import PassthroughPointsSetShapeAdaptor, RegionsPointsSetShapeAdaptor
from .rendering.pointsset_shapes import EmissivePointsSetShape, HaloPointsSetShape, ScaledEmissivePointsSetShape
from .scene.sceneanchor import SceneAnchorCollection
from .scene.scenemanager import (
    C_CameraHolder,
    DynamicSceneManager,
    RegionSceneManager,
    StaticSceneManager,
    remove_main_region,
)
from .scene.sceneworld import ObserverCenteredWorld, Worlds
from .ships import NoShip
from .spaceengine import textures as spaceengine_textures
from .sprites import ExpPointSprite, GaussianPointSprite
from .support.lang import LangManager
from .support.window_manager import WindowManager
from .timecal import Time
from .ui.gui import Gui
from .ui.mouse import Mouse
from .ui.splash import NoSplash, Splash
from .ui.windows.register import register_windows


class CosmoniumBase(ShowBase):
    def __init__(self, app_config):
        self.app_config = app_config
        self.observer = None  # TODO: For window_event below
        self.debug = Debug(self)
        self.wireframe = False
        self.wireframe_filled = False
        self.trigger_check_settings = True
        self.lang_manager = LangManager()
        self.window_manager = WindowManager(self)
        self.common_state = NodePath("<state>")
        # Overridden by the scene managers splitting the scene in depth regions
        self.common_state.set_shader_input("region_near_far", (0.0, 0.0))

        main_dir = app_config.main_dir
        init_default_context(main_dir)
        YamlModuleParser.context = defaultDirContext

        register_parsers()

        configParser.load()
        self.lang_manager.init_lang()
        self.print_info()
        self.panda_config()
        ShowBase.__init__(self, windowType='none')
        # Menus are still using aspect2d, however aspect2d is drawn before pixel2d,
        # so the menus are hidden under the rest of the pixel2d-based UI.
        # Re-parenting aspect2d to render2d moves it to the end of the render list.
        self.aspect2d.reparent_to(self.render2d)
        if not self.app_config.test_start:
            # TODO: Scene window should be opened after the splash window
            if settings.use_pbr or settings.use_inverse_z:
                self.pipeline = ScenePipeline(engine=self.graphics_engine)
            else:
                self.pipeline = BasicScenePipeline(engine=self.graphics_engine)
            self.pipeline.init()
            OpenGLConfig.check_opengl_config(self)
            self.print_display_info()
            self.window_manager.scale_default_size()
            # self.create_additional_display_regions()
            self.near_cam = None
        else:
            self.buttonThrowers = [NodePath('dummy')]
            self.camera = NodePath('dummy')
            self.cam = self.camera.attach_new_node(Camera('camera', PerspectiveLens()))
            self.camLens = self.cam.node().get_lens()
            settings.shader_version = OpenGLConfig.min_glsl_version

        # TODO: should find a better way than patching classes...
        BaseObject.context = self
        StellarObject.context = self
        YamlModuleParser.app = self
        MovementController.context = self

        self.setBackgroundColor(0, 0, 0, 1)
        self.disableMouse()
        cache.init_cache()
        self.register_events()

        self.common_state.setShaderAuto()

        workers.asyncTextureLoader = workers.AsyncTextureLoader(self)
        workers.syncTextureLoader = workers.SyncTextureLoader()
        taskMgr.setupTaskChain("background", frameSync=False, timeslicePriority=True)

        # Front to back bin is added between opaque and transparent
        CullBinManager.get_global_ptr().add_bin("front_to_back", CullBinManager.BT_front_to_back, 25)
        mesh.init_mesh_loader(main_dir)

    def panda_config(self):
        data = []
        OpenGLConfig.request_opengl_config(data)
        self.app_panda_config(data)
        data.append("text-encoding utf8")
        data.append("paste-emit-keystrokes #f")
        data.append("dpi-aware #t")
        # TODO: Still needed ?
        data.append("bounds-type box")
        data.append("sleep-precision 0.001")
        data.append("screenshot-extension {}".format(settings.screenshot_format))
        data.append("screenshot-filename %~p/{}".format(settings.screenshot_filename))
        if settings.win_fullscreen and settings.win_fs_width != 0 and settings.win_fs_height != 0:
            self.window_manager.request_fullscreen = True
            data.append("fullscreen %d" % settings.win_fullscreen)
            data.append("win-size %d %d" % (settings.win_fs_width, settings.win_fs_height))
        else:
            data.append("win-size %d %d" % (settings.win_width, settings.win_height))
        data.append("lens-far-limit %g" % settings.lens_far_limit)
        data.append("transform-cache 0")
        data.append("state-cache 0")
        loadPrcFileData("", '\n'.join(data))
        # TODO: Simplify prc file configuration
        settings.prc_file = self.app_config.prc_file
        if settings.prc_file is not None:
            config_file = settings.prc_file
            if not os.path.isabs(config_file):
                config_file = os.path.join(settings.config_dir, config_file)
            filename = Filename.from_os_specific(config_file)
            if filename.exists():
                print("Loading panda config", filename)
                loadPrcFile(filename)
            else:
                print("Panda config file", filename)

    def app_panda_config(self, data):
        pass

    def print_info(self):
        print("Cosmonium version: V" + version.version_str)
        print("Python version:", platform.python_version())
        print(
            "Panda version: %s (%s) by %s (%s)"
            % (
                PandaSystem.getVersionString(),
                PandaSystem.getGitCommit(),
                PandaSystem.getDistributor(),
                PandaSystem.getBuildDate(),
            )
        )
        print("Panda Systems:")
        for system in PandaSystem.get_global_ptr().get_systems():
            print("\t", system)
        print("Data type:", "double" if settings.use_double else 'float')

    def print_display_info(self):
        pipe = self.pipe
        if pipe is None:
            return
        zoom = pipe.display_zoom
        print("Display pipe:", pipe.get_type().name)
        print("Display zoom: {:.2f}".format(zoom))
        if settings.ui_scale_dpi_aware:
            print("UI scale: {:.2f} (display zoom)".format(zoom))
        else:
            print("UI scale: {:.2f} (custom)".format(settings.custom_ui_scale))
        if settings.point_scale_dpi_aware:
            print("Point scale: {:.2f} (display zoom)".format(zoom))
        else:
            print("Point scale: {:.2f} (custom)".format(settings.custom_point_scale))

    def create_additional_display_regions(self):
        pass

    def register_events(self):
        if not self.app_config.test_start:
            self.accept(self.win.getWindowEvent(), self.window_event)
        self.accept('panic-deactivate-gsg', self.gsg_failure)

    def gsg_failure(self, event):
        print("Internal error detected, see output.log for more details")
        self.userExit()

    def get_fullscreen_sizes(self):
        return self.window_manager.get_fullscreen_sizes()

    def toggle_fullscreen(self):
        self.window_manager.toggle_fullscreen()

    def window_event(self, window):
        self.window_manager.window_event(window)

    def connect_pstats(self):
        PStatClient.connect()

    def toggle_wireframe(self):
        self.common_state.clear_render_mode()
        if self.wireframe_filled:
            self.wireframe_filled = False
            self.wireframe = False
        self.wireframe = not self.wireframe
        if self.wireframe:
            self.common_state.set_render_mode_wireframe()

    def toggle_filled_wireframe(self):
        self.common_state.clear_render_mode()
        if self.wireframe:
            self.wireframe = False
            self.wireframe_filled = False
        self.wireframe_filled = not self.wireframe_filled
        if self.wireframe_filled:
            self.common_state.set_render_mode_filled_wireframe(settings.wireframe_fill_color)

    def toggle_stereoscopic_framebuffer(self):
        settings.stereoscopic_framebuffer = not settings.stereoscopic_framebuffer
        if settings.stereoscopic_framebuffer:
            settings.red_blue_stereo = False
            settings.side_by_side_stereo = False
        configParser.save()

    def toggle_red_blue_stereo(self):
        settings.red_blue_stereo = not settings.red_blue_stereo
        if settings.red_blue_stereo:
            settings.stereoscopic_framebuffer = False
            settings.side_by_side_stereo = False
        configParser.save()

    def toggle_side_by_side_stereo(self):
        settings.side_by_side_stereo = not settings.side_by_side_stereo
        if settings.side_by_side_stereo:
            settings.red_blue_stereo = False
            settings.stereoscopic_framebuffer = False
        configParser.save()

    def toggle_swap_eyes(self):
        settings.stereo_swap_eyes = not settings.stereo_swap_eyes
        configParser.save()

    def save_screenshot(self, filename=None):
        if filename is not None:
            # Explicit filename
            if self.screenshot(namePrefix=Filename.from_os_specific(filename), defaultFilename=False) is not None:
                print("Saving screenshot into", filename)
            else:
                print("Could not save", filename)
        elif settings.screenshot_path is not None:
            filename = self.screenshot(namePrefix=settings.screenshot_path)
            if filename is not None:
                print("Saving screenshot into", filename)
            else:
                print("Could not save filename")
                if self.gui is not None:
                    self.gui.update_info("Could not save filename", duration=1.0, fade=1.0)
        else:
            self.gui.update_info(_("Screenshot not saved"), duration=0.5, fade=1.0)
            self.messenger.send("gui-show-select-screenshots")

    def set_screenshots_path(self, path):
        settings.screenshot_path = path
        self.save_settings()


class Cosmonium(CosmoniumBase):
    FREE_NAV = 0
    WALK_NAV = 1
    CONTROL_NAV = 2

    def __init__(self, app_config):
        CosmoniumBase.__init__(self, app_config)

        fontsManager.register_fonts(defaultDirContext.find_font('dejavu'))
        fontsManager.register_fonts(defaultDirContext.find_font('fontawesome'))
        fontsManager.register_fonts(defaultDirContext.find_font('materialdesign'))

        self.update_id = 0
        self.patch = None
        self.selected = None
        self.follow = None
        self.sync = None
        self.track = None
        self.home = None
        self.focused_objects = set()
        self.old_focused_objects = set()
        self.fly = False
        self.nav_controllers = []
        self.nav = None
        self.gui = None
        self.old_visibles = set()
        self.visibles = set()
        self.becoming_visibles = set()
        self.no_longer_visibles = set()
        self.old_resolved = set()
        self.resolved = set()
        self.becoming_resolved = set()
        self.no_longer_resolved = set()
        self.global_light_sources = []
        self.axes = Axes()
        self.orbits = Orbits()
        self.halos = Halos()
        self.shadow_casters = set()
        self.shadows = {}
        self.nearest_system = None
        self.nearest_body = None
        self.hdr = 0
        self.observer = None
        self.time = Time()
        self.current_sequence = None
        self.autopilot = None
        self.oid_texture = None
        self.camera_controllers = []
        self.camera_controller = None
        self.body_controllers = []
        self.ships = []
        self.ship = None

        if self.app_config.test_start:
            self.near_cam = None

        self.init_c_settings()

        # initialize texture parsers
        celestia_textures.init()
        spaceengine_textures.init()
        # initialize orbits and rotations elements DB
        astro_tables.init()

        self.worlds = Worlds()
        self.universe = Universe(100 * units.GLy)
        self.background = ObserverCenteredWorld("background", background=True)
        self.worlds.add_world(self.background)
        self.labels = Labels()
        self.markers = Markers()

        print("Use color picking:", settings.color_picking)
        if settings.color_picking:
            self.oid_texture = Texture()
            self.oid_texture.setup_2d_texture(
                settings.win_width, settings.win_height, Texture.T_unsigned_byte, Texture.F_rgba8
            )
            self.oid_texture.set_clear_color(LColor(0, 0, 0, 0))
            self.common_state.set_shader_input("oid_store", self.oid_texture)
        else:
            self.oid_texture = None
        self.observer = CameraHolder()
        self.autopilot = AutoPilot(self)
        self.mouse = Mouse(self, self.oid_texture)
        if self.near_cam is not None:
            self.observer.add_linked_cam(self.near_cam)

        self.add_camera_controller(FixedCameraController())
        self.add_camera_controller(TrackCameraController())
        self.add_camera_controller(LookAroundCameraController())
        self.add_camera_controller(FollowCameraController())
        self.observer.init()
        if C_CameraHolder is not None:
            self.c_camera_holder = C_CameraHolder(self.observer.anchor, self.observer.camera_np, self.observer.lens)
        else:
            self.c_camera_holder = self.observer

        self.add_nav_controller(FreeNav())
        self.add_nav_controller(WalkNav())
        self.add_nav_controller(ControlNav())

        ship = NoShip()
        self.add_ship(ship)

        self.splash = Splash() if not self.app_config.test_start else NoSplash()

        if not settings.sync_data_load:
            self.async_start = workers.AsyncMethod("async_start", self, self.load_task, self.configure_scene)
        else:
            self.load_task()
            self.configure_scene()

    def load_task(self):
        self.init_universe()

        self.load_universe()

        self.splash.set_text("Building tree...")
        print("Building tree")
        self.universe.rebuild()
        # self.universe.octree.print_summary()
        # self.universe.octree.print_stats()

        self.home = self.universe.find_by_path(self.app_config.default_home)
        if self.home is None:
            print("Could not find home object", self.app_config.default_home)
        self.splash.set_text("Done")

    def configure_scene(self):
        # Force frame update to render the last status of the splash screen
        self.graphicsEngine.render_frame()
        self.splash.close()

        if self.gui is None:
            self.gui = Gui(self.app_config, self, self.time, self.observer, self.mouse, self.autopilot)

        # Load the key bindings for the camera and navigation controllers
        camera_entries = ((camera, self.gui.camera_bindings_config) for camera in self.camera_controllers)
        nav_entries = ((nav, self.gui.nav_bindings_config) for nav in self.nav_controllers)
        for controller, bindings_config in (*camera_entries, *nav_entries):
            if not controller.actions:
                continue
            bindings = bindings_config.get(controller.get_id())
            if bindings is not None:
                controller.set_bindings(bindings, self.gui.ui_config_file)
            else:
                print("No key bindings defined for", controller.get_id())

        # TODO: Temporarily until event registration is split up between each class
        self.events_dispatcher = EventsDispatcher(self, self.time, self.observer, self.autopilot, self.gui, self.debug)
        EventsDispatcher.register_instance(self.events_dispatcher)

        register_windows()

        if not self.app_config.test_start:
            self.gui.maybe_show_first_run_tips()

        # Use the first of each controllers as default
        self.set_nav(self.nav_controllers[0])
        self.set_ship(self.ships[0])
        self.set_camera_controller(self.camera_controllers[0])

        self.nav.register_events(self)
        self.gui.register_events(self)

        self.scene_manager = None
        if not self.app_config.test_start:
            print("Using scene manager '{}'".format(settings.scene_manager))
            if settings.scene_manager == 'static':
                self.scene_manager = StaticSceneManager(self.render)
            elif settings.scene_manager == 'dynamic':
                self.scene_manager = DynamicSceneManager(self.render)
            elif settings.scene_manager == 'region':
                self.scene_manager = RegionSceneManager()
            else:
                print("ERROR: Unknown scene manager {}".format(settings.scene_manager))
            remove_main_region(self.cam)
            self.scene_manager.scale = settings.scale
            self.scene_manager.init_camera(self.c_camera_holder, self.cam)
            self.pipeline.create()
            self.pipeline.set_scene_manager(self.scene_manager)
        else:
            self.scene_manager = DynamicSceneManager(self.render)
            self.scene_manager.init_camera(self.c_camera_holder, self.cam)

        if settings.render_sprite_points:
            if settings.point_scale_dpi_aware and not self.app_config.test_start:
                screen_point_scale = self.pipe.display_zoom
            else:
                screen_point_scale = settings.custom_point_scale
            if settings.use_multisampling and settings.multisamples > 0:
                screen_point_scale *= 2
            if settings.use_pbr:
                self.point_sprite = GaussianPointSprite(size=16, fwhm=8)
                if self.scene_manager.has_regions():
                    points_shape = RegionsPointsSetShapeAdaptor(
                        EmissivePointsSetShape, has_size=True, has_oid=True, screen_scale=screen_point_scale
                    )
                else:
                    points_shape = PassthroughPointsSetShapeAdaptor(
                        EmissivePointsSetShape(has_size=True, has_oid=True, screen_scale=screen_point_scale)
                    )
                self.pointset = PointsSetShapeObject(points_shape, use_sprites=True, sprite=self.point_sprite)
                self.haloset = None
            else:
                self.point_sprite = GaussianPointSprite(size=16, fwhm=8)
                self.halos_sprite = ExpPointSprite(size=256, max_value=0.6)
                if self.scene_manager.has_regions():
                    points_shape = RegionsPointsSetShapeAdaptor(
                        ScaledEmissivePointsSetShape, has_size=True, has_oid=True, screen_scale=screen_point_scale
                    )
                else:
                    points_shape = PassthroughPointsSetShapeAdaptor(
                        ScaledEmissivePointsSetShape(has_size=True, has_oid=True, screen_scale=screen_point_scale)
                    )
                self.pointset = PointsSetShapeObject(points_shape, use_sprites=True, sprite=self.point_sprite)
                if self.scene_manager.has_regions():
                    points_shape = RegionsPointsSetShapeAdaptor(
                        HaloPointsSetShape, has_size=True, has_oid=True, screen_scale=screen_point_scale
                    )
                else:
                    points_shape = PassthroughPointsSetShapeAdaptor(
                        HaloPointsSetShape(has_size=True, has_oid=True, screen_scale=screen_point_scale)
                    )
                self.haloset = PointsSetShapeObject(
                    points_shape, use_sprites=True, sprite=self.halos_sprite, background=settings.halo_depth
                )
            self.pointset.configure(self.scene_manager)
            if self.haloset is not None:
                self.haloset.configure(self.scene_manager)

        self.common_state.setAntialias(AntialiasAttrib.MMultisample)
        self.setFrameRateMeter(False)

        self.set_ambient(settings.global_ambient)

        self.equatorial_grid = Grid("Equatorial", J2000_Orientation, LColor(0.28, 0.28, 0.38, 1))
        self.background.add_component(self.equatorial_grid)
        self.equatorial_grid.set_shown(settings.show_equatorial_grid)

        self.ecliptic_grid = Grid("Ecliptic", J200_EclipticOrientation, LColor(0.28, 0.28, 0.38, 1))
        self.background.add_component(self.ecliptic_grid)
        self.ecliptic_grid.set_shown(settings.show_ecliptic_grid)

        self.time.set_current_date()

        for controller in self.body_controllers:
            controller.init()

        # self.universe.first_update()
        self.camera_controller.update(self.time.time_full, 0)
        # self.universe.first_update_obs(self.observer)
        self.window_event(None)

        self.taskMgr.add(self.main_update_task, "main-update-task", sort=settings.main_update_task_sort)
        self.taskMgr.add(self.update_lod_task, "update_lod-task", sort=settings.update_lod_task_sort)
        self.taskMgr.add(self.update_instances_task, "update-instances-task", sort=settings.update_instances_task_sort)

        self.main_update_task(None)
        self.start_universe()
        if self.app_config.test_start:
            # TODO: this is where the tests should be inserted
            print("Tests done.")
            self.userExit()

    def app_panda_config(self, data):
        icon = defaultDirContext.find_texture('cosmonium.ico')
        data.append("icon-filename %s" % icon)
        data.append("window-title Cosmonium")

    def find_celestia_data(self):
        self.celestia_data = None
        for path in self.app_config.celestia_data_list:
            if os.path.isdir(path):
                self.celestia_data = path
                break
        if self.celestia_data is None:
            print("Could not find Celestia installation")
            sys.exit(1)
        else:
            print("Celestia data found at", self.celestia_data)
        defaultDirContext.add_path('textures', self.celestia_data + '/textures/lores')
        defaultDirContext.add_path('textures', self.celestia_data + '/textures/medres')
        defaultDirContext.add_path('textures', self.celestia_data + '/textures/hires')
        defaultDirContext.add_path('models', self.celestia_data + '/models')
        defaultDirContext.add_path('data', self.celestia_data + '/data')
        defaultDirContext.add_path('scripts', self.celestia_data + '/scripts')
        defaultDirContext.add_path('scripts', self.celestia_data)

    def init_universe(self):
        pass

    def load_universe_celestia(self):
        self.find_celestia_data()
        if len(self.app_config.celestia_support) > 0:
            parser = ObjectYamlParser()
            universeYamlParser.set_universe(self.universe)
            for support in self.app_config.celestia_support:
                self.load_file(parser, support)
        names = star_parser.load_names(self.app_config.celestia_stars_names, defaultDirContext)
        if self.app_config.celestia_stars_catalog is not None:
            if self.app_config.celestia_stars_catalog.endswith('.dat'):
                star_parser.load_bin(self.app_config.celestia_stars_catalog, names, self.universe, defaultDirContext)
            else:
                star_parser.load_text(self.app_config.celestia_stars_catalog, names, self.universe, defaultDirContext)
        stc_parser.load(self.app_config.celestia_stc, self.universe, defaultDirContext)
        ssc_parser.load(self.app_config.celestia_ssc, self.universe, defaultDirContext)
        asterisms_parser.load(self.app_config.celestia_asterisms, self.background, defaultDirContext)
        boundaries_parser.load(self.app_config.celestia_boundaries, self.background, defaultDirContext)
        # dsc_parser.load(self.celestia_dsc, self.universe, defaultDirContext)

    def load_file(self, parser, path):
        lower = path.lower()
        if lower.endswith('.yaml') or lower.endswith('.yml'):
            parser.load_and_parse(path)
        elif lower.endswith('.ssc'):
            ssc_parser.load(path, self.universe)
        elif lower.endswith('.stc'):
            stc_parser.load(path, self.universe)
        elif lower.endswith('.dsc'):
            dsc_parser.load(path, self.universe)

    def load_dir(self, parser, path):
        for entry in os.listdir(path):
            entry_path = os.path.join(path, entry)
            if os.path.isdir(entry_path):
                self.load_dir(parser, entry_path)
            else:
                self.load_file(parser, entry_path)

    def load_universe_cosmonium(self):
        locale = defaultDirContext.find_file('main', 'data/locale')
        YamlModuleParser.set_translation(self.lang_manager.load_lang('main', locale))
        universeYamlParser.set_universe(self.universe)
        parser = ObjectYamlParser()
        common_data = YamlLoader.load_file(self.app_config.common)
        parser.decode_objects_list(common_data)
        main_data = YamlLoader.load_file(self.app_config.main)
        parser.decode_objects_list(main_data, parent=self.background)
        for extra in self.app_config.extra:
            if os.path.isdir(extra):
                self.load_dir(parser, extra)
            else:
                self.load_file(parser, extra)

    def load_universe(self):
        load_catalogs(self.app_config.catalogs)
        if self.app_config.celestia:
            self.load_universe_celestia()
        else:
            self.load_universe_cosmonium()
        if self.app_config.default_home is None:
            self.app_config.default_home = _("Sol")

    def start_universe(self):
        running = False
        if self.app_config.script is not None:
            if self.app_config.script.startswith('cel://'):
                self.load_cel_url(self.app_config.script)
                running = True
            else:
                settings.debug_jump = False
                print("Running", self.app_config.script)
                running = self.load_and_run_script(self.app_config.script)
        if not running:
            if self.app_config.default_target is None:
                self.app_config.default_target = _("Earth")
            anchor = self.universe.find_by_path(self.app_config.default_target)
            if anchor:
                self.select_anchor(anchor)
                self.autopilot.navigation.go_to_front(duration=0.0)
            self.gui.update_info(_("Welcome to Cosmonium!"))

    def add_controller(self, controller):
        self.body_controllers.append(controller)

    def create_additional_display_regions(self):
        self.near_dr = self.win.make_display_region()
        self.near_dr.set_sort(1)
        self.near_dr.set_clear_depth_active(True)
        near_cam_node = Camera('nearcam')
        self.near_cam = self.camera.attach_new_node(near_cam_node)
        self.near_dr.setCamera(self.near_cam)
        self.near_cam.node().set_camera_mask(BaseObject.NearCameraFlag)
        self.near_cam.node().get_lens().set_near_far(units.m / self.scene_manager.scale, float('inf'))

    def add_camera_controller(self, camera_controller):
        self.camera_controllers.append(camera_controller)

    def get_camera_controller(self, camera_id):
        for camera_controller in self.camera_controllers:
            if camera_id == camera_controller.get_id():
                return camera_controller
        return None

    def set_camera_controller(self, camera_controller):
        if camera_controller.require_target():
            if self.track is None:
                self.track = self.selected
            if self.track is None:
                return
        if self.camera_controller is not None:
            position = self.camera_controller.get_local_position()
            rotation = self.camera_controller.get_local_orientation()
            self.camera_controller.deactivate()
        else:
            position = None
            rotation = None
        self.camera_controller = camera_controller
        print("Switching camera to", self.camera_controller.get_name())
        if camera_controller.require_target():
            self.camera_controller.set_target(self.track)
        self.camera_controller.activate(self.observer, self.ship.anchor)
        if position is not None and rotation is not None:
            self.camera_controller.set_local_position(position)
            self.camera_controller.set_local_orientation(rotation)
        if self.ship is not None:
            self.camera_controller.set_camera_hints(**self.ship.get_camera_hints())
        self.nav.set_camera_controller(camera_controller)
        self.autopilot.set_camera_controller(self.camera_controller)

    def set_default_camera_controller(self):
        for camera_controller in self.camera_controllers:
            if self.ship.supports_camera_mode(camera_controller.camera_mode):
                self.set_camera_controller(camera_controller)
                break
        else:
            print("ERROR: No camera controller supported by this ship")

    def add_ship(self, ship):
        self.ships.append(ship)

    def get_ship(self, name):
        name = name.lower()
        for ship in self.ships:
            if name == ship.get_name().lower():
                return ship
        return None

    def set_ship(self, ship):
        if self.ship is not None:
            self.worlds.remove_world(self.ship)
            self.autopilot.set_controller(None)
            self.nav.set_controller(None)
            self.camera_controller.set_reference_anchor(None)
        old_ship = self.ship
        self.ship = ship
        print("Switching ship to", self.ship.get_name())
        if self.ship is not None:
            self.worlds.add_world(self.ship)
            self.autopilot.set_controller(CartesianMovementController(self.ship.anchor))
            self.nav.set_controller(CartesianMovementController(self.ship.anchor))
            if old_ship is not None:
                self.ship.anchor.copy(old_ship.anchor)
            if self.camera_controller is not None:
                if self.ship.supports_camera_mode(self.camera_controller.camera_mode):
                    self.camera_controller.set_reference_anchor(self.ship.anchor)
                    self.camera_controller.set_camera_hints(**self.ship.get_camera_hints())
                else:
                    # Current camera controller is not supported by the ship, switch to the first one supported
                    for camera_controller in self.camera_controllers:
                        if self.ship.supports_camera_mode(camera_controller.camera_mode):
                            # Apply the current camera controller to be able to switch
                            self.camera_controller.set_reference_anchor(self.ship.anchor)
                            self.set_camera_controller(camera_controller)
                            break
                    else:
                        print("ERROR: No camera controller supported by this ship")

    def add_nav_controller(self, nav_controller):
        self.nav_controllers.append(nav_controller)

    def get_nav_controller(self, nav_id):
        for nav in self.nav_controllers:
            if nav_id == nav.get_id():
                return nav
        return None

    def set_nav(self, nav, target=None, controller=None):
        if nav.require_target() and target is None:
            return
        if nav.require_controller() and controller is None:
            return
        if controller is None and self.ship is not None:
            controller = CartesianMovementController(self.ship.anchor)
        if self.nav is not None:
            self.nav.remove_events(self)
        self.nav = nav
        if self.nav is not None:
            self.nav.init(self, self.observer, self.camera_controller, controller)
            self.nav.register_events(self)
            if nav.require_target():
                self.nav.set_target(target)
            if nav.require_controller():
                nav.set_controller(controller)
            self.gui.set_nav(nav)
            print("Switching navigation controller to", self.nav.get_name())

    def toggle_fly_mode(self):
        if not self.fly:
            if self.selected is not None:
                print("Fly mode")
                self.fly = True
                self.follow = None
                self.sync = None
                self.set_nav(self.nav_controllers[self.WALK_NAV], target=self.selected)
        else:
            print("Free mode")
            self.fly = False
            self.set_nav(self.nav_controllers[self.FREE_NAV])

    def save_screenshot_no_annotation(self):
        if settings.screenshot_path is not None:
            state = self.gui.hide_with_state()
            self.scene_manager.set_camera_mask(BaseObject.DefaultCameraFlag)
            self.graphicsEngine.render_frame()
            filename = self.screenshot(namePrefix=settings.screenshot_path)
            self.gui.show_with_state(state)
            self.scene_manager.set_camera_mask(BaseObject.DefaultCameraFlag | BaseObject.AnnotationCameraFlag)
            if filename is not None:
                print("Saving screenshot without annotation into", filename)
            else:
                print("Could not save filename")
        else:
            self.gui.update_info(_("Screenshot not saved"), duration=0.5, fade=1.0)
            self.gui.show_select_screenshots()

    def escape_dispatch(self):
        if len(self.gui.window_manager.open_windows) != 0:
            window = self.gui.window_manager.open_windows.pop()
            window.hide()
        else:
            self.reset_all()

    def select_anchor(self, anchor):
        if self.selected == anchor:
            return
        if self.selected is not None:
            print("Deselect", self.selected.get_name())
            self.orbits.set_selected(self.selected, False)
        if anchor is not None:
            print("Select", anchor.get_name())
            self.update_extra(anchor)
            self.orbits.set_selected(anchor, True)
        self.selected = anchor
        if self.fly:
            # Disable fly mode when changing body
            self.toggle_fly_mode()

    def select_home(self):
        self.select_anchor(self.home)

    def reset_nav(self):
        print("Reset nav")
        self.follow = None
        self.ship.anchor.set_frame(AbsoluteReferenceFrame())
        self.observer.set_frame(AbsoluteReferenceFrame())
        self.sync = None
        if self.fly:
            # Disable fly mode when changing body
            self.toggle_fly_mode()
        if self.track is not None:
            self.track = None
            self.set_default_camera_controller()
        self.autopilot.reset()

    def center_on_object(self, target=None, duration=None, cmd=True, proportional=True):
        if target is None and self.selected is not None:
            target = self.selected
        self.camera_controller.center_on_object(target, duration, cmd, proportional)

    def select_or_center(self):
        anchor = self.mouse.get_over()
        if anchor is not None and self.selected == anchor:
            self.center_on_object(anchor)
            return
        self.select_anchor(anchor)

    def run_script(self, sequence):
        if self.current_sequence is not None:
            self.current_sequence.pause()
        self.current_sequence = sequence
        if self.current_sequence is not None:
            self.current_sequence.start()
        return self.current_sequence is not None

    def load_and_run_script(self, script_path):
        script = cel_parser.load(script_path, defaultDirContext)
        running = self.run_script(cel_engine.build_sequence(self, script))
        return running

    def reset_script(self):
        if self.current_sequence is not None:
            self.current_sequence.pause()
            self.current_sequence = None

    def load_cel_url(self, url):
        print("Loading", url)
        state = None
        cel_url = CelUrl()
        if cel_url.parse(url):
            state = cel_url.convert_to_state(self)
        if state is not None:
            state.apply_state(self)
        else:
            print("Invalid cel://")
            self.gui.update_info("Invalid URL...")

    def save_celurl(self):
        state = AppState()
        state.save_state(self)
        cel_url = CelUrl()
        cel_url.store_state(self, state)
        url = cel_url.encode()
        self.gui.clipboard.copy_to(url)
        print(url)

    def load_celurl(self):
        url = self.gui.clipboard.copy_from()
        if url is None or url == '':
            return
        print(url)
        state = None
        cel_url = CelUrl()
        if cel_url.parse(url):
            state = cel_url.convert_to_state(self)
        if state is not None:
            state.apply_state(self)
        else:
            print("Invalid URL: '%s'" % url)
            self.gui.update_info(_("Invalid URL..."))

    def reset_all(self):
        self.gui.update_info("Cancel", duration=0.5, fade=1.0)
        self.reset_nav()
        self.reset_script()

    def update_settings(self):
        self.trigger_check_settings = True
        self.save_settings()

    def save_settings(self):
        configParser.save()

    def set_limit_magnitude(self, mag):
        settings.lowest_app_magnitude = min(16.0, max(0.0, mag))
        print("Magnitude limit:  %.1f" % settings.lowest_app_magnitude)
        self.gui.update_info(_("Magnitude limit:  %.1f") % settings.lowest_app_magnitude, duration=0.5, fade=1.0)
        self.save_settings()

    def incr_limit_magnitude(self, incr):
        self.set_limit_magnitude(settings.lowest_app_magnitude + incr)

    def incr_exposure(self, incr):
        self.pipeline.incr_exposure(incr)

    def toggle_orbits(self):
        settings.show_orbits = not settings.show_orbits
        self.update_settings()

    def toggle_labels(self):
        settings.show_labels = not settings.show_labels
        self.update_settings()

    def toggle_clouds(self):
        settings.show_clouds = not settings.show_clouds
        self.update_settings()

    def toggle_atmosphere(self):
        settings.show_atmospheres = not settings.show_atmospheres
        self.update_settings()

    def toggle_rotation_axis(self):
        settings.show_rotation_axis = not settings.show_rotation_axis
        self.update_settings()

    def toggle_reference_axis(self):
        settings.show_reference_axis = not settings.show_reference_axis
        self.update_settings()

    def set_grid_equatorial(self, status):
        settings.show_equatorial_grid = status
        self.equatorial_grid.set_shown(status)
        configParser.save()

    def toggle_grid_equatorial(self):
        self.set_grid_equatorial(not settings.show_equatorial_grid)

    def set_grid_ecliptic(self, status):
        settings.show_ecliptic_grid = status
        self.ecliptic_grid.set_shown(status)
        configParser.save()

    def toggle_grid_ecliptic(self):
        self.set_grid_ecliptic(not settings.show_ecliptic_grid)

    def toggle_asterisms(self):
        settings.show_asterisms = not settings.show_asterisms
        self.update_settings()

    def toggle_boundaries(self):
        settings.show_boundaries = not settings.show_boundaries
        self.update_settings()

    def toggle_body_class(self, body_class):
        bodyClasses.toggle_show(body_class)
        self.update_settings()

    def show_label(self, body_class):
        bodyClasses.show_label(body_class)
        self.update_settings()

    def hide_label(self, body_class):
        bodyClasses.hide_label(body_class)
        self.update_settings()

    def toggle_label(self, body_class):
        bodyClasses.toggle_show_label(body_class)
        self.update_settings()

    def mark_selected(self, color=None, size=None, symbol=None, label='', occludable=True):
        if self.selected is not None:
            self.markers.mark(self.selected, color=color, size=size, symbol=symbol, label=label, occludable=occludable)

    def unmark_selected(self):
        if self.selected is not None:
            self.markers.unmark(self.selected)

    def unmark_all(self):
        self.markers.unmark_all()

    def show_orbit(self, body_class):
        print("Show orbit", body_class)
        bodyClasses.show_orbit(body_class)
        self.update_settings()

    def hide_orbit(self, body_class):
        print("Show orbit", body_class)
        bodyClasses.hide_orbit(body_class)
        self.update_settings()

    def toggle_orbit(self, body_class):
        print("Toggle orbit", body_class)
        bodyClasses.toggle_show_orbit(body_class)
        self.update_settings()

    def select_planet(self, name):
        order = int(name)
        to_select = None
        nearest_system = self.nearest_system
        if nearest_system is not None:
            if nearest_system.is_system() and nearest_system.primary is not None:
                if order > 0:
                    to_select = nearest_system.find_nth_child(order)
                else:
                    to_select = nearest_system
            elif nearest_system.is_system():
                if order > 0:
                    order -= 1
                    to_select = nearest_system.find_nth_child(order)
                else:
                    to_select = nearest_system
            else:
                if order == 0:
                    to_select = nearest_system
        if to_select is not None:
            if to_select.is_system() and to_select.primary is not None:
                to_select = to_select.primary
            self.select_anchor(to_select)

    def go_home(self):
        self.select_anchor(self.home)

    def set_ambient(self, ambient):
        settings.global_ambient = clamp(ambient, 0.0, 1.0)
        if settings.use_srgb:
            corrected_ambient = pow(settings.global_ambient, 2.2)
        else:
            corrected_ambient = settings.global_ambient
        settings.corrected_global_ambient = corrected_ambient
        print("Ambient light level:  %.2f" % settings.global_ambient)
        self.gui.update_info("Ambient light level:  %.2f" % settings.global_ambient, duration=0.5, fade=1.0)
        self.common_state.set_shader_input("global_ambient", settings.corrected_global_ambient)
        configParser.save()

    def incr_ambient(self, ambient_incr):
        self.set_ambient(settings.global_ambient + ambient_incr)

    def follow_selected(self):
        self.follow_anchor(self.selected)

    def follow_anchor(self, anchor):
        self.follow = anchor
        self.sync = None
        if self.follow is not None:
            print("Follow", anchor.get_name())
            if anchor.has_orbit():
                self.ship.anchor.set_frame(OrbitReferenceFrame(anchor))
                self.update_extra(anchor)
                self.observer.set_frame(OrbitReferenceFrame(anchor))
            else:
                self.ship.anchor.set_frame(AnchorReferenceFrame(anchor))
                self.update_extra(anchor)
                self.observer.set_frame(AnchorReferenceFrame(anchor))
        else:
            self.ship.anchor.set_frame(AbsoluteReferenceFrame())
            self.observer.set_frame(AbsoluteReferenceFrame())
        if self.fly:
            # Disable fly mode when changing body
            self.toggle_fly_mode()

    def sync_selected(self):
        self.sync_anchor(self.selected)

    def sync_anchor(self, anchor):
        self.sync = anchor
        self.follow = None
        if self.sync is not None:
            print("Sync", anchor.get_name())
            if anchor.has_rotation():
                self.ship.anchor.set_frame(SynchroneReferenceFrame(anchor))
                self.update_extra(anchor)
                self.observer.set_frame(SynchroneReferenceFrame(anchor))
            else:
                self.ship.anchor.set_frame(AnchorReferenceFrame(anchor))
                self.update_extra(anchor)
                self.observer.set_frame(AnchorReferenceFrame(anchor))
        else:
            self.ship.anchor.set_frame(AbsoluteReferenceFrame())
            self.observer.set_frame(AbsoluteReferenceFrame())
        if self.fly:
            # Disable fly mode when changing body
            self.toggle_fly_mode()

    def track_selected(self):
        self.track_anchor(self.selected)

    def track_anchor(self, anchor):
        if anchor is not None:
            for camera_controller in self.camera_controllers:
                if camera_controller.camera_mode == CameraController.TRACK:
                    print("Track", anchor.get_name())
                    self.track = anchor
                    self.set_camera_controller(camera_controller)
                    break
            else:
                print("ERROR: Can not find track camera")
        else:
            self.track = None
            self.set_default_camera_controller()

    def toggle_track_selected(self):
        if self.track is not None:
            self.track_anchor(None)
        elif self.selected is not None:
            self.track_anchor(self.selected)

    def control_selected(self):
        if self.selected is None:
            return
        print("Can not take control")
        return
        mover = SurfaceMovementController(self.selected.body)
        print("Take control")
        self.fly = True
        self.follow = None
        self.sync = None
        self.set_nav(self.nav_controllers[self.CONTROL_NAV], controller=mover)

    def set_surface(self, body, surface_name):
        if body is None and self.selected is not None:
            body = self.selected.body
        if body is not None:
            surface = body.find_surface(surface_name)
            if surface is not None:
                body.set_surface(surface)
            else:
                print("ERROR: surface '{}' not found".format(surface_name))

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
            c_settings.min_body_size = settings.min_body_size
            c_settings.min_point_size = settings.min_point_size
            c_settings.min_mag_scale = settings.min_mag_scale
            c_settings.mag_pixel_scale = settings.mag_pixel_scale
            c_settings.max_app_magnitude = settings.max_app_magnitude
            c_settings.smallest_glare_mag = settings.smallest_glare_mag
            c_settings.mouse_click_collision_bit = settings.mouse_click_collision_bit

    def update_c_settings(self):
        if c_settings is not None:
            c_settings.lowest_app_magnitude = settings.lowest_app_magnitude
        if self.c_camera_holder is not None:
            self.c_camera_holder.cos_fov2 = self.observer.cos_fov2

    def update_worlds(self, time, dt):
        self.worlds.update(time, dt, self.update_id, self.observer)

    @pstat
    def update_universe(self, time, dt):
        lowest_radiance = (
            abs_mag_to_lum(settings.lowest_app_magnitude)
            * units.L0
            / (4 * pi * units.abs_mag_distance * units.abs_mag_distance / units.m / units.m)
        )
        traverser = UpdateTraverser(time, self.observer.anchor, lowest_radiance, self.update_id)
        self.universe.anchor.traverse(traverser)
        self.visibles = sorted(traverser.get_collected(), key=lambda v: v.z_distance)
        self.controllers_to_update = []
        for controller in self.body_controllers:
            if controller.should_update(time, dt):
                controller.update(time, dt)
                self.controllers_to_update.append(controller)
        # TODO: Should be done in update_extra
        # if self.selected is not None:
        #    self.selected.calc_height_under(self.observer.get_local_position())
        for controller in self.controllers_to_update:
            controller.update_obs(self.observer.anchor)
        for controller in self.controllers_to_update:
            controller.check_visibility(self.observer.anchor.frustum, self.observer.anchor.pixel_size)

    @pstat
    def find_global_light_sources(self):
        lowest_radiance = (
            abs_mag_to_lum(-10)
            * units.L0
            / (4 * pi * units.abs_mag_distance * units.abs_mag_distance / units.m / units.m)
        )
        traverser = FindLightSourceTraverser(lowest_radiance, self.observer.get_absolute_position())
        self.universe.anchor.traverse(traverser)
        self.global_light_sources = sorted(traverser.get_collected(), key=lambda x: x._intrinsic_luminosity)
        # print("LIGHTS", list(map(lambda x: x.body.get_name(), self.global_light_sources)))

    def _find_extra(self, update_list, to_add):
        if to_add is None:
            return
        if to_add.has_orbit():
            # TODO: There should be a mechanism to retrieve them
            if isinstance(to_add.orbit.frame, BodyReferenceFrames):
                self._find_extra(update_list, to_add.orbit.frame.anchor)
        if to_add.has_rotation():
            if isinstance(to_add.rotation.frame, BodyReferenceFrames):
                self._find_extra(update_list, to_add.rotation.frame.anchor)
        if to_add.has_frame():
            if isinstance(to_add.frame, BodyReferenceFrames):
                self._find_extra(update_list, to_add.frame.anchor)
        if to_add not in update_list:
            update_list.append(to_add)

    def update_extra(self, *args):
        update_list = []
        # TODO: temporary
        for anchor in args:
            if anchor is None:
                continue
            self._find_extra(update_list, anchor)
        for anchor in update_list:
            anchor.update(self.time.time_full, self.update_id)
        return update_list

    def update_extra_observer(self, update_list):
        for anchor in update_list:
            anchor.update_observer(self.observer.anchor, self.update_id)
            anchor.update_id = self.update_id

    def add_focused_object(self, anchor):
        if anchor is not None:
            self.focused_objects.add(anchor)
            # A focused object keeps its surface even when not resolved
            anchor.body.set_focused(True)
            try:
                self.old_focused_objects.remove(anchor)
            except KeyError:
                pass

    @pstat
    def update_luminosity(self, extra):
        if len(self.global_light_sources) > 0:
            star = self.global_light_sources[0]
        else:
            star = None
        for visible_object in self.visibles:
            visible_object.update_luminosity(star)
        for anchor in extra:
            # TODO: This will not work for objects in an another system
            anchor.update_luminosity(star)

    @pstat
    def update_states(self):
        lowest_radiance = (
            abs_mag_to_lum(settings.lowest_app_magnitude)
            * units.L0
            / (4 * pi * units.abs_mag_distance * units.abs_mag_distance / units.m / units.m)
        )
        incoming_visibles = set(self.visibles)
        visibles = set()
        resolved = set()
        self.visible_scene_anchors = SceneAnchorCollection()
        self.resolved_scene_anchors = SceneAnchorCollection()
        for anchor in self.visibles:
            visible = anchor.resolved or anchor._point_radiance > lowest_radiance
            if visible:
                visibles.add(anchor)
                self.visible_scene_anchors.add_scene_anchor(anchor.scene_anchor)
                if anchor.resolved:
                    resolved.add(anchor)
                    self.resolved_scene_anchors.add_scene_anchor(anchor.scene_anchor)
            else:
                anchor.visible = False
        for world in self.worlds.worlds:
            resolved.add(world.anchor)
            self.resolved_scene_anchors.add_scene_anchor(world.anchor.scene_anchor)
        for anchor in self.old_visibles - incoming_visibles:
            anchor.visible = False
        self.visibles = visibles
        self.resolved = resolved
        self.becoming_visibles = visibles - self.old_visibles
        self.no_longer_visibles = self.old_visibles - visibles
        self.becoming_resolved = resolved - self.old_resolved
        self.no_longer_resolved = self.old_resolved - resolved

    @pstat
    def find_local_lights(self):
        if len(self.global_light_sources) > 0:
            star = self.global_light_sources[0]
        else:
            star = None
        if star is None:
            return
        # The lights for the shadow casters mmust also be updated, even if not visible as their shadows are
        for anchor in chain(self.resolved, self.shadow_casters, self.focused_objects):
            if anchor.content & StellarAnchor.System != 0:
                continue
            if anchor.content & StellarAnchor.Reflective == 0:
                continue
            body = anchor.body
            if body.lights is None:
                lights = LightSources()
                body.set_lights(lights)
            light = body.lights.get_light_for(star.body)
            if light is None:
                # light = SurrogateLight(star.body, body)
                light = GlobalLight(star.body, body)
                body.lights.add_light(light)
            light.update_light()

    @pstat
    def find_shadows(self):
        self.shadow_casters = set()
        self.shadows = {}
        if self.nearest_system is None or not self.nearest_system.resolved:
            return
        if len(self.global_light_sources) == 0:
            return
        for anchor in self.resolved:
            if anchor.content & StellarAnchor.System != 0:
                continue
            if anchor.content & StellarAnchor.Reflective == 0:
                continue
            for light_source in self.global_light_sources:
                # print("TEST", anchor.get_name())
                traverser = FindShadowCastersTraverser(
                    anchor, light_source.get_local_position(), light_source.get_bounding_radius()
                )
                self.nearest_system.traverse(traverser)
                occluders = traverser.get_collected()
                self.shadows[anchor] = occluders
                # print("SHADOWS", list(map(lambda x: x.get_name(), traverser.get_collected())))
                self.shadow_casters.update(occluders)

    @pstat
    def apply_shadows(self):
        for anchor in self.shadows:
            anchor.body.start_shadows_update()

            for light_source in self.global_light_sources:
                light = anchor.body.lights.get_light_for(light_source.body)
                if light is not None:
                    anchor.body.self_shadows_update(light)
                for occluder in self.shadows[anchor]:
                    light = occluder.body.lights.get_light_for(light_source.body)
                    if light is not None:
                        occluder.body.add_shadow_target(light, anchor.body)

            anchor.body.end_shadows_update()

    @pstat
    def check_scattering(self):
        for anchor in self.resolved:
            # TODO: We need to test the type of the parent anchor
            if anchor.parent is None or anchor.parent.content == ~0:
                continue
            if not anchor.body.allow_scattering:
                continue
            primary_anchor = anchor.parent.primary
            if primary_anchor is None:
                continue
            # TODO: We should not do an explicit test like this here
            if primary_anchor.content & StellarAnchor.System != 0:
                continue
            primary = primary_anchor.body
            if (
                primary.atmosphere is not None
                and primary.init_components
                and (anchor.get_local_position() - primary_anchor.get_local_position()).length()
                < primary.atmosphere.radius
            ):
                primary.atmosphere.add_shape_object(anchor.body.surface)

    @pstat
    def update_height_under(self):
        for anchor in self.resolved:
            anchor._height_under = anchor.body.get_height_under(self.observer.get_local_position())

    @pstat
    def update_scene_anchors(self):
        scene_manager = self.scene_manager
        for newly_visible in self.becoming_visibles:
            newly_visible.scene_anchor.create_instance(scene_manager)
        for visible in self.visibles:
            visible.scene_anchor.update(scene_manager)
        for old_visible in self.no_longer_visibles:
            old_visible.scene_anchor.remove_instance()

    @pstat
    def update_instances_state(self):
        scene_manager = self.scene_manager
        for occluder in self.shadow_casters:
            #    occluder.update_scene(self.c_observer)
            occluder.scene_anchor.update(scene_manager)
        for newly_visible in self.becoming_visibles:
            # print("NEW VISIBLE", newly_visible.get_name())
            self.labels.add_label(newly_visible)
            self.markers.on_visible(newly_visible)
            if newly_visible.resolved:
                newly_visible.body.on_resolved(scene_manager)
                self.axes.add_axis(newly_visible)
                self.halos.add_halo(newly_visible)
                if newly_visible.is_system():
                    self.orbits.add_system_orbits(newly_visible)
        for newly_resolved in self.becoming_resolved:
            # print("NEW RESOLVED", newly_resolved.get_name())
            newly_resolved.body.on_resolved(scene_manager)
            if newly_resolved.body.stellar_object:
                self.axes.add_axis(newly_resolved)
                self.halos.add_halo(newly_resolved)
                if newly_resolved.is_system():
                    self.orbits.add_system_orbits(newly_resolved)
        for old_resolved in self.no_longer_resolved:
            # print("OLD RESOLVED", old_resolved.get_name())
            old_resolved.body.on_point(scene_manager)
            self.axes.remove_axis(old_resolved)
            self.halos.remove_halo(old_resolved)
            if old_resolved.is_system():
                self.orbits.remove_system_orbits(old_resolved)
        for old_visible in self.no_longer_visibles:
            # print("OLD VISIBLE", old_visible.get_name())
            self.labels.remove_label(old_visible)
            self.markers.on_invisible(old_visible)
            if old_visible.resolved:
                old_visible.body.on_point(scene_manager)
                self.axes.remove_axis(old_visible)
                self.halos.remove_halo(old_visible)
                if old_visible.is_system():
                    self.orbits.remove_system_orbits(old_visible)
        for old_focused in self.old_focused_objects:
            old_focused.body.set_focused(False)
        self.old_focused_objects = set()

    @pstat
    def update_lod(self):
        camera_pos = self.observer.get_local_position()
        camera_rot = self.observer.get_absolute_orientation()
        frustum = self.observer.anchor.rel_frustum
        pixel_size = self.observer.anchor.pixel_size
        for resolved in self.resolved:
            body = resolved.body
            # TODO: this will update the body's components
            body.update_obs(self.observer)
            body.check_visibility(frustum, pixel_size)
            body.update_lod(camera_pos, camera_rot)

    @pstat
    def create_instances(self):
        scene_manager = self.scene_manager

        camera_pos = self.observer.get_local_position()
        camera_rot = self.observer.get_absolute_orientation()
        for resolved in self.resolved:
            body = resolved.body
            body.check_and_create_instance(scene_manager, camera_pos, camera_rot)
        self.worlds.update_scene_anchor(scene_manager)
        for controller in self.controllers_to_update:
            controller.check_and_create_instance(camera_pos, camera_rot)

    @pstat
    def update_instances(self):
        scene_manager = self.scene_manager

        camera_pos = self.observer.get_local_position()
        camera_rot = self.observer.get_absolute_orientation()
        for resolved in self.resolved:
            body = resolved.body
            body.check_and_update_instance(scene_manager, camera_pos, camera_rot)
        self.worlds.update_scene_anchor(scene_manager)
        for controller in self.controllers_to_update:
            controller.check_and_update_instance(camera_pos, camera_rot)
        # TODO: Update annotations registered as components of the universe, but we should find a better way to do this
        self.universe.components.check_and_update_instance(scene_manager, camera_pos, camera_rot)

    @pstat
    def update_gui(self):
        self.gui.update_status()

    @pstat
    def update_points(self):
        if settings.render_sprite_points:
            self.pointset.reset()
            self.pointset.add_objects(self.scene_manager, self.visible_scene_anchors)
            self.pointset.update(0, 0)
            if self.haloset is not None:
                self.haloset.reset()
                self.haloset.add_objects(self.scene_manager, self.visible_scene_anchors)
                self.haloset.update(0, 0)

    @pstat
    def update_axes(self):
        camera_pos = self.observer.get_local_position()
        camera_rot = self.observer.get_absolute_orientation()
        frustum = self.observer.anchor.rel_frustum
        pixel_size = self.observer.anchor.pixel_size
        self.axes.check_visibility(frustum, pixel_size)
        self.axes.check_and_create_instance(self.scene_manager, camera_pos, camera_rot)
        self.axes.check_and_update_instance(self.scene_manager, camera_pos, camera_rot)

    @pstat
    def update_orbits(self):
        camera_pos = self.observer.get_local_position()
        camera_rot = self.observer.get_absolute_orientation()
        frustum = self.observer.anchor.rel_frustum
        pixel_size = self.observer.anchor.pixel_size
        self.orbits.check_visibility(frustum, pixel_size)
        self.orbits.check_and_create_instance(self.scene_manager, camera_pos, camera_rot)
        self.orbits.check_and_update_instance(self.scene_manager, camera_pos, camera_rot)

    @pstat
    def update_halos(self):
        camera_pos = self.observer.get_local_position()
        camera_rot = self.observer.get_absolute_orientation()
        frustum = self.observer.anchor.rel_frustum
        pixel_size = self.observer.anchor.pixel_size
        self.halos.check_visibility(frustum, pixel_size)
        self.halos.check_and_create_instance(self.scene_manager, camera_pos, camera_rot)
        self.halos.check_and_update_instance(self.scene_manager, camera_pos, camera_rot)

    @pstat
    def update_labels(self):
        camera_pos = self.observer.get_local_position()
        camera_rot = self.observer.get_absolute_orientation()
        frustum = self.observer.anchor.rel_frustum
        pixel_size = self.observer.anchor.pixel_size
        self.labels.update_obs(self.observer)
        self.labels.check_visibility(frustum, pixel_size)
        self.labels.check_and_create_instance(self.scene_manager, camera_pos, camera_rot)
        self.labels.check_and_update_instance(self.scene_manager, camera_pos, camera_rot)

    @pstat
    def update_markers(self):
        camera_pos = self.observer.get_local_position()
        camera_rot = self.observer.get_absolute_orientation()
        frustum = self.observer.anchor.rel_frustum
        pixel_size = self.observer.anchor.pixel_size
        self.markers.update_obs(self.observer)
        self.markers.check_visibility(frustum, pixel_size)
        self.markers.check_and_create_instance(self.scene_manager, camera_pos, camera_rot)
        self.markers.check_and_update_instance(self.scene_manager, camera_pos, camera_rot)

    @pstat
    def find_nearest_system(self):
        # First iter over the visible object to have a first closest system
        if self.nearest_system is not None:
            distance = self.nearest_system.distance_to_obs
        else:
            distance = float('inf')
        traverser = FindClosestSystemTraverser(self.observer.anchor, self.nearest_system, distance)
        self.universe.anchor.traverse(traverser)
        return traverser.closest_system

    def update_nearest_system(self, nearest_system):
        if nearest_system != self.nearest_system:
            if nearest_system is not None:
                print("New nearest system:", nearest_system.get_name())
                self.autopilot.stash_position()
                self.nav.stash_position()
                self.ship.anchor.set_absolute_reference_point(nearest_system.get_absolute_reference_point())
                self.camera_controller.update(self.time.time_full, 0)
                self.observer.change_global(nearest_system.get_absolute_reference_point())
                self.autopilot.pop_position()
                self.nav.pop_position()
            else:
                print("No more near system")
            self.nearest_system = nearest_system

        nearest_body = None
        distance = float('inf')
        for visible in self.visibles:
            body_distance = visible.distance_to_obs - visible._height_under
            if body_distance < distance:
                nearest_body = visible
                distance = body_distance
        if nearest_body is not None:
            if self.nearest_body != nearest_body:
                self.nearest_body = nearest_body
                print("New nearest visible object:", nearest_body.get_name())
        else:
            distance = float('inf')
        return distance

    def main_update_task(self, task):
        # Reset all states
        self.update_id += 1
        self.old_focused_objects = self.focused_objects
        self.focused_objects = set()
        self.old_visibles = self.visibles
        self.visibles = set()
        self.becoming_visibles = set()
        self.no_longer_visibles = set()
        self.old_resolved = self.resolved
        self.resolved = set()
        self.becoming_resolved = set()
        self.no_longer_resolved = set()
        self.update_c_settings()

        if task is not None:
            dt = globalClock.get_dt()
            self.pipeline.process_last_frame(dt)
        else:
            dt = 0

        # print("FRAME", globalClock.get_frame_count())
        self.gui.update()
        self.time.update_time(dt)
        self.add_focused_object(self.follow)
        self.add_focused_object(self.nearest_system)
        self.add_focused_object(self.selected)
        self.add_focused_object(self.sync)
        self.add_focused_object(self.track)

        extra_update = self.update_extra(*self.focused_objects)
        self.nav.update(self.time.time_full, dt)
        self.camera_controller.update(self.time.time_full, dt)
        self.update_extra_observer(extra_update)

        update = pstats.levelpstat('update', 'Bodies')
        obs = pstats.levelpstat('obs', 'Bodies')
        visibility = pstats.levelpstat('visibility', 'Bodies')
        instance = pstats.levelpstat('instance', 'Bodies')
        StellarObject.nb_update = 0
        StellarObject.nb_obs = 0
        StellarObject.nb_visibility = 0
        StellarObject.nb_instance = 0

        self.update_universe(self.time.time_full, dt)
        self.update_worlds(self.time.time_full, dt)
        self.update_height_under()

        nearest_system = self.find_nearest_system()
        # TODO: anchors should be distance sorted
        distance = self.update_nearest_system(nearest_system)
        self.scene_manager.update_scene_and_camera(distance, self.c_camera_holder)

        self.find_global_light_sources()
        self.update_luminosity(extra_update)
        self.update_states()
        self.update_scene_anchors()
        self.check_scattering()
        self.find_shadows()
        self.find_local_lights()

        if self.trigger_check_settings:
            for resolved in self.resolved:
                resolved.body.check_settings()
            self.worlds.check_settings()
            self.labels.check_settings()
            self.axes.check_settings()
            self.orbits.check_settings()
            self.halos.check_settings()
            # TODO: This should be done by a container object
            self.ecliptic_grid.check_settings()
            self.equatorial_grid.check_settings()
            self.trigger_check_settings = False

        self.apply_shadows()
        self.update_instances_state()
        self.create_instances()
        update.set_level(StellarObject.nb_update)
        obs.set_level(StellarObject.nb_obs)
        visibility.set_level(StellarObject.nb_visibility)
        instance.set_level(StellarObject.nb_instance)
        if settings.color_picking:
            self.oid_texture.clear_image()
        return Task.cont

    def update_lod_task(self, task):
        self.update_lod()
        return Task.cont

    def update_instances_task(self, task):
        self.update_instances()
        self.scene_manager.build_scene(
            self.common_state, self.c_camera_holder, self.visible_scene_anchors, self.resolved_scene_anchors
        )
        if task is not None:
            self.update_points()
            self.update_axes()
            self.update_orbits()
            self.update_halos()
            self.update_labels()
            self.update_markers()
            self.update_gui()
        return Task.cont
