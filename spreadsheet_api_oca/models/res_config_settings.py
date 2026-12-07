# Copyright 2026 Codesnap
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    api_default_rate_limit = fields.Integer(
        string="Default API Rate Limit (per minute)",
        config_parameter="spreadsheet_api.default_rate_limit_per_minute",
        help=(
            "How many requests one API token may make per minute. The budget is per "
            "token, so two integrations never eat into each other's. Example: 60 lets "
            "a dashboard poll once a second. A token can be given its own limit on its "
            "form - this is only what new tokens start with."
        ),
        default=60,
    )
    api_webhook_retry_max = fields.Integer(
        string="Maximum Webhook Retries",
        config_parameter="spreadsheet_api.webhook_retry_max",
        help=(
            "How many times a failed webhook delivery is tried again before it is "
            "given up and logged. Example: 3 gives the receiver four attempts in all. "
            "Set 0 to deliver once and never retry."
        ),
        default=3,
    )
    api_token_default_expiry_days = fields.Integer(
        string="Default Token Expiry (days, 0 = no expiry)",
        config_parameter="spreadsheet_api.default_expiry_days",
        help=(
            "How long a new API token stays valid, counted from the day it is created. "
            "Example: 90 makes a key stop working after three months, so one that "
            "leaks expires on its own. 0 means it never expires - fine for a server "
            "you run, risky for a key you hand out."
        ),
        default=0,
    )
