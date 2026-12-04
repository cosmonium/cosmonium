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


import os
import sys

from panda3d.core import GraphicsEngine

from . import settings


class OpenGLConfig:
    # OpenGL 3.3 is the minimum supported version, which guarantees among others
    # GLSL 3.30, buffer textures, texture arrays, instancing, geometry shaders,
    # floating point and sRGB framebuffers, and non power of two textures.
    min_gl_version = (3, 3)
    min_glsl_version = 330

    glsl_version = None
    core_profile = False
    hardware_tessellation = False
    hardware_instancing = False
    texture_array = False
    shader_buffer = False

    @classmethod
    def request_opengl_config(cls, data):
        sync_video_value = int(settings.sync_video)
        data.append("sync-video %d" % sync_video_value)
        os.environ['__GL_SYNC_TO_VBLANK'] = str(sync_video_value)
        os.environ['vblank_mode'] = str(sync_video_value)

        if settings.use_gl_version is not None:
            data.append("gl-version %s" % settings.use_gl_version)
            cls.core_profile = True
        elif sys.platform == "darwin":
            # macOS only provides OpenGL 2.1 in compatibility profile, a core profile must be requested
            # to get the highest supported version.
            data.append("gl-version 3 2")
            cls.core_profile = True
        # Otherwise, the default compatibility profile is used, which provides the highest supported version.
        if settings.use_inverse_z:
            data.append("gl-depth-zero-to-one true")
        if settings.use_hardware_sprites:
            data.append("hardware-point-sprites #t")
        else:
            data.append("hardware-point-sprites #f")
        if settings.red_blue_stereo:
            data.append("red-blue-stereo #t")
        elif settings.side_by_side_stereo:
            data.append("side-by-side-stereo #t")
        if settings.stereo_swap_eyes:
            data.append("swap-eyes #t")
        data.append("gl-coordinate-system default")
        data.append("gl-check-errors #t")
        if settings.dump_panda_shaders:
            data.append("dump-generated-shaders #t")
        data.append("textures-power-2 none")
        data.append("driver-generate-mipmaps #t")
        data.append("gl-immutable-texture-storage true")
        data.append("state-cache #f")
        data.append("filled-wireframe-apply-shader #t")

    @classmethod
    def check_glsl_version(cls, glsl_version):
        settings.shader_version = glsl_version

    @classmethod
    def check_minimum_version(cls, gsg):
        gl_version = (gsg.driver_version_major, gsg.driver_version_minor)
        if gl_version >= cls.min_gl_version and cls.glsl_version >= cls.min_glsl_version:
            return
        print("ERROR: Cosmonium requires OpenGL %d.%d or better" % cls.min_gl_version)
        print("Driver provides OpenGL %d.%d and GLSL version %d" % (*gl_version, cls.glsl_version))
        print("Driver Renderer: %s (%s)" % (gsg.driver_renderer, gsg.driver_version))
        if not cls.core_profile:
            print("If your driver supports OpenGL 3.3 only in core profile, set 'gl-version: 3 3' in the configuration")
        sys.exit(1)

    @classmethod
    def check_opengl_config(cls, base):
        gsg = base.win.gsg
        cls.glsl_version = gsg.getDriverShaderVersionMajor() * 100 + gsg.getDriverShaderVersionMinor()
        cls.check_minimum_version(gsg)
        cls.hardware_tessellation = settings.use_hardware_tessellation and gsg.supports_tessellation_shaders
        cls.hardware_instancing = settings.use_hardware_instancing
        cls.texture_array = settings.use_texture_array
        cls.inverse_z = settings.use_inverse_z
        cls.check_glsl_version(cls.glsl_version)
        # Shader storage buffers require OpenGL 4.3 and Panda3D 1.11.0 after 1st January 2026
        cls.shader_buffer = (
            settings.use_shader_buffers
            and settings.shader_version >= 430
            and hasattr(GraphicsEngine, 'update_shader_buffer_data')
        )

        if settings.use_color_picking and cls.glsl_version >= 420:
            settings.color_picking = True

        print("Hardware Vendor:", gsg.driver_vendor)
        print("Driver Renderer: %s (%s)" % (gsg.driver_renderer, gsg.driver_version))
        print("OpenGL profile:", "core" if cls.core_profile else "compatibility")
        print("Shader version: %d" % cls.glsl_version)
        print("Hardware instancing:", cls.hardware_instancing)
        print("Hardware tessellation:", cls.hardware_tessellation)
        print("Hardware sprites:", settings.use_hardware_sprites)
        print("Inverse-Z buffer:", settings.use_inverse_z)
        print("Texture array:", cls.texture_array)
        print("Shader storage buffer:", cls.shader_buffer)
