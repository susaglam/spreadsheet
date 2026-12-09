# Copyright 2026 Codesnap
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""20.0.1.0.7: reload the four guide workbooks that nobody has edited.

``data/help_spreadsheets.xml`` is ``noupdate="1"``, so ``-u`` never rewrites a
guide's ``spreadsheet_binary_data``: an existing database keeps the workbook it
was installed with for ever. That is deliberate -- a user may have edited a
guide, and the guides are ordinary ``spreadsheet.spreadsheet`` records they are
free to change -- but it also froze two improvements out of every live
database:

* 20.0.1.0.6 rewrote all four workbooks from the o-spreadsheet data revision
  19.3.10 to 19.5.1 (``tools/migrate_workbooks.mjs``). A 19.3.10 guide still
  loads, because the browser runs the missing migration step on every open, but
  it is one step away from the day Odoo prunes that step;
* 20.0.1.0.7 replaced the leftover ``chartOdooMenusReferences`` key with the
  ``odooLinkReferences`` the 19.5.1 format uses (Odoo's step "19.1.1" in
  ``addons/spreadsheet/static/src/o_spreadsheet/migration.js`` renames it; a
  file that already declares a later revision skips the step, so the four
  guides were the only workbooks in this repository still carrying the old
  name). Both are empty for the guides, so nothing behaved differently -- but
  ``addons/spreadsheet/utils/validate_data.py`` reads the old name, and a
  workbook that says 19.5.1 should look like one.

This script brings those databases in line with the files this version ships.
A guide is only reloaded when BOTH hold:

1. it carries no ``spreadsheet.oca.revision`` row. Revisions are replayed on
   top of the stored workbook when the spreadsheet opens, and they would not
   fit a different one;
2. the stored workbook's fingerprint (see ``_guide_fingerprint``) is one this
   module is known to have put there -- a state it shipped, or the state the
   20.0 editor writes back when a guide is merely opened and closed. Anything
   else is somebody's own workbook and is kept.

Why (2) is enough on its own to recognise an edit: the editor saves through
``spreadsheet_raw`` when the user leaves the spreadsheet
(``spreadsheet_renderer.esm.js``, ``useSetupAction({beforeLeave})``), and
``spreadsheet.abstract.write()`` deletes the revision rows when it does, so a
guide that was edited and left ends up with no revisions either. What it does
NOT end up with is the same fingerprint: ``revisionId`` is part of the stored
JSON and every dispatched edit moves it off ``START_REVISION``. An edited guide
therefore never matches a fingerprint below, whatever its revision count.

Every guide is reloaded in its own savepoint and failures are logged, not
raised: this script must never abort an upgrade. Re-running it changes nothing
-- once a guide holds the shipped file its fingerprint is no longer listed.

Maintaining the list: whenever ``data/files/guide_*.json`` changes, add the
fingerprint the file had BEFORE the change to that guide's set, and bump the
module version so this folder's successor runs. ``test_guide_content.py``
fails when the current file's own fingerprint is listed (which would rewrite
every guide on every upgrade) and when a listed state is unreachable.
Computing one::

    python -c "import hashlib,json,sys;d=json.load(open(sys.argv[1],
    encoding='utf-8'));print(hashlib.sha256(json.dumps(d,sort_keys=True,
    separators=(',',':')).encode()).hexdigest())" <file.json>
