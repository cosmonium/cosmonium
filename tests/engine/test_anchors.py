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


import pytest

from cosmonium.engine.anchors import OriginAnchor, StellarAnchor, SystemAnchor


def make_anchor(name):
    return OriginAnchor(0, None, name)


class TestAsciiName:
    """Test AnchorBase.get_ascii_name()."""

    @pytest.mark.parametrize(
        "name, expected",
        [
            ("Sirius", "Sirius"),
            ("Alpha Centauri", "AlphaxCentauri"),
            ("HIP 32349", "HIPx32349"),
            ("Sol-3", "Solx3"),
            ("2007 OR10", "x2007xOR10"),
            ("", "x"),
        ],
    )
    def test_ascii_names(self, name, expected):
        assert make_anchor(name).get_ascii_name() == expected

    @pytest.mark.parametrize(
        "name, expected",
        [
            # U+2019 (right single quotation mark) is a 3 bytes sequence in UTF-8: e2 80 99
            ("Hi’iaka", "Hixiaka"),
            ("Namaka’s", "Namakaxs"),
            # 2 bytes sequence, c3 a9
            ("Éris", "xris"),
            ("Cañon", "Caxon"),
            # 4 bytes sequence
            ("A\U0001f680B", "AxB"),
        ],
    )
    def test_non_ascii_characters_are_replaced_as_a_whole(self, name, expected):
        ascii_name = make_anchor(name).get_ascii_name()
        assert ascii_name == expected
        # Must always be a valid, pure ASCII string (the C++ version used to return invalid UTF-8)
        assert ascii_name.isascii()
        assert ascii_name.encode("utf-8").decode("utf-8") == ascii_name


def translate_anchor(anchor, translations):
    """Translate the names of an anchor like the YAML parsers do."""
    names = anchor.get_names()
    for index in range(names.get_num_names()):
        entry = names.get_name_entry(index)
        translated = translations.get(entry.value)
        if translated is not None:
            names.set_translated(index, translated)


def make_system():
    """Create a system like the Solar System: the Sun is the primary and the planets are its children."""
    system = SystemAnchor(None, None, None, None, ["Sol System"])
    for name, translated in [("Sun", "Soleil"), ("Mercury", "Mercure"), ("Venus", "Vénus"), ("Ceres", None)]:
        child = StellarAnchor(StellarAnchor.Reflective, None, None, None, None, [name])
        if translated is not None:
            translate_anchor(child, {name: translated})
        system.add_child(child)
    return system


class TestFindByName:
    """Test the lookup of the children of a system by name."""

    def test_find_untranslated_name(self):
        system = make_system()
        assert system.find_child_by_name("Mercury").get_name() == "Mercure"

    def test_find_translated_name(self):
        system = make_system()
        assert system.find_child_by_name("Mercure").get_name() == "Mercure"

    def test_find_is_case_insensitive(self):
        system = make_system()
        assert system.find_child_by_name("mercury").get_name() == "Mercure"
        assert system.find_child_by_name("VÉNUS").get_name() == "Vénus"
        assert system.find_child_by_name("venus").get_name() == "Vénus"

    def test_find_not_translated_name(self):
        system = make_system()
        assert system.find_child_by_name("Ceres").get_name() == "Ceres"

    def test_find_unknown_name(self):
        system = make_system()
        assert system.find_child_by_name("Pluto") is None

    def test_find_by_path_with_untranslated_names(self):
        system = make_system()
        assert system.find_by_path("Sun").get_name() == "Soleil"
        assert system.find_by_path(["Venus"]).get_name() == "Vénus"

    def test_remove_child_unregisters_all_the_names(self):
        system = make_system()
        mercury = system.find_child_by_name("Mercury")
        system.remove_child(mercury)
        assert system.find_child_by_name("Mercury") is None
        assert system.find_child_by_name("Mercure") is None
        assert system.find_child_by_name("Venus") is not None

    def test_remove_not_translated_child(self):
        system = make_system()
        system.remove_child(system.find_child_by_name("Ceres"))
        assert system.find_child_by_name("Ceres") is None
