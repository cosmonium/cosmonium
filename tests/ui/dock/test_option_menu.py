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

"""Unit tests for the option menu of the dock."""

from types import SimpleNamespace

import pytest
from direct.showbase import ShowBaseGlobal
from panda3d.core import NodePath

from cosmonium.ui.dock.option_menu import OptionMenuDockWidget, _DockOptionMenu
from cosmonium.ui.skin import Selector, UISkin, UISkinEntry


class FakeDock:
    """The part of a dock an option menu relies on."""

    def __init__(self, location='bottom', direction='horizontal'):
        self.location = location
        self.direction = direction
        self.pinned = set()

    def pin(self, owner):
        self.pinned.add(owner)

    def unpin(self, owner):
        self.pinned.discard(owner)


@pytest.fixture
def render2d(monkeypatch):
    root = NodePath('render2d')
    monkeypatch.setattr(ShowBaseGlobal, 'render2d', root, raising=False)
    return root


def make_menu(dock, root, **kw):
    return _DockOptionMenu(
        dock,
        parent=root,
        items=['Low', 'Medium', 'High'],
        initialitem='Medium',
        scale=(10, 1, 10),
        relief=None,
        popupRadius=kw.pop('popupRadius', 4),
        **kw,
    )


class TestDockOptionMenu:
    def test_showing_the_list_pins_the_dock_and_hiding_it_unpins_it(self, render2d):
        dock = FakeDock()
        root = render2d.attach_new_node('root')
        root.set_scale(0.0001)
        menu = make_menu(dock, root)

        menu.showPopupMenu()
        assert menu in dock.pinned
        menu.hidePopupMenu()

        assert menu not in dock.pinned


class TestOptionMenuDockWidget:
    def test_the_menu_is_created_from_the_skin(self):
        skin = UISkin()
        base = UISkinEntry(Selector(None, None, None, None), {})
        base.font_size = lambda element, skin: 12
        base.background_color = (0, 0, 0, 1)
        base.text_color = (1, 1, 1, 1)
        skin.add_entry(base)
        entry = UISkinEntry(Selector('option-menu', None, None, None), {})
        entry.border_radius = lambda element, skin: 4
        skin.add_entry(entry)
        widget = OptionMenuDockWidget(['A', 'B'], 'set-option', selected=lambda: 'B')
        widget.create_element(SimpleNamespace(element=None))
        sent = []

        menu = widget.create(FakeDock(), NodePath('root'), SimpleNamespace(send=lambda *args: sent.append(args)), skin)

        assert menu.get() == 'B'
        assert menu['buttonRadius'] == 4
        menu.set('A')
        assert sent == [('set-option', ['A'])]
