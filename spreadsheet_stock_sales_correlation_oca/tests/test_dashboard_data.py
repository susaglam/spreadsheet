# Copyright 2026 Codesnap
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The dashboards this module ships work against the live registry.

Everything is inherited from the shared contract (see
``spreadsheet_dashboard_oca/tests/common.py``): every model, field, field chain,
menu and domain the workbook names must exist, the data sources must actually
run, and the core validator must accept the file. The dashboards are found from
the records this module declares, so adding one needs no change here.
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
class TestStockSalesCorrelationDashboard(DashboardDataCase):
    pass
