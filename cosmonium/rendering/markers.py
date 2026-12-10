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


from dataclasses import dataclass

from panda3d.core import LColor

from ..components.annotations.marker import ObjectMarker
from ..components.annotations.marker_shape import MarkerShape


@dataclass(slots=True)
class MarkerData:
    """Configuration for a single object marker.

    Attributes:
        color: RGBA color as an LColor.
        size: Marker radius in pixels.
        symbol: A MarkerShape enum value.
        label: Optional text label shown alongside the marker.
        occludable: When False the marker renders on top of all geometry.
    """

    color: LColor
    size: float
    symbol: MarkerShape
    label: str | None
    occludable: bool


class Markers:
    """Manages per-object markers, similar to how Labels manages object labels.

    Markers are placed individually on specific celestial objects and persist
    across visibility changes: the visual instance is created or destroyed as
    the object enters/leaves the visible set, but the marker configuration is
    retained until explicitly removed.

    The registry is keyed by anchor and the markers only read anchor data, so a
    marked object does not need its Python object.
    """

    DEFAULT_SIZE = 10.0
    DEFAULT_SYMBOL = MarkerShape.DIAMOND

    def __init__(self, context):
        # Application, providing the annotation style
        self.context = context
        # anchor -> MarkerData (persistent marker configuration)
        self.marker_data = {}
        # anchor -> ObjectMarker (active visual instance, only while the object is visible)
        self.active_markers = {}
        # flat list of active ObjectMarker instances for update iteration
        self.markers = []

    def is_marked(self, anchor):
        """Return True if the object has a marker configured.

        Args:
            anchor: The anchor of the object to check.

        Returns:
            True if the object has a marker configured, False otherwise.
        """
        return anchor in self.marker_data

    def mark(self, anchor, color=None, size=None, symbol=None, label=None, occludable=False):
        """Set a marker on the object, replacing any existing one.

        Args:
            anchor: The anchor of the object to mark.
            color: RGBA color as an LColor (or 4-tuple). Defaults to the color of the skin.
            size: Marker radius in pixels. Defaults to 10.
            symbol: A MarkerShape enum value. Defaults to DIAMOND.
            label: Optional text label shown alongside the marker symbol.
            occludable: When False the marker renders on top of all geometry.
        """
        if color is None:
            color = self.context.annotation_style.get_line_color('marker')
        if size is None:
            size = self.DEFAULT_SIZE
        if symbol is None:
            symbol = self.DEFAULT_SYMBOL
        if not isinstance(color, LColor):
            color = LColor(*color)

        # Replace any existing active instance so the new settings take effect immediately.
        if anchor in self.active_markers:
            self._destroy_instance(anchor)

        self.marker_data[anchor] = MarkerData(color, size, symbol, label, occludable)

        # If the anchor already has a scene_anchor (i.e. it is currently visible),
        # create the visual instance right away.
        if anchor.scene_anchor is not None and (anchor.visible or anchor.resolved):
            self._create_instance(anchor)

    def unmark(self, anchor):
        """Remove the marker from the object.

        Args:
            anchor: The anchor of the object to unmark.
        """
        self._destroy_instance(anchor)
        self.marker_data.pop(anchor, None)

    def unmark_all(self):
        """Remove all markers."""
        for anchor in list(self.active_markers.keys()):
            self._destroy_instance(anchor)
        self.marker_data.clear()

    def toggle_mark(self, anchor, color=None, size=None, symbol=None, label=None, occludable=True):
        """Toggle the marker on the object: remove it if already marked, else add it.

        Args:
            anchor: The anchor of the object to toggle.
            color: Marker color as an LColor (or 4-tuple). Defaults to the color of the skin.
            size: Marker radius in pixels. Defaults to 10.
            symbol: A MarkerShape enum value. Defaults to DIAMOND.
            label: Optional text label shown alongside the marker symbol.
            occludable: When False the marker renders on top of all geometry.
        """
        if self.is_marked(anchor):
            self.unmark(anchor)
        else:
            self.mark(anchor, color=color, size=size, symbol=symbol, label=label, occludable=occludable)

    # ------------------------------------------------------------------
    # Visibility lifecycle hooks called from the main engine update loop.
    # ------------------------------------------------------------------

    def on_visible(self, anchor):
        """Called when the object enters the visible set.

        Creates the marker visual instance if the object is configured to be marked.

        Args:
            anchor: The anchor that became visible.
        """
        if anchor in self.marker_data and anchor not in self.active_markers:
            self._create_instance(anchor)

    def on_invisible(self, anchor):
        """Called when the object leaves the visible set.

        Destroys the active marker instance while retaining the marker configuration.

        Args:
            anchor: The anchor that became invisible.
        """
        self._destroy_instance(anchor)

    # ------------------------------------------------------------------
    # Per-frame update delegated to the active marker instances.
    # ------------------------------------------------------------------

    def update_obs(self, observer):
        """Update observer position for all active markers.

        Args:
            observer: The observer position.
        """
        for marker in self.markers:
            marker.update_obs(observer)

    def check_visibility(self, frustum, pixel_size):
        """Check visibility of all active markers.

        Args:
            frustum: The view frustum.
            pixel_size: Pixel size parameter.
        """
        for marker in self.markers:
            marker.check_visibility(frustum, pixel_size)

    def check_and_create_instance(self, scene_manager, camera_pos, camera_rot):
        """Check and create instances for all active markers.

        Args:
            scene_manager: The scene manager.
            camera_pos: Camera position.
            camera_rot: Camera rotation.
        """
        for marker in self.markers:
            marker.check_and_create_instance(scene_manager, camera_pos, camera_rot)

    def check_and_update_instance(self, scene_manager, camera_pos, camera_rot):
        """Check and update instances for all active markers.

        Args:
            scene_manager: The scene manager.
            camera_pos: Camera position.
            camera_rot: Camera rotation.
        """
        for marker in self.markers:
            marker.check_and_update_instance(scene_manager, camera_pos, camera_rot)

    # ------------------------------------------------------------------
    # Internal helpers.
    # ------------------------------------------------------------------

    def _create_instance(self, anchor):
        data = self.marker_data[anchor]
        marker = ObjectMarker(
            anchor.get_ascii_name() + '-marker',
            anchor,
            data.color,
            data.size,
            data.symbol,
            data.label,
            data.occludable,
        )
        marker.set_scene_anchor(anchor.scene_anchor)
        self.active_markers[anchor] = marker
        self.markers.append(marker)

    def _destroy_instance(self, anchor):
        marker = self.active_markers.pop(anchor, None)
        if marker is not None:
            self.markers.remove(marker)
            marker.remove_instance()
