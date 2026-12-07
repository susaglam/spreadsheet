# Copyright 2026 Codesnap
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    public_share_default_expiry_days = fields.Integer(
        string="Default Share Link Expiry (days, 0 = no expiry)",
        config_parameter="spreadsheet_public_share.default_expiry_days",
        help=(
            "How long a new public link keeps working, counted from the day it is "
            "created. Example: 7 lets you send figures to a customer for a week, after "
            "which the link dies by itself. 0 means it never expires, so it keeps "
            "working for anyone who still has the address."
        ),
        default=0,
    )
    public_share_allow_download_default = fields.Boolean(
        string="Allow Download by Default",
        config_parameter="spreadsheet_public_share.allow_download_default",
        help=(
            "Whether a new public link offers the Excel download as well as the "
            "on-screen view. Off lets the visitor read the figures without taking the "
            "file; it can still be allowed per link."
        ),
        default=False,
    )
