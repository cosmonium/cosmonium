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
Unit tests for the key bindings schema and loader
"""

import os
import tempfile

import pytest
from pydantic import ValidationError

from cosmonium.parsers.schemas.keybindings import KeyBindingsConfig
from cosmonium.parsers.validator import ConfigValidationError
from cosmonium.ui.keybindings import KeyBindingsLoader, KeyBindingsMixin, release_event_for
from tests.fakes import FakeEventCtrl


def make_config(bindings):
    return KeyBindingsConfig.model_validate({'bindings': bindings})


class TestKeyBindingsConfig:
    def test_single_key_is_converted_to_a_list(self):
        config = make_config({'forward': 'arrow_up'})
        assert config.bindings == {'forward': ['arrow_up']}

    def test_list_of_keys(self):
        config = make_config({'forward': ['arrow_up', 'w']})
        assert config.resolve('linux') == {'forward': ['arrow_up', 'w']}

    def test_action_without_key(self):
        config = make_config({'forward': []})
        assert config.resolve('linux') == {'forward': []}

    def test_no_bindings(self):
        assert KeyBindingsConfig.model_validate({}).resolve('linux') == {}

    def test_single_key_with_platforms_is_converted_to_a_list(self):
        config = make_config({'roll': {'key': 'alt-arrow_left', 'platforms': ['macos']}})
        assert config.resolve('macos') == {'roll': ['alt-arrow_left']}
        assert config.resolve('linux') == {'roll': []}

    def test_platform_specific_keys(self):
        config = make_config(
            {
                'roll': [
                    {'key': 'control-arrow_left', 'platforms': ['linux', 'windows']},
                    {'key': 'alt-arrow_left', 'platforms': ['macos']},
                    'r',
                ]
            }
        )
        assert config.resolve('linux') == {'roll': ['control-arrow_left', 'r']}
        assert config.resolve('windows') == {'roll': ['control-arrow_left', 'r']}
        assert config.resolve('macos') == {'roll': ['alt-arrow_left', 'r']}

    def test_unknown_platform_is_rejected(self):
        with pytest.raises(ValidationError):
            make_config({'roll': {'key': 'r', 'platforms': ['amiga']}})

    def test_unknown_key_field_is_rejected(self):
        with pytest.raises(ValidationError):
            make_config({'roll': {'key': 'r', 'plaftorms': ['linux']}})

    def test_empty_key_is_rejected(self):
        with pytest.raises(ValidationError):
            make_config({'roll': ['']})
        with pytest.raises(ValidationError):
            make_config({'roll': {'key': ''}})

    def test_unknown_top_level_field_is_rejected(self):
        with pytest.raises(ValidationError):
            KeyBindingsConfig.model_validate({'binding': {'roll': 'r'}})


class TestKeyBindingsLoader:
    @pytest.fixture
    def write_file(self):
        with tempfile.TemporaryDirectory() as directory:

            def write(content):
                path = os.path.join(directory, 'bindings.yaml')
                with open(path, 'w') as f:
                    f.write(content)
                return path

            yield write

    def test_load(self, write_file):
        path = write_file("""
bindings:
  forward: arrow_up
  backward: [arrow_down, s]
  roll:
    - key: control-arrow_left
      platforms: [linux]
