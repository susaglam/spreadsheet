# Copyright 2026 Codesnap
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The dashboards this module ships work against the live registry.

Everything is in the shared contract (see
``spreadsheet_dashboard_oca/tests/common.py``): every model, field, field chain,
menu and domain the workbook names must exist, the data sources must actually
run, and the core validator must accept the file. The dashboards are found from
the records this module declares, so adding one needs no change here.
"""

from odoo.tests import tagged

from odoo.addons.spreadsheet_dashboard_oca.tests.common import (
    DashboardContract,
    DashboardDataCase,
)


@tagged("post_install", "-at_install")
class TestStockSalesCorrelationDashboard(DashboardContract, DashboardDataCase):
    pass