"""

import hashlib
import json
import logging

from odoo.api import SUPERUSER_ID, Environment
from odoo.tools import file_open
from odoo.tools.binary import BinaryBytes

_logger = logging.getLogger(__name__)

MODULE = "spreadsheet_help_oca"

# xmlid -> every fingerprint this module is known to have stored, EXCEPT the
# one the current data/files/<xmlid>.json has. Sources, per line:
#
#   [TR 19.2] / [TR 19.4]  the ASCII-Turkish workbooks shipped before
#                          saas~19.4.1.0.2 (git 94141f1, c05e28f). The
#                          saas~19.4.1.0.2 script already reloads these; they
#                          are repeated so this one is self-sufficient when
#                          that step was skipped or failed.
#   [EN 19.3.10]           the English workbook of saas~19.4.1.0.2 .. 20.0.1.0.3
#                          (git 5c390f7, unchanged by the 20.0 port 9c758d9).
#                          This is what erp.badkamertien.nl held on 2026-12-09.
#   [EN 19.5.1 old key]    20.0.1.0.6 (git 968968b): data revision 19.5.1 but
#                          still "chartOdooMenusReferences". What a database
#                          installed fresh on 20.0.1.0.3 .. 20.0.1.0.6 holds.
#   [editor round-trip]    not a shipped state: the same workbook as the line
#                          above it, after the 20.0 editor opened it, ran the
#                          19.5.1 step itself and saved on leave. Equal in
#                          content, so this only replaces the editor's
#                          "squished" cells (a run of similar formulas stored
#                          as offsets, see spreadsheet_version_history_oca/
#                          tools/cell_data.py) with the plain strings the file
#                          ships. Measured on erp.badkamertien.nl, 2026-12-09.
SUPERSEDED_GUIDE_FINGERPRINTS = {
    "guide_forecast": {
        # [TR 19.2] [TR 19.4]
        "812a20f69238d05eb8e9ddf45ca22bb07a8cf9aadf83a0eff66afa5abba63c94",
        # [EN 19.3.10]
        "51950e943ae942912a9a20c2c208442681842085684090bf44cb18d149201562",
        # [EN 19.5.1 old key]
        "2541e67702bb3a15a76d3c11fa29a2374335f916d5a1c24bd2621ba6c9c0baee",
    },
    "guide_period": {
        # [TR 19.2] [TR 19.4]
        "c40cbbf91507bc2aa3ae28e1454a9939a4364d977108f4636245c3df2881a293",
        # [EN 19.3.10]
        "d612eb52c7f560cff1e23f942afb48abba5b2b9ce19b8ab8663ac1993236a661",
        # [EN 19.5.1 old key]
        "3d1a2359700114e58b4c667bb969647f753ef564b37764054b9ad663a53ea08c",
    },
    "guide_core": {
        # [TR 19.2]
        "9a93547abac895319a37ff9f44e7e35573f3611ccf28b228c969441d8bbb1951",
        # [TR 19.4]
        "8d04754bdf679ed1cd192b5632e1bfa3cd1f49fc2626857f575af1c2250bd99c",
        # [EN 19.3.10]
        "6a1f24e7a84a0d2ab5d55a5b0b017f533d68bcd814f6515f5c83702c0077c643",
        # [EN 19.5.1 old key]
        "6a773d41aded8b10ce8d15db20c309b8b0d1ec7b427a62f83f6ed30a3ce89e16",
        # [editor round-trip] of the line above
        "da2a77235740eb8ead365f68a93b23bae4d12b83df19c3ba54c7ad75a9b972d5",
    },
    "guide_features": {
        # [TR 19.2] [TR 19.4]
        "25d5313e191025f59ac6b6acc63671f2b030131e349b0c9ee4b15cdbe30ae10a",
        # [EN 19.3.10]
        "34269ec421d0bc9e990018dbe2cd7b58d47f41940ddd8d839b2944726c849d4a",
        # [EN 19.5.1 old key]
        "b8a4b6d5a609b382190bf6e7bef9979540b270180a1cbacf8eec33752bb5b742",
        # The editor round-trip of guide_features is byte-identical to the file
        # 20.0.1.0.7 ships (it has no squishable formula run), so it is the
        # current fingerprint and must NOT be listed here.
    },
}


def _guide_fingerprint(content):
    """SHA-256 of a workbook's parsed JSON, or None when it is not JSON.

    Parsing first makes the comparison independent of line endings and
    indentation (a checkout with CRLF line endings stores other bytes).
    Kept byte-for-byte in step with the saas~19.4.1.0.2 script, so a
    fingerprint computed by either is comparable with the other's.
    """
    try:
        data = json.loads(bytes(content or b"").decode("utf-8"))
    except (TypeError, ValueError):  # UnicodeDecodeError is a ValueError
        return None
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _reload_guide(env, xmlid, superseded):
    """Replace one guide's workbook with the shipped file, or explain why not."""
    guide = env.ref(f"{MODULE}.{xmlid}", raise_if_not_found=False)
    if not guide or guide._name != "spreadsheet.spreadsheet":
        return
    if env["spreadsheet.oca.revision"].search_count(
        [("model", "=", guide._name), ("res_id", "=", guide.id)], limit=1
    ):
        _logger.info(
            "%s: guide %s has collaborative edits; its workbook is kept",
            MODULE,
            xmlid,
        )
        return
    stored = _guide_fingerprint(guide.spreadsheet_binary_data)
    if stored not in superseded:
        # Either already the shipped workbook (the usual case, and why this
        # script is idempotent) or somebody else's. Both are left alone.
        return
    with file_open(f"{MODULE}/data/files/{xmlid}.json", "rb") as file:
        guide.spreadsheet_binary_data = BinaryBytes(file.read())
    _logger.info("%s: guide %s reloaded from the shipped workbook", MODULE, xmlid)


def migrate(cr, version):
    if not version:
        return
    env = Environment(cr, SUPERUSER_ID, {})
    for xmlid, superseded in SUPERSEDED_GUIDE_FINGERPRINTS.items():
        try:
            with cr.savepoint():
                _reload_guide(env, xmlid, superseded)
        except Exception:
            _logger.warning(
                "%s: guide %s could not be reloaded; it keeps the workbook it "
                "has. Open Spreadsheets > %s to check it.",
                MODULE,
                xmlid,
                xmlid,
                exc_info=True,
            )