""")
        config = KeyBindingsLoader().load(path)
        assert config.resolve('linux') == {
            'forward': ['arrow_up'],
            'backward': ['arrow_down', 's'],
            'roll': ['control-arrow_left'],
        }

    def test_missing_file(self):
        with pytest.raises(ConfigValidationError, match='missing.yaml'):
            KeyBindingsLoader().load(os.path.join(tempfile.gettempdir(), 'cosmonium-no-such-dir', 'missing.yaml'))

    def test_invalid_file_reports_the_file_and_the_field(self, write_file):
        path = write_file("bindings:\n  forward: {key: arrow_up, platforms: [amiga]}\n")
        with pytest.raises(ConfigValidationError) as e:
            KeyBindingsLoader().load(path)
        assert path in str(e.value)
        assert 'platforms' in str(e.value)


class TestReleaseEvent:
    @pytest.mark.parametrize(
        'key,expected',
        [
            ('arrow_up', 'arrow_up-up'),
            ('shift-arrow_up', 'arrow_up-up'),
            ('shift-control-alt-arrow_up', 'arrow_up-up'),
            ('mouse3', 'mouse3-up'),
            ('shift-mouse3', 'mouse3-up'),
            ('a', 'a-up'),
            ('shift--', '--up'),
            ('-', '--up'),
        ],
    )
    def test_release_event(self, key, expected):
        assert release_event_for(key) == expected


class FakeController(KeyBindingsMixin):
    """Minimal controller declaring two actions."""

    def __init__(self):
        self.init_bindings()
        self.add_action('look-back', lambda: None)
        self.add_action('mouse-rotate', lambda: None)

    def get_id(self):
        return 'fake'


class TestKeyBindingsMixin:
    def test_no_bindings_registers_nothing(self):
        controller = FakeController()
        event_ctrl = FakeEventCtrl()
        controller.register_bindings(event_ctrl)
        assert controller.bindings == {}
        assert event_ctrl.handlers == {}

    def test_unknown_action_is_rejected(self):
        controller = FakeController()
        with pytest.raises(ConfigValidationError) as e:
            controller.set_bindings(make_config({'look-back': '*', 'dance': 'd'}), 'fake.yaml')
        assert 'dance' in str(e.value)
        assert 'fake.yaml' in str(e.value)
        assert 'controller' in str(e.value)
        assert 'look-back' in str(e.value)  # the supported actions are listed

    def test_bindings_are_registered_and_removed(self):
        controller = FakeController()
        controller.set_bindings(make_config({'look-back': 'b', 'mouse-rotate': 'mouse2'}))
        event_ctrl = FakeEventCtrl()
        controller.register_bindings(event_ctrl)
        assert set(event_ctrl.handlers) == {'b', 'mouse2'}
        controller.remove_bindings(event_ctrl)
        assert event_ctrl.handlers == {}

    def test_rebinding_while_registered_replaces_the_events(self):
        controller = FakeController()
        controller.set_bindings(make_config({'look-back': 'b'}))
        event_ctrl = FakeEventCtrl()
        controller.register_bindings(event_ctrl)
        controller.set_bindings(make_config({'look-back': 'x'}))
        assert set(event_ctrl.handlers) == {'x'}

    def test_hold_action_follows_its_key(self):
        controller = FakeController()
        controller.add_hold_action('move-forward')
        controller.set_bindings(make_config({'move-forward': 'w'}))
        event_ctrl = FakeEventCtrl()
        controller.register_bindings(event_ctrl)
        assert set(event_ctrl.handlers) == {'w', 'w-up'}

        event_ctrl.send('w')
        assert controller.key_map['move-forward'] == 1
        event_ctrl.send('w-up')
        assert controller.key_map['move-forward'] == 0

    def test_action_bound_to_several_keys(self):
        controller = FakeController()
        controller.add_hold_action('turn-left')
        controller.set_bindings(make_config({'turn-left': ['arrow_left', 'shift-arrow_left']}))
        event_ctrl = FakeEventCtrl()
        controller.register_bindings(event_ctrl)

        event_ctrl.send('shift-arrow_left')
        assert controller.key_map['turn-left'] == 1
        event_ctrl.send('arrow_left-up')
        assert controller.key_map['turn-left'] == 0
        event_ctrl.send('arrow_left')
        assert controller.key_map['turn-left'] == 1

    def test_release_event_ignores_the_modifiers(self):
        controller = FakeController()
        controller.add_hold_action('rotate-up')
        controller.add_hold_action('orbit-up')
        controller.set_bindings(make_config({'rotate-up': 'arrow_up', 'orbit-up': 'shift-arrow_up'}))
        event_ctrl = FakeEventCtrl()
        controller.register_bindings(event_ctrl)

        event_ctrl.send('shift-arrow_up')
        assert controller.key_map['orbit-up'] == 1
        assert controller.key_map['rotate-up'] == 0
        # Panda3D does not add the modifiers to the release event
        event_ctrl.send('arrow_up-up')
        assert controller.key_map['orbit-up'] == 0
        assert controller.key_map['rotate-up'] == 0

    def test_two_actions_bound_to_the_same_key(self):
        controller = FakeController()
        controller.add_hold_action('accelerate')
        controller.add_hold_action('decelerate')
        controller.set_bindings(make_config({'accelerate': 'a', 'decelerate': 'a'}))
        event_ctrl = FakeEventCtrl()
        controller.register_bindings(event_ctrl)

        event_ctrl.send('a')
        assert controller.key_map['accelerate'] == controller.key_map['decelerate'] == 1
        event_ctrl.send('a-up')
        assert controller.key_map['accelerate'] == controller.key_map['decelerate'] == 0

    def test_action_without_release_has_no_release_event(self):
        controller = FakeController()
        controller.set_bindings(make_config({'look-back': 'b'}))
        event_ctrl = FakeEventCtrl()
        controller.register_bindings(event_ctrl)
        assert set(event_ctrl.handlers) == {'b'}

    def test_press_and_release_callbacks(self):
        calls = []
        controller = FakeController()
        controller.add_action('fast', lambda: calls.append('press'), lambda: calls.append('release'))
        controller.set_bindings(make_config({'fast': 'shift-a'}))
        event_ctrl = FakeEventCtrl()
        controller.register_bindings(event_ctrl)

        event_ctrl.send('shift-a')
        assert calls == ['press']
        event_ctrl.send('a-up')
        assert calls == ['press', 'release']

    def test_register_resets_the_state_of_the_hold_actions(self):
        controller = FakeController()
        controller.add_hold_action('move-forward')
        controller.set_bindings(make_config({'move-forward': 'w'}))
        event_ctrl = FakeEventCtrl()
        controller.register_bindings(event_ctrl)
        event_ctrl.send('w')
        controller.remove_bindings(event_ctrl)
        controller.register_bindings(event_ctrl)
        assert controller.key_map['move-forward'] == 0

    @pytest.mark.parametrize(
        'platform,expected',
        [('linux', 'control-arrow_left'), ('windows', 'control-arrow_left'), ('macos', 'alt-arrow_left')],
    )
    def test_platform_specific_keys(self, monkeypatch, platform, expected):
        monkeypatch.setattr('cosmonium.ui.keybindings.keybindings.current_platform', lambda: platform)
        controller = FakeController()
        controller.add_hold_action('roll-left')
        controller.set_bindings(
            make_config(
                {
                    'roll-left': [
                        {'key': 'control-arrow_left', 'platforms': ['linux', 'windows']},
                        {'key': 'alt-arrow_left', 'platforms': ['macos']},
                    ]
                }
            )
        )
        event_ctrl = FakeEventCtrl()
        controller.register_bindings(event_ctrl)
        assert controller.bindings == {'roll-left': [expected]}
        assert set(event_ctrl.handlers) == {expected, 'arrow_left-up'}
