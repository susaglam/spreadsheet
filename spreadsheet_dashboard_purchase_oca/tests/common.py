# Copyright 2026 Codesnap
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Purchase-specific additions to the shared dashboard contract.

The workbook checks themselves live in
``spreadsheet_dashboard_oca/tests/common.py``, which every dashboard module of
this repository uses; what is left here is the one thing only the two purchase
dashboards assert - that they sit in the "Purchases" section, in order.
"""

from odoo.tests import TransactionCase

try:
    from odoo.addons.spreadsheet_dashboard_oca.tests.common import (
        DashboardDataCase as SharedDashboardDataCase,
    )
except ImportError:  # pragma: no cover - a deploy that left that module behind
    # This module does NOT depend on spreadsheet_dashboard_oca: the contract
    # only has to be on the addons path. The import runs while this module is
    # loaded with tests enabled, so without the fallback a missing or older
    # copy takes down the whole registry load rather than failing one test
    # (klon20, 2026-12-08).
    class SharedDashboardDataCase(TransactionCase):
        allow_inherited_tests_method = True

        def test_shared_dashboard_contract_is_missing(self):
            self.skipTest(
                "spreadsheet_dashboard_oca is not on the addons path, or is "
                "older than the copy that carries tests/common.py"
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
