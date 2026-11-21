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


"""
Fake objects shared by the tests
"""


class FakeEventCtrl:
    """Minimal replacement of the event controller, keeping track of the accepted events."""

    def __init__(self):
        self.handlers = {}

    def accept(self, event, method, extraArgs=[]):
        self.handlers[event] = (method, extraArgs)

    def ignore(self, event):
        self.handlers.pop(event, None)

    def send(self, event):
        method, extra_args = self.handlers[event]
        method(*extra_args)
