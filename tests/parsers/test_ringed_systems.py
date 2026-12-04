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

"""Tests of the parsing of the bodies with rings."""

import gettext

import pytest

from cosmonium.objects.universe import Universe
from cosmonium.parsers.objectparser import ObjectYamlParser, universeYamlParser
from cosmonium.parsers.yamlparser import YamlModuleParser


@pytest.fixture(scope='module')
def parsers():
    try:
        from cosmonium.parsers.parsers import register_parsers
    except ImportError as e:
        pytest.skip("Parsers cannot be loaded: %s" % e)
    YamlModuleParser.set_translation(gettext.NullTranslations())
    register_parsers()


def parse(data):
    """Parse the data as a child of the universe."""
    universe = Universe(1e30)
    universeYamlParser.set_universe(universe)
    ObjectYamlParser.decode_objects_list(data, parent=universe)
    return universe


def ringed_system(name):
    return {
        'system': {
            'name': name + ' System',
            'children': [
                {'planet': {'name': name, 'radius': 1000, 'rings': {'inner-radius': 1200, 'outer-radius': 2000}}},
                {'moon': {'name': name + ' Moon', 'radius': 10}},
            ],
        }
    }


def get_system(universe, name):
    system = universe.find_child_by_name(name + ' System')
    assert system is not None
    return system


@pytest.mark.usefixtures('parsers')
class TestRingedSystem:
    def test_primary_is_the_planet(self):
        system = get_system(parse([ringed_system('Ringedplanet')]), 'Ringedplanet')
        assert system.primary is not None
        assert system.primary.get_name() == 'Ringedplanet'
        assert not system.primary.is_system()

    def test_planet_is_not_wrapped_in_another_system(self):
        system = get_system(parse([ringed_system('Wrappedplanet')]), 'Wrappedplanet')
        names = [child.get_name() for child in system.children]
        assert names == ['Wrappedplanet', "Wrappedplanet's rings", 'Wrappedplanet Moon']
        assert not any(child.is_system() for child in system.children)

    def test_rings_are_aligned_on_the_planet(self):
        system = get_system(parse([ringed_system('Alignedplanet')]), 'Alignedplanet')
        rings = system.find_child_by_name("Alignedplanet's rings")
        assert rings.orbit.frame.anchor is system.primary

    def test_children_are_found_by_path(self):
        universe = parse([ringed_system('Pathplanet')])
        assert universe.find_by_path('Pathplanet System/Pathplanet').get_name() == 'Pathplanet'
        assert universe.find_by_path('Pathplanet System/Pathplanet Moon').get_name() == 'Pathplanet Moon'

    def test_primary_is_only_set_by_the_system(self):
        """The system is left without primary while its children are parsed."""
        system = get_system(parse([ringed_system('Lateplanet')]), 'Lateplanet')
        # Set once all the children have been parsed
        assert system.primary is system.children[0]


@pytest.mark.usefixtures('parsers')
class TestRingedMoon:
    def test_moon_with_rings_gets_its_own_system(self):
        data = [
            {
                'system': {
                    'name': 'Mooned System',
                    'children': [
                        {'planet': {'name': 'Mooned', 'radius': 1000}},
                        {
                            'moon': {
                                'name': 'Ringedmoon',
                                'radius': 100,
                                'rings': {'inner-radius': 1200, 'outer-radius': 2000},
                            }
                        },
                    ],
                }
            }
        ]
        system = get_system(parse(data), 'Mooned')
        assert system.primary.get_name() == 'Mooned'
        moon_system = system.find_child_by_name('Ringedmoon System')
        assert moon_system is not None
        assert moon_system.primary.get_name() == 'Ringedmoon'
        assert [child.get_name() for child in moon_system.children] == ['Ringedmoon', "Ringedmoon's rings"]
