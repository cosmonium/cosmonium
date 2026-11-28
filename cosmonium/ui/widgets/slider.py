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

"""A horizontal slider with a rounded track, a progress fill and a glyph or box thumb."""

from __future__ import annotations

from direct.gui import DirectGuiGlobals as DGG
from direct.gui.DirectFrame import DirectFrame
from direct.gui.DirectSlider import DirectSlider

from .glyph import center_glyph
from .rounded_geom import rounded_geom


class SkinnedSlider(DirectSlider):
    """
    A DirectButton styled and decorated by its skin:
    - The track can have rounded ends (`trackRadius`) and is thinner than the widget, so that the
      thumb can be bigger than the track while the whole height of the thumb stays clickable
    - The part of the track before the thumb is filled with its own color (the `fill` component)
    - The thumb can be a glyph

    Note: Only horizontal sliders are decorated.
    """

    def __init__(self, parent=None, **kw):
        """
        Args:
            parent: The node the slider is attached to
            kw: The options of a DirectSlider, plus `trackThickness`, `trackRadius` and `fillRadius` and the
                options of the `fill` component, as set by the skin
        """
        optiondefs = (
            # Thickness of the track, in pixels. A fraction of the height of the widget, given
            # by `frameVisibleScale`, when not set.
            ('trackThickness', None, DGG.INITOPT),
            # Radius of the track corners, in pixels. The track is a square box when 0
            ('trackRadius', 0, DGG.INITOPT),
            # Radius of the corners of the filled part of the track, in pixels
            ('fillRadius', 0, DGG.INITOPT),
        )
        # The colors of the track and of its fill are painted by rounded geometry, the frames are transparent
        self._track_color = kw.get('frameColor')
        self._fill_geom_color = kw.get('fill_frameColor')
        if kw.get('trackRadius'):
            kw['frameColor'] = (0, 0, 0, 0)
        self._decorated = False
        self.defineoptions(kw, optiondefs)
        DirectSlider.__init__(self, parent, **kw)

        self.fill = self.createcomponent(
            'fill',
            (),
            None,
            DirectFrame,
            (self,),
            relief=DGG.FLAT,
            borderWidth=(0, 0),
            frameColor=(0, 0, 0, 0),
            state=DGG.DISABLED,
            sortOrder=-1,
        )
        self.initialiseoptions(SkinnedSlider)

        if self['orientation'] != DGG.HORIZONTAL:
            self.fill.hide()
        else:
            center_glyph(self.thumb)
            self._decorated = True
            self._layout()

    def setFrameSize(self, fClearFrame=0):
        """Resize the frame, and the track with it: a layout can change the size of the frame of a widget."""
        DirectSlider.setFrameSize(self, fClearFrame)
        if self._decorated:
            self._layout()

    @property
    def _track_length(self) -> float:
        """Helper to get the length of the track."""
        frame = self['frameSize']
        return frame[1] - frame[0]

    @property
    def _track_thickness(self) -> float:
        """Helper to get the thickness of the track."""
        thickness = self['trackThickness']
        if thickness is not None:
            return thickness
        frame = self['frameSize']
        return (frame[3] - frame[2]) * self['frameVisibleScale'][1]

    @property
    def _track_center(self) -> float:
        """The height of the middle of the track."""
        frame = self['frameSize']
        return (frame[2] + frame[3]) / 2

    def _layout(self) -> None:
        """Place the track and its fill in the frame of the slider."""
        frame = self['frameSize']
        height = frame[3] - frame[2]
        if self['trackThickness'] is not None and height > 0:
            # The track keeps its thickness when the frame is made taller than the thumb
            self['frameVisibleScale'] = (1, min(1.0, self['trackThickness'] / height))
        self._layout_track()
        self._update_fill()

    def _layout_track(self) -> None:
        """Place the track in the frame of the slider."""
        radius = self['trackRadius']
        if not radius or self._track_color is None:
            return
        frame = self['frameSize']
        thickness = self._track_thickness
        self['geom'] = rounded_geom(
            (self._track_length, thickness),
            radius,
            self._track_color,
            origin=(frame[0], self._track_center + thickness / 2),
        )

    def _update_fill(self) -> None:
        """Resize the fill so that it ends under the center of the thumb."""
        if not self._decorated or self['orientation'] != DGG.HORIZONTAL:
            return
        frame = self['frameSize']
        thickness = self._track_thickness
        thumb_frame = self.thumb['frameSize'] or (0.0, 0.0, 0.0, 0.0)
        thumb_width = thumb_frame[1] - thumb_frame[0]
        travel = self._track_length - thumb_width
        thumb_center = frame[0] + thumb_width / 2 + self.getRatio() * travel
        length = thumb_center - frame[0]
        radius = self['fillRadius']
        color = self._fill_geom_color or (0, 0, 0, 0)
        # The fill is moved as a whole, its top left corner on the left of the track
        self.fill.set_pos(frame[0], 0, self._track_center + thickness / 2)
        if radius and self._fill_geom_color is not None:
            # Never narrower than two corners, the thumb hides the difference
            length = max(length, 2 * radius)
            # The frame itself stays invisible but must have the size of the geometry: the geometry
            # of a frame without bounds is culled.
            self.fill['frameColor'] = (0, 0, 0, 0)
            self.fill['geom'] = rounded_geom((length, thickness), radius, color)
        else:
            self.fill['frameColor'] = color
        self.fill['frameSize'] = (0, length, -thickness, 0)

    def commandFunc(self):
        """Move the fill with the thumb, then call the command of the slider."""
        self._update_fill()
        DirectSlider.commandFunc(self)
