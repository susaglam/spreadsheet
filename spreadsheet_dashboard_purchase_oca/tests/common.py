# Copyright 2026 Codesnap
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Purchase-specific additions to the shared dashboard contract.

The workbook checks themselves live in
``spreadsheet_dashboard_oca/tests/common.py``, which every dashboard module of
this repository uses; what is left here is the one thing only the two purchase
dashboards assert - that they sit in the "Purchases" section, in order.
"""

from odoo.addons.spreadsheet_dashboard_oca.tests.common import (
    DashboardDataCase as SharedDashboardDataCase,
)

PURCHASES_SECTION_XMLID = (
    "spreadsheet_dashboard_purchase_oca.spreadsheet_dashboard_group_purchase"
)


class DashboardDataCase(SharedDashboardDataCase):
    def assert_in_purchases_section(self, sequence):
        section = self.env.ref(PURCHASES_SECTION_XMLID)
        self.assertEqual(self.dashboard.dashboard_group_id, section)
        self.assertEqual(self.dashboard.sequence, sequence)
        self.assertTrue(self.dashboard.is_published)
