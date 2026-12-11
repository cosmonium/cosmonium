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


from ... import settings
from .base import GeometryControl

# Radius in pixels of the antialiasing filter of the line core, the quads must cover it.
WIDE_LINE_AA_RADIUS = 1.0


class WideLineGeometryControl(GeometryControl):
    """Geometry control that expands line segments into camera-facing quads.

    This component contributes to three shader stages:
    - Vertex shader: passes the optional per-vertex fade values and colors through to the geometry shader.
    - Geometry shader: clips the segments against the view frustum, then expands them
      into screen-aligned quads with per-pixel line coordinates.
    - Fragment shader: computes line_distance, the distance in pixels from the fragment to
      the line, used by the lighting model.

    The segments are clipped in homogeneous clip space against the near plane and against
    the side planes of a slightly enlarged frustum, before the perspective division.

    When adjacency is enabled, the input primitive must be lines with adjacency and the segments
    of the line strip are joined together.
    The quad of a segment is extended beyond its ends to cover the joints, but each pixel is
    kept only by the closest of consecutive segments, and the distance is measured to the
    segment, not to its supporting line. The joints are thus round on the outer side, and
    there is no overlap nor gap, whatever the angle between the segments and their length.
    The ends of the segments without neighbour (the ends of an open line strip or all the
    ends without adjacency), are round.

    The segments are also clipped against the near and far planes of the scene, or of the depth
    region when the scene is split in depth regions, using the eye depth. The depth in clip space
    is not precise enough near the far plane of a region with a large far/near ratio, the GPU would
    clip the segment at a slightly different depth than the next region, leaving a gap in the line.

    The optional per-vertex fade and color are interpolated along the segments. They are read from the vertex columns
    named "fade" (one float, multiplies the opacity of the line) and "color", they must exist in the vertex data when
    enabled.

    Shader uniforms:
    - vec2 win_size: size of the render target in pixels.
    - vec2 region_near_far: near and far distances of the scene or of the depth region, the far
      distance can be infinite.
    - vec4 wide_line_parameters:
        .x = width (core line width in pixels)
        .z = glow_radius (extent of the glow beyond the core edge, in pixels)
      The other components may be used by the lighting model.
    """

    def __init__(self, enable_fade: bool = True, adjacency: bool = False, enable_vertex_color: bool = False):
        GeometryControl.__init__(self)
        self.enable_fade = enable_fade
        self.adjacency = adjacency
        self.enable_vertex_color = enable_vertex_color

    def get_id(self):
        base = "wlgc"
        if self.adjacency:
            base += "-adj"
        if self.enable_fade:
            base += "-fade"
        if self.enable_vertex_color:
            base += "-color"
        return base

    # Vertex shader contributions

    def vertex_inputs(self, code):
        if self.enable_fade:
            code.append('in float fade;')
        if self.enable_vertex_color:
            code.append('in vec4 p3d_Color;')

    def vertex_outputs(self, code):
        if self.enable_fade:
            code.append('out float vertex_fade;')
        if self.enable_vertex_color:
            code.append('out vec4 vertex_line_color;')

    def vertex_shader(self, code):
        if self.enable_fade:
            code.append("vertex_fade = fade;")
        if self.enable_vertex_color:
            code.append("vertex_line_color = p3d_Color;")

    # Fragment shader contributions

    def fragment_inputs(self, code):
        code.append("""
// line_coord: position of the fragment relative to the start of the segment, in screen pixels
//   .x: along the segment, .y: signed distance across the segment
noperspective in vec2 line_coord;
// Length of the segment in screen pixels
flat in float line_length;
// Other end of the neighbour segments, in the segment frame, or the segment joint if there is no neighbour
//   .xy: previous segment, .zw: next segment
flat in vec4 line_neighbours;
""")
        if self.enable_fade:
            code.append("noperspective in float line_fade;")
        if self.enable_vertex_color:
            code.append("noperspective in vec4 line_vertex_color;")

    def fragment_extra(self, code):
        code.append("""
// Distance from the point p to the segment [a, b]
float line_segment_distance(vec2 p, vec2 a, vec2 b) {
    vec2 ab = b - a;
    float t = clamp(dot(p - a, ab) / max(dot(ab, ab), 1e-12), 0.0, 1.0);
    return length(p - a - t * ab);
}
""")

    def fragment_shader(self, code):
        code.append("""
    // Distance in pixels from the fragment to the segment
    vec2 line_end = vec2(line_length, 0.0);
    float line_distance = line_segment_distance(line_coord, vec2(0.0), line_end);
    // Keep the fragment only if this segment is the closest of its neighbours, a missing neighbour is
    // indicated by its other end being the joint itself.
    // Otherwise the fragment is rendered by the other segment.
    if (line_neighbours.xy != vec2(0.0)
        && line_distance > line_segment_distance(line_coord, vec2(0.0), line_neighbours.xy)) discard;
    if (line_neighbours.zw != line_end
        && line_distance >= line_segment_distance(line_coord, line_end, line_neighbours.zw)) discard;
""")

    # Geometry shader contributions

    def geometry_layout(self, code):
        if self.adjacency:
            code.append("layout(lines_adjacency) in;")
        else:
            code.append("layout(lines) in;")
        code.append("layout(triangle_strip, max_vertices=4) out;")

    def geometry_uniforms(self, code):
        code.append("""
uniform vec2 win_size;
// wide_line_parameters: .x=width_px, .y=unused, .z=glow_radius_px, .w=unused
uniform vec4 wide_line_parameters;
// Near and far distances of the scene or of the depth region, the far distance can be infinite
uniform vec2 region_near_far;
""")

    def geometry_inputs(self, code):
        if self.enable_fade:
            code.append("""
// Fade value per vertex (0.0 = fully transparent, 1.0 = fully opaque)
in float vertex_fade[];
""")
        if self.enable_vertex_color:
            code.append("""
// Color per vertex
in vec4 vertex_line_color[];
""")

    def geometry_outputs(self, code):
        code.append("""
// line_coord: position of the fragment relative to the start of the segment, in screen pixels
//   .x: along the segment, .y: signed distance across the segment
noperspective out vec2 line_coord;
// Length of the segment in screen pixels
flat out float line_length;
// Other end of the neighbour segments, in the segment frame, or the segment joint if there is no neighbour
//   .xy: previous segment, .zw: next segment
flat out vec4 line_neighbours;
""")
        if self.enable_fade:
            code.append("""
// Fade value along line length
noperspective out float line_fade;
""")
        if self.enable_vertex_color:
            code.append("""
// Color along line length
noperspective out vec4 line_vertex_color;
""")

    def geometry_extra(self, code):
        # With inverse z, the depth in normalized device coordinates is between 0 and 1 instead of -1 and 1
        code.append("const float NDC_DEPTH_MIN = %s;" % ("0.0" if settings.use_inverse_z else "-1.0"))
        code.append("const float AA_RADIUS = %g;" % WIDE_LINE_AA_RADIUS)
        code.append("""
// Convert clip space coordinates to screen space coordinates.
vec2 clip_to_screen(vec4 p) {
    return (p.xy / p.w * 0.5 + 0.5) * win_size;
}

// Depth of a point inside the near and far planes in normalized device coordinates.
float inside_ndc_depth(vec4 p) {
    return clamp(p.z / p.w, NDC_DEPTH_MIN, 1.0);
}

// Clip the segment [p0, p1] against the near and far distances and the side planes of the frustum,
// enlarged by the guard factors. The kept part of the segment is [t0, t1].
// Returns false if the segment is fully outside the frustum.
bool clip_segment(vec4 p0, vec4 p1, vec2 guard, vec2 near_far, out float t0, out float t1) {
    t0 = 0.0;
    t1 = 1.0;
    // The clip space w is the distance along the view axis.
    // As the near distance is strictly positive, the perspective division is always possible.
    float d0[6] = float[6](
        p0.w - near_far.x, near_far.y - p0.w,
        guard.x * p0.w - p0.x, guard.x * p0.w + p0.x,
        guard.y * p0.w - p0.y, guard.y * p0.w + p0.y);
    float d1[6] = float[6](
        p1.w - near_far.x, near_far.y - p1.w,
        guard.x * p1.w - p1.x, guard.x * p1.w + p1.x,
        guard.y * p1.w - p1.y, guard.y * p1.w + p1.y);
    for (int i = 0; i < 6; ++i) {
        if (d0[i] < 0.0 && d1[i] < 0.0) {
            return false;
        }
        if (d0[i] < 0.0) {
            t0 = max(t0, d0[i] / (d0[i] - d1[i]));
        } else if (d1[i] < 0.0) {
            t1 = min(t1, d0[i] / (d0[i] - d1[i]));
        }
    }
    return t0 < t1;
}

// Screen vector from the joint to the other end of a neighbour segment.
// The joint must be in front of the camera, the other point can be behind it, in that case the
// neighbour is extended far away on the screen line of its visible part.
// Returns false if the neighbour segment is degenerated on screen.
bool neighbour_segment(vec4 joint, vec4 other, out vec2 delta) {
    bool behind = other.w < 0.5 * joint.w;
    if (behind) {
        // Replace the other point by a point of the segment in front of the camera,
        // the projected segment is still on the same screen line.
        other = mix(joint, other, 0.5 * joint.w / (joint.w - other.w));
    }
    delta = clip_to_screen(other) - clip_to_screen(joint);
    float delta_length = length(delta);
    if (delta_length < 1e-3) {
        delta = vec2(0.0);
        return false;
    }
    if (behind) {
        delta *= 1e6 / delta_length;
    }
    return true;
}
""")

    def geometry_shader(self, code):
        if self.adjacency:
            code.append("""
    vec4 p_prev = gl_in[0].gl_Position;
    vec4 p0_clip = gl_in[1].gl_Position;
    vec4 p1_clip = gl_in[2].gl_Position;
    vec4 p_next = gl_in[3].gl_Position;
""")
            if self.enable_fade:
                code.append("    float fade0 = vertex_fade[1];")
                code.append("    float fade1 = vertex_fade[2];")
            if self.enable_vertex_color:
                code.append("    vec4 color0 = vertex_line_color[1];")
                code.append("    vec4 color1 = vertex_line_color[2];")
        else:
            code.append("""
    vec4 p0_clip = gl_in[0].gl_Position;
    vec4 p1_clip = gl_in[1].gl_Position;
""")
            if self.enable_fade:
                code.append("    float fade0 = vertex_fade[0];")
                code.append("    float fade1 = vertex_fade[1];")
            if self.enable_vertex_color:
                code.append("    vec4 color0 = vertex_line_color[0];")
                code.append("    vec4 color1 = vertex_line_color[1];")
        code.append("""
    // Core half-width plus glow and antialiasing margin in screen pixels
    float core_half_px = 0.5 * max(wide_line_parameters.x, 1.0);
    float total_half_px = core_half_px + max(wide_line_parameters.z, AA_RADIUS);

    // The guard band ensures that the quad of a segment clipped by a side plane is not visible.
    vec2 guard = vec2(1.0) + 2.0 * (total_half_px + 2.0) / win_size;

    // Line parameters of the visible part of the segment.
    float t0, t1;
    if (!clip_segment(p0_clip, p1_clip, guard, region_near_far, t0, t1)) {
        // Whole segment is outside the frustum, discard it
        return;
    }

    vec4 c0 = mix(p0_clip, p1_clip, t0);
    vec4 c1 = mix(p0_clip, p1_clip, t1);
    vec2 s0 = clip_to_screen(c0);
    vec2 s1 = clip_to_screen(c1);

    vec2 line_delta = s1 - s0;
    float segment_length = length(line_delta);
    if (segment_length < 1e-3) {
        // Segment is too short, discard it
        return;
    }

    // Perpendicular vector to the segment, in screen coordinates
    vec2 line_dir  = line_delta / segment_length;
    vec2 line_perp = vec2(-line_dir.y, line_dir.x);

    // Other end of the neighbour segments relative to the segment ends, none by default.
    vec2 prev_delta = vec2(0.0);
    vec2 next_delta = vec2(0.0);
    // Extension of the quad beyond the ends of the segment, to cover the round joints and caps.
    // A clipped end is outside of the screen and does not need it.
    float start_extension = t0 == 0.0 ? total_half_px : 0.0;
    float end_extension = t1 == 1.0 ? total_half_px : 0.0;
""")
        if self.adjacency:
            code.append("""
    // Joints with the neighbour segments, only where the segment is not clipped.
    if (t0 == 0.0) {
        neighbour_segment(p0_clip, p_prev, prev_delta);
    }
    if (t1 == 1.0) {
        neighbour_segment(p1_clip, p_next, next_delta);
    }
""")
        code.append("""
    // Neighbour segments in the frame of the segment
    vec2 local_prev = vec2(dot(prev_delta, line_dir), dot(prev_delta, line_perp));
    vec2 local_next = vec2(segment_length + dot(next_delta, line_dir), dot(next_delta, line_perp));

    vec2 start_screen = s0 - line_dir * start_extension;
    vec2 end_screen = s1 + line_dir * end_extension;
    vec2 offset = line_perp * total_half_px;
    vec2 corner_ndc;
    // The segment is already clipped against the near and far planes.
    float depth0 = inside_ndc_depth(c0);
    float depth1 = inside_ndc_depth(c1);
""")
        if self.enable_fade:
            code.append("""
    float line_fade0 = mix(fade0, fade1, t0);
    float line_fade1 = mix(fade0, fade1, t1);
""")
        if self.enable_vertex_color:
            code.append("""
    vec4 line_color0 = mix(color0, color1, t0);
    vec4 line_color1 = mix(color0, color1, t1);
""")
        # The quad is emitted counter-clockwise on screen so it is not removed by face culling.
        # Note: The quad is flat on screen and its depth is linear in screen space, so its corners are emitted with
        # w = 1. With very different w at both ends, some drivers do not interpolate the line coordinates
        # linearly in screen space, even if they are declared noperspective, which breaks the line.
        for point, screen, along, sign in (
            ('0', 'start_screen', '-start_extension', '+'),
            ('0', 'start_screen', '-start_extension', '-'),
            ('1', 'end_screen', 'segment_length + end_extension', '+'),
            ('1', 'end_screen', 'segment_length + end_extension', '-'),
        ):
            code.append(f"    corner_ndc = ({screen} {sign} offset) / win_size * 2.0 - 1.0;")
            code.append(f"    gl_Position = vec4(corner_ndc, depth{point}, 1.0);")
            code.append(f"    line_coord = vec2({along}, {sign}total_half_px);")
            code.append("    line_length = segment_length;")
            code.append("    line_neighbours = vec4(local_prev, local_next);")
            if self.enable_fade:
                code.append(f"    line_fade = line_fade{point};")
            if self.enable_vertex_color:
                code.append(f"    line_vertex_color = line_color{point};")
            code.append("    EmitVertex();")
        code.append("    EndPrimitive();")
