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

from odoo.tests import TransactionCase, tagged

try:
    from odoo.addons.spreadsheet_dashboard_oca.tests.common import DashboardDataCase
except ImportError:  # pragma: no cover - a deploy that left that module behind
    # The contract lives in spreadsheet_dashboard_oca, which this module does
    # NOT depend on: it only has to be on the addons path. This import runs
    # while this module is loaded with tests enabled, so without the fallback a
    # missing or older copy takes down the whole registry load rather than
    # failing one test (klon20, 2026-12-08).
    class DashboardDataCase(TransactionCase):
        allow_inherited_tests_method = True

        def test_shared_dashboard_contract_is_missing(self):
            self.skipTest(
                "spreadsheet_dashboard_oca is not on the addons path, or is "
                "older than the copy that carries tests/common.py"
            )


@tagged("post_install", "-at_install")
class TestCrmPipelineDashboard(DashboardDataCase):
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
