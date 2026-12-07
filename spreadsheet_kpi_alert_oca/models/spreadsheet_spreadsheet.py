# Copyright 2026 Codesnap
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class SpreadsheetSpreadsheet(models.Model):
    _inherit = "spreadsheet.spreadsheet"

    kpi_alert_ids = fields.One2many(
        "spreadsheet.kpi.alert",
        "spreadsheet_id",
        string="KPI Alerts",
        help=(
            "The alerts watching cells of this spreadsheet. Each one has its own "
            "threshold, its own followers and its own quiet time after it fires."
        ),
    )
    kpi_alert_count = fields.Integer(
        compute="_compute_kpi_alert_count",
        string="KPI Alert Count",
        help=(
            "How many alerts watch this spreadsheet, shown on the button that opens "
            "them."
        ),
    )

    @api.depends("kpi_alert_ids")
    def _compute_kpi_alert_count(self):
        for rec in self:
            rec.kpi_alert_count = len(rec.kpi_alert_ids)
