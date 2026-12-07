# Copyright 2022 CreuBlanca
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class SpreadsheetSpreadsheetImportMode(models.Model):
    _name = "spreadsheet.spreadsheet.import.mode"
    _description = "Import Mode"
    _order = "sequence asc"
    _rec_name = "name"

    sequence = fields.Integer(
        default=20,
        help=(
            "Order of this mode in the import dialog; the lowest number is offered "
            "first."
        ),
    )
    name = fields.Char(
        required=True,
        translate=True,
        help=(
            "What this mode is called in the import dialog, in the user's own language."
        ),
    )
    code = fields.Char(
        required=True,
        help=(
            "Technical key the import code branches on. Changing it on a mode that "
            "came with the module breaks the import: add a mode instead of renaming "
            "one."
        ),
    )
    group_ids = fields.Many2many(
        "res.groups",
        help=(
            "Only members of these groups are offered this mode. Leave it empty to "
            "offer it to everyone who may import."
        ),
    )
