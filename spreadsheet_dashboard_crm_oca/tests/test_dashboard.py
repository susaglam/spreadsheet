# Copyright 2026 Codesnap
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The CRM pipeline dashboard works against the live registry.

This module's own checks used to walk the workbook here; they are now the shared
contract in ``spreadsheet_dashboard_oca/tests/common.py``, which goes further -
field chains, domains, selection values, menu links, and actually running each
data source - and is used by every dashboard module of this repository. What
stays below is what only this dashboard can assert.

It guards the whole "scorecard points at a field that no longer exists" class of
bug (the removed ``won_count`` measure was one), because the user sees it as
``#ERROR`` cells and nothing else fails.
"""

from odoo.tests import tagged

from odoo.addons.spreadsheet_dashboard_oca.tests.common import (
    DashboardContract,
    DashboardDataCase,
)


@tagged("post_install", "-at_install")
class TestCrmPipelineDashboard(DashboardContract, DashboardDataCase):
    DASHBOARD_XMLIDS = (
        "spreadsheet_dashboard_crm_oca.spreadsheet_dashboard_crm_pipeline",
    )

    def test_workbook_reads_only_leads(self):
        """Every data source is a crm.lead one, as the global filters assume.

        The filters match on ``crm.lead`` chains, so a source on another model
        would silently ignore them.
        """
        self.assertEqual(self._models_used(), {"crm.lead"})

    def test_workbook_is_a_dict_with_sheets(self):
        self.assertIsInstance(self.data, dict)
        self.assertIn("sheets", self.data)
