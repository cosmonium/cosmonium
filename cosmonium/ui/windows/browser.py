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


import traceback
import webbrowser

from ... import settings
from .uiwindow import UIWindow

cefpanda_valid = False
try:
    import cefpanda

    cefpanda_valid = True
except ModuleNotFoundError:
    print("WARNING: cefpython3 not installed, web pages will be opened in the system browser")
except Exception:
    print("ERROR: Could not load cefpanda")
    traceback.print_exc()


class Browser(UIWindow):
    def __init__(self, parent=None):
        UIWindow.__init__(self, parent=parent)
        self.renderer = None

    def create_layout(self):
        self.layout = cefpanda.CefDirectFrameTarget((1, 1), 600, 800)
        if self.renderer is None:
            self.renderer = cefpanda.CEFPanda(self.layout, settings.use_srgb)
            self.renderer.use_mouse = False
        else:
            self.renderer.set_target(self.layout)
        self.layout.create()
        self.window = self.create_window_frame("Browser")

    @staticmethod
    def is_integrated_available():
        """Return True if the integrated browser can be used on this system."""
        return cefpanda_valid

    def use_integrated(self):
        """Return True if the url should be opened in the integrated browser."""
        return cefpanda_valid and settings.use_integrated_browser

    def load(self, url):
        if self.use_integrated():
            self.show()
            self.renderer.load_url(url)
            self.renderer.use_mouse = True
        else:
            self.open_system_browser(url)

    def open_system_browser(self, url):
        try:
            opened = webbrowser.open(url, new=1)
        except Exception:
            print("Could not open the system browser")
            traceback.print_exc()
            return
        if not opened:
            print("Could not open the system browser for", url)

    def show(self):
        if not cefpanda_valid:
            return
        UIWindow.show(self)

    def destroy(self):
        if self.renderer is not None:
            self.renderer.load_url("about:blank")
            self.renderer.use_mouse = False
        super().destroy()
