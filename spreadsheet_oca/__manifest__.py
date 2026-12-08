# Copyright 2022 CreuBlanca
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

{
    "name": "Spreadsheet Oca",
    "summary": "Allow to edit spreadsheets",
    "version": "20.0.1.0.6",
    "license": "AGPL-3",
    "author": "CreuBlanca,Odoo Community Association (OCA)",
    "website": "https://github.com/OCA/spreadsheet",
    "depends": ["spreadsheet", "base_sparse_field", "bus"],
    "data": [
        "security/security.xml",
        "security/ir.access.csv",
        "views/spreadsheet_spreadsheet.xml",
        "views/res_config_settings_views.xml",
        "data/spreadsheet_spreadsheet_import_mode.xml",
        "wizards/spreadsheet_select_row_number.xml",
        "wizards/spreadsheet_spreadsheet_import.xml",
    ],
    "demo": ["demo/spreadsheet_spreadsheet.xml"],
    # The three *_controller.xml files are PREPENDED, and that is the whole
    # reason the "Add to spreadsheet" button shows up at all on the views that
    # matter. They extend web.ListView.Buttons / PivotView.Buttons /
    # GraphView.Buttons, and core modules make `t-inherit-mode="primary"`
    # COPIES of those templates: account (Invoicing), crm, hr_expense, loyalty,
    # project, sale_management, web_tour for the list one, hr_holidays and
    # project for the graph one. A copy is resolved against its parent as the
    # parent stood in the copy's own asset block - web/static/src/core/
    # templates.js breaks out of the extension loop on `otherBlockId > blockId`
    # - so an extension registered after the copy never reaches it. Declared in
    # module order ours lands last, and the button was missing from every
    # Invoicing list while working everywhere else (erp.badkamertien.nl,
    # 2026-12-08). Prepending puts our extension in the first block of the
    # bundle, before anything can copy the parent. Each file must stay in the
    # same bundle as the copies it has to reach: the list one in assets_web,
    # the graph/pivot ones in assets_backend_lazy, where the lazy view copies
    # are. Do NOT fold them back into the plain list below.
    "assets": {
        "web.assets_web": [
            ("prepend", "spreadsheet_oca/static/src/spreadsheet/list_controller.xml"),
            "spreadsheet_oca/static/src/spreadsheet_tree/spreadsheet_tree_view.esm.js",
            "spreadsheet_oca/static/src/spreadsheet_tree/spreadsheet_tree_view.xml",
            "spreadsheet_oca/static/src/spreadsheet/spreadsheet.scss",
            "spreadsheet_oca/static/src/spreadsheet/spreadsheet_action.esm.js",
            "spreadsheet_oca/static/src/spreadsheet/list_controller.esm.js",
        ],
        "web.assets_backend_lazy": [
            ("prepend", "spreadsheet_oca/static/src/spreadsheet/pivot_controller.xml"),
            ("prepend", "spreadsheet_oca/static/src/spreadsheet/graph_controller.xml"),
            "spreadsheet_oca/static/src/spreadsheet/pivot_controller.esm.js",
            "spreadsheet_oca/static/src/spreadsheet/graph_controller.esm.js",
        ],
        "web.assets_tests": [
            "spreadsheet_oca/static/tests/tours/**/*",
        ],
        "spreadsheet.o_spreadsheet": [
            "spreadsheet_oca/static/src/spreadsheet/bundle/spreadsheet.xml",
            "spreadsheet_oca/static/src/spreadsheet/bundle/image_file_store.esm.js",
            "spreadsheet_oca/static/src/spreadsheet/bundle/filter.esm.js",
            "spreadsheet_oca/static/src/spreadsheet/bundle/filter_panel_datasources.esm.js",
            "spreadsheet_oca/static/src/spreadsheet/bundle/spreadsheet_renderer.esm.js",
            "spreadsheet_oca/static/src/spreadsheet/bundle/spreadsheet_controlpanel.esm.js",
            "spreadsheet_oca/static/src/spreadsheet/bundle/spreadsheet_action.esm.js",
            "spreadsheet_oca/static/src/spreadsheet/bundle/chart_panels.esm.js",
        ],
    },
}
