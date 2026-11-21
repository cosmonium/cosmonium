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


from __future__ import annotations

from math import pi
from typing import TYPE_CHECKING, Optional

from direct.showbase.ShowBaseGlobal import globalClock
from panda3d.core import LQuaterniond, LVector3d

from .. import settings
from ..astro import units
from .interactive import InteractiveNavigationController

if TYPE_CHECKING:
    from ..engine.anchors import AnchorBase


class WalkNav(InteractiveNavigationController):
    """Surface-walk (fly) navigation controller.

    Moves an observer along the surface of a target body, following the terrain
    curvature so that the altitude above the surface is maintained.

    Available actions are:
    * ``move-forward``, ``move-backward``: move along the surface.
    * ``turn-left``, ``turn-right``: yaw left / right.
    * ``pitch-up``, ``pitch-down``: pitch the camera up / down.
    * ``roll-left``, ``roll-right``: roll the camera.
    * ``approach``, ``recede``: move closer to / further from the surface.
    * ``wheel-approach``, ``wheel-recede``: same as above, triggered by the mouse wheel.
    * ``fast``: move at 10x speed while engaged.

    Requires a target body to be set via :meth:`set_target`.
    """

    #: Rotation rate in radians per second.
    rot_step_per_sec = pi / 4
    #: Base movement speed in kilometres (converted from metres by :mod:`~cosmonium.astro.units`).
    speed = 10 * units.m
    #: Rate of altitude change per tick when Home/End is pressed.
    distance_speed = 2.0

    def __init__(self) -> None:
        InteractiveNavigationController.__init__(self)
        self.target: Optional[AnchorBase] = None
        self.speed_factor = 1.0
        for action in (
            'move-forward',
            'move-backward',
            'turn-left',
            'turn-right',
            'pitch-up',
            'pitch-down',
            'roll-left',
            'roll-right',
            'approach',
            'recede',
        ):
            self.add_hold_action(action)
        self.add_wheel_actions()
        self.add_action('fast', self.fast, self.slow)

    @property
    def body(self):
        """The body of the target, its surface geometry is needed to walk on it."""
        return self.target.body if self.target is not None else None

    def get_name(self) -> str:
        """Return the human-readable name for this navigation mode.

        Returns:
            Display name string.
        """
        return 'Fly'

    def get_id(self) -> str:
        """Return the stable identifier for this navigation mode.

        Returns:
            Short ASCII identifier string.
        """
        return 'walk'

    def require_target(self) -> bool:
        """This controller requires a target body.

        Returns:
            True.
        """
        return True

    def set_target(self, target: AnchorBase) -> None:
        """Set the surface body that the observer walks on.

        Args:
            target: Anchor of a celestial body or scene object with surface geometry.
        """
        self.target = target

    def fast(self) -> None:
        """Engage fast movement (10x base speed)."""
        self.speed_factor = 10.0

    def slow(self) -> None:
        """Return to normal movement speed."""
        self.speed_factor = 1.0

    def update(self, time: float, dt: float) -> None:
        """Advance surface-walk state by one tick.

        Handles forward/backward stepping, yaw/pitch/roll rotation, and altitude
        adjustment via the approach/recede actions or the mouse wheel.

        Args:
            time: Current simulation time (seconds, unused here).
            dt: Elapsed time since the previous tick (seconds).
        """
        if self.key_map['move-forward']:
            self.step(self.speed * self.speed_factor * dt)

        if self.key_map['move-backward']:
            self.step(-self.speed * self.speed_factor * dt)

        if self.key_map['turn-left']:
            self.turn(LVector3d.up(), self.rot_step_per_sec * dt)

        if self.key_map['turn-right']:
            self.turn(LVector3d.up(), -self.rot_step_per_sec * dt)

        if self.key_map['pitch-up']:
            self.turn(LVector3d.right(), self.rot_step_per_sec * dt)

        if self.key_map['pitch-down']:
            self.turn(LVector3d.right(), -self.rot_step_per_sec * dt)

        if self.key_map['roll-left']:
            self.turn(LVector3d.forward(), self.rot_step_per_sec * dt)

        if self.key_map['roll-right']:
            self.turn(LVector3d.forward(), -self.rot_step_per_sec * dt)

        if self.key_map['approach']:
            self.change_altitude(self.distance_speed * dt)

        if self.key_map['recede']:
            self.change_altitude(-self.distance_speed * dt)

        if self.wheel_event_time + self.wheel_event_duration > globalClock.get_real_time():
            distance = self.wheel_direction
            self.change_altitude(distance * self.distance_speed * dt)

    def step(self, distance: float) -> None:
        """Move the observer along the surface by *distance* kilometres.

        The movement direction is derived from the observer's forward orientation
        projected onto the local surface tangent plane, so that the observer
        hugs the terrain regardless of the body's curvature.

        Args:
            distance: Signed distance to travel (positive = forward).
        """
        object_position = self.controller.get_local_position()
        _lon, _lat, normal = self.body.get_tangent_plane_under(object_position)
        surface_point = self.body.get_point_under(self.controller.get_local_position())
        direction = self.controller.get_local_position() - surface_point
        altitude = direction.dot(normal)
        direction = self.controller.get_absolute_orientation().xform(LVector3d.forward())
        projected = direction - normal * direction.dot(normal)
        projected.normalize()
        new_position = self.body.get_point_under(object_position + projected * distance)
        _lon, _lat, normal = self.body.get_tangent_plane_under(new_position)
        self.controller.set_local_position(new_position + normal * altitude)

    def change_altitude(self, rate: float) -> None:
        """Adjust the observer's altitude above the surface.

        If the observer would fall below the minimum safe altitude
        (settings.min_altitude) it is snapped to that value
        instead.

        Args:
            rate: Fractional altitude change; positive moves away from the
                surface, negative moves towards it.
        """
        if rate == 0.0:
            return
        tangent, binormal, normal = self.body.get_tangent_plane_under(self.controller.get_local_position())
        surface_point = self.body.get_point_under(self.controller.get_local_position())
        direction = self.controller.get_local_position() - surface_point
        altitude = direction.dot(normal)
        if altitude > 0:
            if rate < 0 or altitude >= settings.min_altitude:
                self.controller.delta_local(-normal * altitude * rate)
        else:
            self.controller.set_local_position(surface_point + settings.min_altitude * normal)

    def turn(self, axis: LVector3d, angle: float) -> None:
        """Apply an incremental rotation to the movement controller.

        Args:
            axis: Unit vector (in local frame) to rotate around.
            angle: Rotation amount in radians.
        """
        rot = LQuaterniond()
        rot.setFromAxisAngleRad(angle, axis)
        self.controller.step_turn(rot)
