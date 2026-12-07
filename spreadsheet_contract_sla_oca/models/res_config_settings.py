# Copyright 2026 Codesnap
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    contract_default_reminder_days = fields.Integer(
        string="Default Contract Renewal Reminder (days)",
        config_parameter="spreadsheet_contract.default_reminder_days",
        help=(
            "How many days before a contract's end date its renewal reminder goes out. "
            "Example: 30 warns you a month ahead, in time to renegotiate. Each "
            "contract can override it on its own form - this is only what new "
            "contracts start with."
        ),
        default=30,
    )
