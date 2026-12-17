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

from ...bodyclass import bodyClasses
from ...events import EventsDispatcher
from ...parameters import ParametersGroup, ParametricFunctionParameter, SettingParameter, UserParameter
from ..managers.window_manager import WindowManager
from .browser import Browser
from .editor import ParamEditor


class Preferences(ParamEditor):
    def __init__(self, cosmonium, parent=None):
        ParamEditor.__init__(self, parent=parent)
        self.cosmonium = cosmonium

    def dpi_label(self, label):
        """Append the display zoom detected by the system to a label"""
        pipe = self.cosmonium.pipe
        if pipe is None:
            return label
        return label + " (" + _("detected: {zoom:.2f}x").format(zoom=pipe.display_zoom) + ")"

    def update_parameter(self, param):
        ParamEditor.update_parameter(self, param)
        self.cosmonium.update_settings()

    def make_entries(self):
        return ParametersGroup(
            _('Preferences'),
            [
                ParametersGroup(_('General'), self.make_general()),
                ParametersGroup(_('Orbits'), self.make_orbits()),
                ParametersGroup(_('Labels'), self.make_labels()),
                ParametersGroup(_('Render'), self.make_render()),
                ParametersGroup(_('UI'), self.make_ui()),
                ParametersGroup(_('Advanced'), self.make_advanced()),
                ParametersGroup(_('Debug'), self.make_debug()),
            ],
        )

    def make_general(self):
        groups = [
            ParametersGroup(
                _('Mouse'),
                [
                    SettingParameter(_('Invert mouse wheel'), 'invert_wheel', SettingParameter.TYPE_BOOL),
                ],
            ),
            ParametersGroup(
                _('Keyboard'),
                [
                    SettingParameter(_('Damped navigation keys'), 'damped_nav', SettingParameter.TYPE_BOOL),
                    SettingParameter(_('Invert Up/Down and Left/Right'), 'celestia_nav', SettingParameter.TYPE_BOOL),
                ],
            ),
        ]
        # The option is only meaningful if the integrated browser is available,
        # otherwise web pages are always opened in the system browser
        if Browser.is_integrated_available():
            groups.append(
                ParametersGroup(
                    _('Web'),
                    [
                        SettingParameter(
                            _('Use integrated browser'), 'use_integrated_browser', SettingParameter.TYPE_BOOL
                        ),
                    ],
                ),
            )
        return groups

    def make_orbits(self):
        orbits = [
            (_('Stars'), 'star'),
            (_('Planets'), 'planet'),
            (_('Dwarf planets'), 'dwarfplanet'),
            (_('Moons'), 'moon'),
            (_('Minor moons'), 'minormoon'),
            (_('Lost moons'), 'lostmoon'),
            (_('Comets'), 'comet'),
            (_('Asteroids'), 'asteroid'),
            (_('Interstellars'), 'interstellar'),
            (_('Spacecrafts'), 'spacecraft'),
        ]
        params = [SettingParameter(_('All orbits'), 'show_orbits', SettingParameter.TYPE_BOOL)]
        for label, param_name in orbits:
            params.append(
                ParametricFunctionParameter(
                    label,
                    param_name,
                    bodyClasses.set_show_orbit,
                    bodyClasses.get_show_orbit,
                    SettingParameter.TYPE_BOOL,
                )
            )
        return params

    def make_labels(self):
        labels = [
            (_('Galaxies'), 'galaxy'),
            # (_('Globular'), 'globular'),
            (_('Stars'), 'star'),
            (_('Planets'), 'planet'),
            (_('Dwarf planets'), 'dwarfplanet'),
            (_('Moons'), 'moon'),
            (_('Minor moons'), 'minormoon'),
            (_('Lost moons'), 'lostmoon'),
            (_('Comets'), 'comet'),
            (_('Asteroids'), 'asteroid'),
            (_('Interstellars'), 'interstellar'),
            (_('Spacecrafts'), 'spacecraft'),
            (_('Constellations'), 'constellation'),
            # (_('Locations'), 'location'),
        ]
        return [
            ParametersGroup(
                _('Labels'),
                [SettingParameter(_('All labels'), 'show_labels', SettingParameter.TYPE_BOOL)]
                + [
                    ParametricFunctionParameter(
                        label,
                        param_name,
                        bodyClasses.set_show_label,
                        bodyClasses.get_show_label,
                        SettingParameter.TYPE_BOOL,
                    )
                    for (label, param_name) in labels
                ],
            ),
            ParametersGroup(
                _('Fonts'),
                [
                    SettingParameter(
                        _("Label size multiplier"), 'label_size_multiplier', UserParameter.TYPE_FLOAT, [0.5, 3]
                    ),
                ],
            ),
        ]

    def make_render(self):
        return [
            ParametersGroup(
                _('Objects'),
                [
                    ParametricFunctionParameter(
                        _('Galaxies'), 'galaxy', bodyClasses.set_show, bodyClasses.get_show, SettingParameter.TYPE_BOOL
                    ),
                ],
            ),
            # ('shift-u', self.cosmonium.toggle_globulars)
            # ('^', self.cosmonium.toggle_nebulae)
            ParametersGroup(
                _('Components'),
                [
                    SettingParameter(_('Atmospheres'), 'show_atmospheres', SettingParameter.TYPE_BOOL),
                    SettingParameter(_('Clouds'), 'show_clouds', SettingParameter.TYPE_BOOL),
                ],
            ),
            # ('control-e', self.toggle_shadows)
            # ('control-l', self.cosmonium.toggle_nightsides)
            # ('control-t', self.cosmonium.toggle_comet_tails)
            ParametersGroup(
                _('Constellations'),
                [
                    SettingParameter(_('Boundaries'), 'show_boundaries', SettingParameter.TYPE_BOOL),
                    SettingParameter(_('Asterisms'), 'show_asterisms', SettingParameter.TYPE_BOOL),
                ],
            ),
            ParametersGroup(
                _('Grids'),
                [
                    SettingParameter(_('Equatorial'), 'show_equatorial_grid', SettingParameter.TYPE_BOOL),
                    SettingParameter(_('Ecliptic'), 'show_ecliptic_grid', SettingParameter.TYPE_BOOL),
                ],
            ),
            ParametersGroup(
                _('Annotations'),
                [
                    SettingParameter(_('Rotation axis'), 'show_rotation_axis', SettingParameter.TYPE_BOOL),
                    SettingParameter(_('Reference frame'), 'show_reference_axis', SettingParameter.TYPE_BOOL),
                ],
            ),
            ParametersGroup(
                _('Point-like objects'),
                [
                    SettingParameter(
                        self.dpi_label(_('scale with DPI')), 'point_scale_dpi_aware', SettingParameter.TYPE_BOOL
                    ),
                    SettingParameter(_("Custom point scale"), 'custom_point_scale', UserParameter.TYPE_FLOAT, [0.5, 2]),
                ],
            ),
        ]

    def make_ui(self):
        parameters = [
            SettingParameter(self.dpi_label(_("UI scale with DPI")), 'ui_scale_dpi_aware', UserParameter.TYPE_BOOL),
            SettingParameter(_("Custom UI scale"), 'custom_ui_scale', UserParameter.TYPE_FLOAT, [0.5, 2]),
            SettingParameter(_("Menu text size"), 'menu_text_size', UserParameter.TYPE_INT, [4, 32]),
        ]
        theme_manager = self.parent.theme_manager
        ui_configs = theme_manager.get_available_ui_configs()
        choices = [(None, "-default-")]
        choices += [(config_id, config_id) for config_id in ui_configs]
        parameters.append(
            ParametricFunctionParameter(
                _("UI configuration (requires restart)"),
                'ui_config',
                theme_manager.set_selected_ui_config,
                theme_manager.get_selected_ui_config,
                SettingParameter.TYPE_CHOICE,
                choices,
            )
        )
        variants = theme_manager.get_available_variants()
        choices = [(None, "-default-")]
        choices += [(variant.id, variant.label) for variant in variants]
        parameters.append(
            ParametricFunctionParameter(
                _("Theme (requires restart)"),
                'ui_skin_variant',
                theme_manager.set_selected_theme,
                theme_manager.get_selected_theme,
                SettingParameter.TYPE_CHOICE,
                choices,
            )
        )
        return [ParametersGroup(_('UI'), parameters)]

    def make_advanced(self):
        return [
            ParametersGroup(
                _('Render'),
                [
                    SettingParameter(_("Use horizon culling"), 'use_horizon_culling', UserParameter.TYPE_BOOL),
                    SettingParameter(_("Cull far patches"), 'cull_far_patches', UserParameter.TYPE_BOOL),
                    SettingParameter(
                        _("Cull far patches threshold"), 'cull_far_patches_threshold', UserParameter.TYPE_INT, [5, 25]
                    ),
                    SettingParameter(_("Shadow slope bias"), 'shadows_slope_scale_bias', UserParameter.TYPE_BOOL),
                    SettingParameter(_("Shadow PCF"), 'shadows_pcf_16', UserParameter.TYPE_BOOL),
                    SettingParameter(_("Shadow slope bias"), 'shadows_slope_scale_bias', UserParameter.TYPE_BOOL),
                ],
            ),
            ParametersGroup(
                _('OpenGL'),
                [
                    SettingParameter(_("Sync video"), 'sync_video', UserParameter.TYPE_BOOL),
                    SettingParameter(_("Multisampling"), 'multisamples', UserParameter.TYPE_INT, [0, 16]),
                ],
            ),
        ]

    def make_debug(self):
        return [
            ParametersGroup(
                _('Async'),
                [
                    SettingParameter(_("Sync data loading"), 'sync_data_load', UserParameter.TYPE_BOOL),
                    SettingParameter(_("Sync texture loading"), 'sync_texture_load', UserParameter.TYPE_BOOL),
                ],
            )
        ]


def _show_preferences_window():
    """Show the preferences window."""
    window_manager = WindowManager.instance()
    if not window_manager.get_window_by_id('preferences'):
        # TODO: Retrieve properly cosmonium instance
        window = Preferences(window_manager.gui.cosmonium, parent=window_manager.gui)
        window_manager.open_window(window, 'preferences')


def register_preferences_window():
    dispatcher = EventsDispatcher.instance()
    dispatcher.register('gui-show-preferences', _show_preferences_window)
