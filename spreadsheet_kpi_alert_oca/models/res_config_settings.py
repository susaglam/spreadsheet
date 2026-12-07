# Copyright 2026 Codesnap
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    kpi_alert_default_cooldown_hours = fields.Integer(
        string="Default KPI Alert Cooldown (hours)",
        config_parameter="spreadsheet_kpi_alert_oca.default_cooldown_hours",
        help=(
            "How long an alert stays quiet after it has fired, so one bad figure does "
            "not send a message on every refresh. Example: 24 means at most one "
            "warning a day per alert. 0 sends one on every check."
        ),
        default=24,
    )
    kpi_alert_default_send_email = fields.Boolean(
        string="Send Email by Default on KPI Alert",
        config_parameter="spreadsheet_kpi_alert_oca.default_send_email",
        help=(
            "Whether a new alert also mails its followers, on top of the in-app "
            "notification. Leave it off while you are still tuning thresholds, then "
            "turn it on per alert once the figures are trustworthy."
        ),
        default=False,
    )
