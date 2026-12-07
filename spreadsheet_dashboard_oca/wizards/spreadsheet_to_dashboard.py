# Copyright 2025 Open User Systems
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import json

from odoo import api, fields, models


class SpreadsheetToDashboard(models.TransientModel):
    _name = "spreadsheet.to.dashboard"
    _description = "Create dashboard from spreadsheet"

    name = fields.Char(
        "Dashboard Name",
        required=True,
        compute="_compute_name",
        store=True,
        readonly=False,
        precompute=True,
        help=(
            "The name shown on the Dashboards menu. It starts as the spreadsheet's own "
            "name; change it when the dashboard should read differently from the "
            "working file - 'Sales - Monthly' for a spreadsheet called 'sales_wip'."
        ),
    )
    spreadsheet_id = fields.Many2one(
        "spreadsheet.spreadsheet",
        readonly=True,
        required=True,
        help=(
            "The spreadsheet this dashboard is built from. The dashboard gets a copy "
            "of it, so editing the spreadsheet afterwards does not change the "
            "dashboard."
        ),
    )
    dashboard_group_id = fields.Many2one(
        "spreadsheet.dashboard.group",
        string="Dashboard Section",
        required=True,
        help=(
            "The section the dashboard is filed under in the Dashboards menu, such as "
            "Sales or Purchases. Add one under Dashboards > Configuration > Dashboard "
            "Sections if none fits."
        ),
    )
    group_ids = fields.Many2many(
        "res.groups",
        default=lambda self: self._default_group_ids(),
        string="User Groups",
        help=(
            "Only members of these groups see the dashboard. Keep the default to match "
            "what new dashboards normally allow, or name one group - Sales / "
            "Administrator, say - to keep it inside a single team."
        ),
    )

    def _default_group_ids(self):
        return self.env["spreadsheet.dashboard"].default_get(["group_ids"])["group_ids"]

    @api.depends("spreadsheet_id.name")
    def _compute_name(self):
        for rec in self:
            rec.name = rec.spreadsheet_id.name

    def create_dashboard(self):
        self.ensure_one()
        spreadsheet_data = self.spreadsheet_id.get_spreadsheet_data()
        spreadsheet_raw = spreadsheet_data["spreadsheet_raw"]
        dashboard = self.env["spreadsheet.dashboard"].create(
            {
                "name": self.name,
                "dashboard_group_id": self.dashboard_group_id.id,
                "group_ids": self.group_ids.ids,
                "spreadsheet_data": json.dumps(spreadsheet_raw),
            }
        )
        return {
            "type": "ir.actions.client",
            "tag": "action_spreadsheet_dashboard",
            "name": self.name,
            "params": {
                "dashboard_id": dashboard.id,
            },
        }
