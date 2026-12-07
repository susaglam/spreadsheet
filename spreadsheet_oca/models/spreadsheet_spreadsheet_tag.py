# Copyright 2022 CreuBlanca
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from random import randint

from odoo import fields, models


class SpreadsheetSpreadsheetTags(models.Model):
    _name = "spreadsheet.spreadsheet.tag"
    _description = "Spreadsheet Tag"

    def _get_default_color(self):
        return randint(1, 11)

    name = fields.Char(
        required=True,
        translate=True,
        help=(
            "The label on the tag chip. Keep it short: it has to fit on a card next to "
            "the others."
        ),
    )
    color = fields.Integer(
        default=lambda self: self._get_default_color(),
        help="Transparent tags are not visible in the kanban view",
    )

    _name_uniq = models.Constraint(
        "unique (name)",
        "A tag with the same name already exists.",
    )
