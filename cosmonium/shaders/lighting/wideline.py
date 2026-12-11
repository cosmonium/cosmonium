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


from ...utils import TransparencyBlend
from ..geometry.wideline import WIDE_LINE_AA_RADIUS
from .base import LightingModelBase


class WideLineLightingModel(LightingModelBase):
    """
    Lighting model for wide lines rendered via geometry shader expansion.

    This model supports two modes:
    - Glow mode (glow_mode=True): a sharp anti-aliased core surrounded by a soft halo. The halo
      has a narrow peak and a long tail that smoothly reaches zero at the edge of the quad,
      so no hard edge is visible.
      Overbright pixels are desaturated towards white to avoid shifting their hue.
    - AA-only mode (glow_mode=False): renders a flat opaque core with a smooth
      anti-aliased edge, without any glow effect.

    Note: Lines thinner than one pixel are drawn one pixel wide with a reduced intensity, which keeps
    the perceived brightness and avoids flickering when the line moves.

    Shader uniforms:
    - vec4 wide_line_parameters:
        .x = width (core line width in pixels)
        .y = glow_intensity (brightness of the glow at the centre of the line, relative to the core)
        .z = glow_radius (extent of the glow beyond the core edge, in pixels)
        .w = glow_coverage (background coverage, from 0 = fully added to the background
             to 1 = covering it like the core. Only for premultiplied alpha blending mode)
    """

    def __init__(
        self,
        blend_mode: TransparencyBlend = TransparencyBlend.TB_Alpha,
        glow_mode: bool = False,
        enable_fade: bool = False,
        enable_vertex_color: bool = False,
    ):
        """
        Initialize the wide line lighting model.

        Args:
            blend_mode: Alpha blending mode for the line.
            glow_mode:
                When True: anti-aliased core with a soft glow halo.
                When False: AA-only, flat opaque core with an anti-aliased edge.
            enable_fade: When True, line fade is enabled, allowing per-vertex fade values.
            enable_vertex_color:
                When True, the color of the line is multiplied by the per-vertex color, including its alpha.
                (Note: It should have been in surface_color, but the appearance code does not support it yet).
        """
        super().__init__()
        self.blend_mode = blend_mode
        self.glow_mode = glow_mode
        self.enable_fade = enable_fade
        self.enable_vertex_color = enable_vertex_color

    def get_id(self):
        base = "wl-glow" if self.glow_mode else "wl-aa"
        if self.enable_fade:
            base += "-fade"
        if self.enable_vertex_color:
            base += "-color"
        return base

    def fragment_uniforms(self, code):
        code.append("// wide_line_parameters: .x=width, .y=glow_intensity, .z=glow_radius, .w=glow_coverage")
        code.append("uniform vec4 wide_line_parameters;")

    def fragment_extra(self, code):
        code.append("const float LINE_AA_RADIUS = %g;" % WIDE_LINE_AA_RADIUS)
        code.append("""
// Integral from -1 to u (CDF) of a tent filter of radius 1
float line_tent_cdf(float u) {
    u = clamp(u, -1.0, 1.0);
    float s = sign(u);
    float t = 1.0 - abs(u);
    return 0.5 + 0.5 * s * (1.0 - t * t);
}

// Coverage of a pixel at distance d from the centre of a line of half width h, using a tent filter of radius r.
// The filter is wider than a pixel so that the apparent width and brightness of a thin line do not change
// with its position relative to the pixel grid, which would appear as steps on almost horizontal or vertical
// lines.
float line_core_coverage(float d, float h, float r) {
    return line_tent_cdf((h - d) / r) - line_tent_cdf((-h - d) / r);
}
""")
        if self.glow_mode:
            code.append("""
// Glow profile, x is the distance from the line centre normalized by the extent of the glow.
// Use Lorentzian-like profile instead of Gaussian to avoid the glow being too narrow and too
// bright at the centre. The tail of the Lorentzian-like profile is windowed so both the profile
// and its slope are 0 at the edge of the quad.
float line_glow_profile(float x) {
    float window = 1.0 - x * x;
    return window * window / (1.0 + 12.0 * x * x);
}

// Over-saturated colours are desaturated towards white, keeping the hue and the continuity
vec3 line_overexposure(vec3 color) {
    float max_component = max(color.r, max(color.g, color.b));
    if (max_component > 1.0) {
        color = mix(color / max_component, vec3(1.0), 1.0 - 1.0 / max_component);
    }
    return color;
}
""")

    def fragment_shader(self, code):
        if self.appearance.has_surface:
            code.append("    total_diffuse_color = surface_color;")
        else:
            code.append("    total_diffuse_color = vec4(1.0);")
        if self.enable_vertex_color:
            code.append("    total_diffuse_color *= line_vertex_color;")
        code.append("""
    // dist_px: distance from line centre in screen pixels
    float dist_px = line_distance;

    // half_core_width: distance from line centre to core edge in pixels (half of the total core width)
    // Lines thinner than a pixel are widened to one pixel and dimmed accordingly.
    float core_width = max(wide_line_parameters.x, 0.0);
    float half_core_width = 0.5 * max(core_width, 1.0);
    float core_intensity = min(core_width, 1.0);

    // Antialiased coverage of the core
    float line_coverage = core_intensity * line_core_coverage(dist_px, half_core_width, LINE_AA_RADIUS);
    float line_energy = line_coverage;
""")
        if self.glow_mode:
            code.append("""
    float glow_intensity = max(wide_line_parameters.y, 0.0);
    float glow_extent = half_core_width + max(wide_line_parameters.z, LINE_AA_RADIUS);
    line_energy += glow_intensity * core_intensity * line_glow_profile(min(dist_px / glow_extent, 1.0));
""")
        if self.enable_fade:
            code.append("    line_energy *= line_fade;")
            code.append("    line_coverage *= line_fade;")
        code.append("""
    if (line_energy <= 1.0 / 1024.0) discard;
    float line_alpha = min(line_energy, 1.0);
""")
        if self.glow_mode:
            code.append("    vec3 line_color = line_overexposure(total_diffuse_color.rgb * line_energy);")
        else:
            code.append("    vec3 line_color = total_diffuse_color.rgb * line_energy;")
        if self.blend_mode == TransparencyBlend.TB_Additive:
            code.append("    total_diffuse_color = vec4(line_color, 1.0);")
        elif self.blend_mode == TransparencyBlend.TB_Alpha:
            code.append("    total_diffuse_color = vec4(line_color / line_alpha, total_diffuse_color.a * line_alpha);")
        elif self.blend_mode == TransparencyBlend.TB_PremultipliedAlpha:
            # The core of the line hides what is behind it, so it keeps its color over bright objects.
            # The glow partially covers the background: fully additive, it shifts the hue of the background,
            # fully opaque, it darkens it.
            code.append(
                "    float glow_coverage = clamp(wide_line_parameters.w, 0.0, 1.0) * (line_energy - line_coverage);"
            )
            code.append("    total_diffuse_color.rgb = line_color * total_diffuse_color.a;")
            code.append("    total_diffuse_color.a *= min(line_coverage + glow_coverage, 1.0);")
