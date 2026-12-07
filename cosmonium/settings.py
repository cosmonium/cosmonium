#
# This file is part of Cosmonium.
#
# Copyright (C) 2018-2025 Laurent Deru.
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

import platformdirs
from panda3d.core import LColor, LPoint3, LPoint3d

from .astro import units

app_name = 'cosmonium'

use_double = LPoint3 == LPoint3d
cache_yaml = True
prc_file = 'config.prc'

# OpenGL user configuration
use_gl_version = None
use_hardware_srgb = True
use_multisampling = True
multisamples = 2
use_hardware_sprites = True
use_hardware_tessellation = True
use_hardware_instancing = True
use_inverse_z = False
use_shader_buffers = True
use_texture_array = True
sync_video = True
shader_normals_use_centroid = True

stereoscopic_framebuffer = False
red_blue_stereo = False
side_by_side_stereo = False
stereo_swap_eyes = False

# Settings
use_pbr = False
use_srgb = True
use_assimp = True

deferred = False
deferred_split = False
deferred_load = True
patch_pool_size = 4

mouse_over = False
use_color_picking = True
celestia_nav = True
invert_wheel = False
damped_nav = True

global_ambient = 0.0
corrected_global_ambient = global_ambient
max_sprite_size = 800

patch_max_vertex_size = 64
patch_default_density = 32
use_horizon_culling = True
cull_far_patches = False
cull_far_patches_threshold = 10

patch_data_store = True
patch_data_store_max_elems = 2048
patch_parameters_data_store = True

use_patch_adaptation = True
use_patch_skirts = True

render_points = True
render_sprite_points = True
show_halo = True
disable_tint = False
software_instancing = False

allow_shadows = True
shadow_size = 1024
shadows_slope_scale_bias = True
shadows_pcf_16 = True
shadows_snap_cam = False
debug_shadow_map_texture = False

label_font = 'DejaVuSans'

label_size = 12
constellations_label_size = 16
convert_utf8 = True

screenshot_path = None
screenshot_filename = "screenshot-%Y-%m-%d-%H-%M-%S-%~f.%~e"
screenshot_format = "png"

last_script_path = None

scene_manager = 'region'
c_scene_manager = True

use_inv_scaling = True
use_log_scaling = False
use_depth_scaling = scene_manager == 'dynamic' and (use_inv_scaling or use_log_scaling)
auto_scale = True
lens_far_limit = 1e-12
scale = 1000.0
min_scale = 0.02
max_scale = 1000.0
set_frustum = True
near_plane = 1.0
far_plane = 30000.0
infinite_far_plane = True
infinite_plane = 100000.0
auto_infinite_plane = False
mid_plane_ratio = 1.1
default_fov = 40.0
min_fov = 0.001
max_fov = 120.0

if use_double:
    offset_body_center = True
    shift_patch_origin = True
else:
    offset_body_center = True
    shift_patch_origin = True
camera_at_origin = True

min_altitude = 2 * units.m

shader_noise = True
c_noise = True

debug_vt = False
debug_lod_show_bb = False
debug_lod_freeze = False
debug_lod_split_merge = False
debug_lod_frustum = False
dump_shaders = True
dump_panda_shaders = False
debug_shadow_frustum = False
debug_shape_task = False
debug_tex_loading = False

sync_data_load = False
sync_texture_load = False
workers_use_task_chain = False

debug_jump = False

use_vertex_shader = False

min_mag_scale = 0.1
lowest_app_magnitude = 6.0
max_app_magnitude = 0.0
min_point_size = 4
mag_pixel_scale = 2
min_body_size = 2
point_scale_dpi_aware = True
custom_point_scale = 1.0
screen_point_scale = 1.0

smallest_glare_mag = 1.0
largest_glare_mag = -2.0

label_lowest_app_magnitude = 4.0

axis_fade = 20
axis_thickness = 0.9

show_clouds = True
show_atmospheres = True
show_asterisms = False
show_boundaries = False
show_ecliptic_grid = False
show_equatorial_grid = False
show_rotation_axis = False
show_reference_axis = False

show_orbits = False
show_labels = True
orbit_fade = 20
label_fade = 20
# Width of the line core in pixels
orbit_line_width = 0.8
orbit_glow = True
# Brightness of the glow at the centre of the line, relative to the line core
orbit_glow_intensity = 0.5
# Extent of the glow beyond the line core in pixels
orbit_glow_radius = 4.0
# How much the glow hides the objects behind the orbit, from 0 (the glow is added to them, shifting their hue)
# to 1 (the glow covers them, darkening them)
orbit_glow_coverage = 1.0

grid_thickness = 0.5

asterism_thickness = 0.9
asterism_fade = 100.0 * units.Ly
boundary_thickness = 0.9

wireframe_fill_color = LColor(1, 0.0, 0.0, 1.0)

fast_move = 2.0
slow_move = 5.0
default_distance = 5.0

# Autopilot rotation-timing fractions for goto commands (Celestia-inspired defaults).
# These control when, as a fraction of the total animation duration, the camera
# begins and finishes rotating to face its destination.
goto_rotation_start = 0.0
goto_rotation_end = 0.5
goto_longlat_rotation_start = 0.25
goto_longlat_rotation_end = 0.75

# Multiplier applied to the object's minimum-approach distance to define the
# "natural" zoom distance used by the exponential distance-change formula.
goto_natural_distance_multiplier = 4.0

ui_scale_dpi_aware = True
custom_ui_scale = 1.0
ui_scale = 1.0
show_hud = True
show_menubar = True
display_render_info = 'fps'
# Name of the UI to load, under config/ui. If None, the default UI is used.
ui_config = None
# Name of the skin variant to apply to the UI. If None, the default skin variant is used.
ui_skin_variant = None

# Auto-hide docks.
auto_hide_docks = False
# Seconds the mouse must stay away from a (non-pinned) dock before the dock starts sliding out of view.
dock_auto_hide_delay = 0.6
# Seconds the mouse must hover near an edge before hidden docks of that edge slide back in.
dock_reveal_delay = 0.15
# Duration, in seconds, of the slide animation.
dock_slide_duration = 0.2
# Distance, in pixels from the window edge, within which the mouse trigger dock visibility.
dock_trigger_size = 8

menu_text_size = 12

# Names of the UI configurations whose first-run tips have already been shown to the user.
tips_shown = []

query_delay = 0.333

default_window_width = 800
default_window_height = 600

# These are the fake depth value used for sorting background bin objects
skysphere_depth = 0
grid_depth = 5
asterisms_depth = 10
constellations_depth = 15
boundaries_depth = 20
deep_space_depth = 50
halo_depth = 100

# Tasks order
worker_callback_task_sort = -10
main_update_task_sort = 35
# Slot 36 is used by tasks spawned within main_update_task
update_lod_task_sort = 37
# Slot 38 is used by tasks spawned within update_lod_task
update_instances_task_sort = 40

# Collision bits
mouse_click_collision_bit = 0

shader_version = None
color_picking = False

# Window configuration
win_fullscreen = False
win_width = 1024
win_height = 768
# Indicate if the window size was loaded from the configuration
win_size_configured = False
win_fs_width = 0
win_fs_height = 0

# Application paths and files
cache_dir = platformdirs.user_cache_dir(app_name)
config_dir = platformdirs.user_config_dir(app_name)
data_dir = platformdirs.user_data_dir(app_name)
config_file = os.path.join(config_dir, 'config.yaml')

# Debug flags
shader_debug_fragment_shader = 'default'
shader_debug_coord = False
shader_debug_coord_line_width = 0.005
shader_debug_raymarching_canvas = False
shader_debug_raymarching_slice = False
