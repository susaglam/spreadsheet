# Copyright 2026 Codesnap
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    refresh_default_interval_hours = fields.Integer(
        string="Default Refresh Interval (hours)",
        config_parameter="spreadsheet_scheduled_refresh.default_interval_hours",
        help=(
            "How often a newly scheduled refresh recomputes its spreadsheet's Odoo "
            "data. Example: 24 refreshes a report once a night, 1 suits a dashboard "
            "watched through the day. Each schedule can be set on its own form."
        ),
        default=24,
    )
