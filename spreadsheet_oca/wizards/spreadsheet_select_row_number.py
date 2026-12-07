# Copyright 2024 Tecnativa - Carlos Roca
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class SpreadsheetSelectRowNumber(models.TransientModel):
    _name = "spreadsheet.select.row.number"
    _description = "Select number of rows to duplicate row"

    dynamic_rows = fields.Boolean(
        help=(
            "Checked: the inserted formula keeps following new records, so the table "
            "grows by itself and the number below is only the size it starts at."
        ),
    )
    number_of_rows = fields.Integer(
        help=(
            "How many rows the inserted table starts with. Example: 10 for a top-ten "
            "list. More rows mean a slower first load."
        ),
    )
