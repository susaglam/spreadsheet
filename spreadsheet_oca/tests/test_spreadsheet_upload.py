# Copyright 2026 Codesnap
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import zipfile
from io import BytesIO

from lxml import etree
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from odoo.exceptions import AccessError, UserError
from odoo.tests.common import TransactionCase, new_test_user, tagged

from odoo.addons.spreadsheet_oca.models.spreadsheet_spreadsheet import (
    _relative_targets,
)

CONTENT_TYPES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels"
 ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/{part}" ContentType="{content_type}"/>
</Types>"""

WORKBOOK_CT = (
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"
)
DOCUMENT_CT = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
)


def _zip_bytes(members):
    stream = BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, content in members.items():
            archive.writestr(name, content)
    return stream.getvalue()


NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


@tagged("post_install", "-at_install")
class TestSpreadsheetUpload(TransactionCase):
    """Uploading a file that is not an .xlsx workbook must teach, not crash."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = new_test_user(
            cls.env,
            login="sheet_upload_user",
            groups="base.group_user,spreadsheet_oca.group_user",
        )

    def _upload(self, name, content):
        # saas-19.4: ir.attachment has no `datas` field any more; a `datas`
        # value is dropped with a warning and the attachment is stored EMPTY.
        attachment = (
            self.env["ir.attachment"]
            .with_user(self.user)
            .create({"name": name, "raw": content})
        )
        # The scenario only proves something if the content really got stored.
        self.assertEqual(attachment.file_size, len(content))
        self.assertEqual(bytes(attachment.raw), content)
        return attachment

    def _assert_invalid_workbook(self, attachment):
        spreadsheets = (
            self.env["spreadsheet.spreadsheet"]
            .with_user(self.user)
            .with_context(lang="en_US")
        )
        with self.assertRaises(UserError) as caught:
            spreadsheets.create_document_from_attachment(attachment.ids)
        # AccessError subclasses UserError: pin the exact type.
        self.assertIs(type(caught.exception), UserError)
        self.assertNotIsInstance(caught.exception, AccessError)
        message = str(caught.exception)
        self.assertIn(attachment.name, message)
        self.assertIn("not a valid Excel workbook", message)
        self.assertFalse(
            self.env["spreadsheet.spreadsheet"].search([("name", "=", attachment.name)])
        )

    def test_invalid_workbook_raises_teaching_user_error(self):
        attachment = self._upload("budget.xlsx", b"this is not a zip archive")
        self._assert_invalid_workbook(attachment)

    def test_zip_that_is_not_a_workbook_is_rejected(self):
        # A valid ZIP (here a Word document) without an Excel workbook part
        # must not be turned into a broken spreadsheet.
        docx = _zip_bytes(
            {
                "[Content_Types].xml": CONTENT_TYPES_XML.format(
                    part="word/document.xml", content_type=DOCUMENT_CT
                ),
                "word/document.xml": "<w:document/>",
            }
        )
        attachment = self._upload("minutes.xlsx", docx)
        self._assert_invalid_workbook(attachment)
        # The uploaded file is kept so the user can retry.
        self.assertTrue(attachment.exists())

    def test_valid_workbook_is_imported(self):
        xlsx = _zip_bytes(
            {
                "[Content_Types].xml": CONTENT_TYPES_XML.format(
                    part="xl/workbook.xml", content_type=WORKBOOK_CT
                ),
                "xl/workbook.xml": "<workbook/>",
                "_rels/.rels": "<Relationships/>",
                "docProps/thumbnail.jpeg": "not extracted",
            }
        )
        attachment = self._upload("forecast.xlsx", xlsx)
        action = (
            self.env["spreadsheet.spreadsheet"]
            .with_user(self.user)
            .create_document_from_attachment(attachment.ids)
        )
        sheet = self.env["spreadsheet.spreadsheet"].browse(action["res_id"])
        self.assertEqual(sheet.name, "forecast.xlsx")
        self.assertEqual(sheet.owner_id, self.user)
        self.assertEqual(
            set(sheet.spreadsheet_raw),
            {"[Content_Types].xml", "xl/workbook.xml", "_rels/.rels"},
        )
        self.assertFalse(attachment.exists())

    def _made_by_a_program(self):
        """A workbook as openpyxl writes it, texts and colors included."""
        book = Workbook()
        sheet = book.active
        sheet.append(["Room", "Bathroom & toilet", 12.5])
        sheet.append(["=1+1", " spaces ", None])
        sheet["A1"].fill = PatternFill("solid", fgColor="024057")
        sheet["A1"].font = Font(bold=True, color="FFFFFF")
        stream = BytesIO()
        book.save(stream)
        attachment = self._upload("program.xlsx", stream.getvalue())
        return self.env["spreadsheet.spreadsheet"]._extract_xlsx_attachment(attachment)

    def _texts(self, parts, sheet="xl/worksheets/sheet1.xml"):
        """{cell: text}, read as o-spreadsheet reads it: the shared list only."""
        shared = [
            "".join(item.itertext())
            for item in etree.fromstring(
                parts["xl/sharedStrings.xml"].encode()
            ).iterfind("m:si", NS)
        ]
        root = etree.fromstring(parts[sheet].encode())
        return {
            cell.get("r"): shared[int(cell.findtext("m:v", namespaces=NS))]
            for cell in root.iterfind(".//m:c[@t='s']", NS)
        }

    def test_a_workbook_made_by_a_program_keeps_its_texts(self):
        # The reader ignores a text that stands in the cell itself: the sheet
        # opened with its numbers and without one word (2026-12-28).
        parts = self._made_by_a_program()
        texts = self._texts(parts)
        self.assertEqual(texts["A1"], "Room")
        self.assertEqual(texts["B1"], "Bathroom & toilet")
        self.assertEqual(texts["B2"], " spaces ")
        self.assertNotIn("inlineStr", parts["xl/worksheets/sheet1.xml"])
        self.assertIn("/xl/sharedStrings.xml", parts["[Content_Types].xml"])
        for part in parts.values():
            etree.fromstring(part.encode())

    def test_a_workbook_made_by_a_program_is_found_and_colored(self):
        parts = self._made_by_a_program()
        # The reader compares the whole target with the path from xl/workbook.xml.
        self.assertIn(
            'Target="worksheets/sheet1.xml"', parts["xl/_rels/workbook.xml.rels"]
        )
        self.assertNotIn('"/xl/', parts["xl/_rels/workbook.xml.rels"])
        self.assertIn('Target="xl/workbook.xml"', parts["_rels/.rels"])
        self.assertIn('rgb="FF024057"', parts["xl/styles.xml"])
        self.assertNotIn('rgb="00', parts["xl/styles.xml"])

    def test_texts_in_the_cell_join_an_existing_shared_list(self):
        main = f'xmlns="{NS["m"]}"'
        parts = {
            "[Content_Types].xml": CONTENT_TYPES_XML.format(
                part="xl/workbook.xml", content_type=WORKBOOK_CT
            ),
            "xl/workbook.xml": "<workbook/>",
            "xl/sharedStrings.xml": f"<sst {main} count='1'><si><t>old</t></si></sst>",
            "xl/worksheets/sheet1.xml": (
                f"<worksheet {main}><sheetData><row r='1'>"
                "<c r='A1' t='s'><v>0</v></c>"
                "<c r='B1' t='inlineStr'><is><t>new</t></is></c>"
                "<c r='C1' t='inlineStr'/><c r='D1'><v>7</v></c>"
                "</row></sheetData></worksheet>"
            ),
        }
        before = parts["[Content_Types].xml"]
        attachment = self._upload("both.xlsx", _zip_bytes(parts))
        result = self.env["spreadsheet.spreadsheet"]._extract_xlsx_attachment(
            attachment
        )
        self.assertEqual(self._texts(result), {"A1": "old", "B1": "new"})
        self.assertEqual(result["[Content_Types].xml"], before)

    def test_a_drawing_is_found_from_the_folder_of_its_sheet(self):
        text = '<Relationship Target="/xl/drawings/drawing1.xml" Id="rId1"/>'
        self.assertEqual(
            _relative_targets("xl/worksheets/_rels/sheet1.xml.rels", text),
            '<Relationship Target="../drawings/drawing1.xml" Id="rId1"/>',
        )
        web = '<Relationship Target="https://x.example/xl/a" TargetMode="External"/>'
        self.assertEqual(_relative_targets("xl/_rels/workbook.xml.rels", web), web)
