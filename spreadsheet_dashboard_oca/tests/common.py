# Copyright 2026 Codesnap
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""One contract for every dashboard workbook this repository ships.

A dashboard is JSON: nothing checks that the model, field, field chain, menu or
domain it names still exists. When one does not, the user gets ``#ERROR`` cells
or an empty chart instead of numbers, and no test fails. This case walks the
workbook and asserts each of those against the live registry.

Subclass it and the three generic checks run against every
``spreadsheet.dashboard`` the module under test declares - no xml-id to list::

    @tagged("post_install", "-at_install")
    class TestSaleDashboard(DashboardDataCase):
        pass

``allow_inherited_tests_method`` is what makes that work and is not optional:
Odoo's loader reads ``cls.__dict__`` only, so a subclass with an empty body runs
ZERO tests without it, silently (odoo/tests/loader.py, get_module_test_cases).
The same function skips a ``TestCase`` whose ``__module__`` is not the test
module being loaded, so importing this base does not run its tests twice.

Both workbook generations are understood, because the repository ships both: a
chart is an Odoo chart either through ``dataSource`` (19.3 onwards, also inside a
``carousel`` figure) or through the legacy ``odoo_*`` type, and a chart's menu
link comes either from ``odooLinkReferences`` or from the legacy
``chartOdooMenusReferences``.
"""

import json

from odoo.tests import TransactionCase
from odoo.tools.safe_eval import datetime as safe_datetime
from odoo.tools.safe_eval import safe_eval
from odoo.tools.view_validation import get_domain_value_names

TEMPORAL_TYPES = ("date", "datetime")
EQ_OPERATORS = ("=", "!=", "in", "not in")


class DashboardDataCase(TransactionCase):
    # Without this a subclass runs none of the test_ methods of this class and
    # reports nothing at all: see the module docstring.
    allow_inherited_tests_method = True
    DASHBOARD_XMLIDS = ()
    # Module whose dashboards are checked when DASHBOARD_XMLIDS is empty.
    # Defaults to the addon the subclass lives in.
    DASHBOARD_MODULE = None
    # Kept for the two tests written before this case took several dashboards.
    DASHBOARD_XMLID = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.dashboards = cls._resolve_dashboards()
        # `self.dashboard` / `self.data` stay meaningful for a single-dashboard
        # module, which is what every module in this repository ships today.
        cls.dashboard = cls.dashboards[:1]
        cls.data = cls._load_dashboard_data(cls.dashboard) if cls.dashboard else {}

    @classmethod
    def _addon_name(cls):
        if cls.DASHBOARD_MODULE:
            return cls.DASHBOARD_MODULE
        # odoo.addons.<addon>.tests.<file>
        parts = cls.__module__.split(".")
        return parts[2] if len(parts) > 2 and parts[0] == "odoo" else parts[0]

    @classmethod
    def _resolve_dashboards(cls):
        xmlids = list(cls.DASHBOARD_XMLIDS)
        if cls.DASHBOARD_XMLID:
            xmlids.append(cls.DASHBOARD_XMLID)
        if xmlids:
            dashboards = cls.env["spreadsheet.dashboard"].browse(
                [cls.env.ref(x).id for x in xmlids]
            )
        else:
            module = cls._addon_name()
            data = cls.env["ir.model.data"].search(
                [("model", "=", "spreadsheet.dashboard"), ("module", "=", module)],
                order="name",
            )
            dashboards = cls.env["spreadsheet.dashboard"].browse(data.mapped("res_id"))
        return dashboards.exists()

    @classmethod
    def _load_dashboard_data(cls, dashboard):
        """Return the workbook as a dict.

        ``spreadsheet_raw`` only exists when spreadsheet_dashboard_oca is
        installed; the core ``spreadsheet_data`` text compute always does.
        Never base64-decode ``spreadsheet_binary_data``: since saas-19.4 it
        reads as a ``BinaryValue`` holding the raw JSON bytes.
        """
        dashboard.ensure_one()
        if "spreadsheet_raw" in dashboard._fields:
            return dashboard.spreadsheet_raw
        return json.loads(dashboard.spreadsheet_data)

    # ------------------------------------------------------------------
    # Workbook walkers
    # ------------------------------------------------------------------

    @staticmethod
    def _figure_charts(figure):
        """Yield ``(chart_id, chart)`` for a chart or carousel figure."""
        payload = figure.get("data") or {}
        if figure.get("tag") == "chart":
            yield figure.get("id") or payload.get("chartId"), payload
        elif figure.get("tag") == "carousel":
            yield from (payload.get("chartDefinitions") or {}).items()

    @staticmethod
    def _odoo_chart_source(chart):
        """The data source of an Odoo chart, in either generation, else None.

        19.3 onwards puts ``metaData`` / ``searchParams`` under ``dataSource``;
        before that the chart carried them itself and declared an ``odoo_*``
        type. Returned as one dict with ``fieldMatching`` lifted in, because the
        new generation keeps it on the chart and the old one on the source.
        """
        source = chart.get("dataSource")
        if isinstance(source, dict) and source.get("type") == "odoo":
            return dict(
                source,
                fieldMatching=chart.get("fieldMatching")
                or source.get("fieldMatching")
                or {},
            )
        if str(chart.get("type", "")).startswith("odoo_"):
            return chart
        return None

    def _odoo_charts(self, data=None):
        data = self.data if data is None else data
        charts = {}
        for sheet in data.get("sheets", []):
            for figure in sheet.get("figures", []):
                for chart_id, chart in self._figure_charts(figure):
                    source = self._odoo_chart_source(chart)
                    if source is not None:
                        charts[chart_id] = source
        return charts

    @classmethod
    def _figures_with_a_model(cls, data):
        """Figure ids whose payload names a model anywhere inside it.

        Independent of which generation the chart is written in: it looks for a
        ``metaData.resModel``, nothing else. ``_odoo_charts`` has to find every
        one of these, and ``test_every_odoo_chart_is_recognised`` asserts it -
        otherwise a future workbook shape makes the walker quietly find nothing,
        which is how the vendors workbook's chart and its seven menu links went
        unchecked for a day.
        """

        def names_a_model(node):
            if isinstance(node, dict):
                meta = node.get("metaData")
                if isinstance(meta, dict) and meta.get("resModel"):
                    return True
                return any(names_a_model(v) for v in node.values())
            if isinstance(node, list):
                return any(names_a_model(v) for v in node)
            return False

        found = set()
        for sheet in data.get("sheets", []):
            for figure in sheet.get("figures", []):
                for chart_id, chart in cls._figure_charts(figure):
                    if names_a_model(chart):
                        found.add(chart_id)
        return found

    def _data_sources(self, data=None):
        """Yield ``(label, model, definition)`` for every Odoo data source."""
        data = self.data if data is None else data
        for pivot_id, pivot in data.get("pivots", {}).items():
            if pivot.get("type", "ODOO") == "ODOO":
                yield f"pivot {pivot_id}", pivot["model"], pivot
        for list_id, list_def in data.get("lists", {}).items():
            yield f"list {list_id}", list_def["model"], list_def
        for chart_id, chart in self._odoo_charts(data).items():
            yield f"chart {chart_id}", chart["metaData"]["resModel"], chart

    def _menu_xmlids(self, data=None):
        """Yield ``(where, xmlid)`` for every menu a figure links to."""
        data = self.data if data is None else data
        for chart_id, link in (data.get("odooLinkReferences") or {}).items():
            if isinstance(link, dict) and link.get("odooMenuId"):
                yield f"chart {chart_id}", link["odooMenuId"]
        for figure_id, xmlid in (data.get("chartOdooMenusReferences") or {}).items():
            yield f"figure {figure_id}", xmlid

    def _models_used(self, data=None):
        return {model for _label, model, _definition in self._data_sources(data)}

    @staticmethod
    def _field_name(spec):
        """``"date_order:month"`` / ``{"fieldName": ...}`` -> ``"date_order"``."""
        if isinstance(spec, dict):
            spec = spec.get("fieldName") or spec.get("name") or spec.get("field")
        return spec.split(":", 1)[0]

    @staticmethod
    def _groupby_spec(spec):
        """Pivot row/column -> ``read_group`` groupby (``date_order:month``)."""
        if isinstance(spec, str):
            return spec
        if spec.get("granularity"):
            return "{}:{}".format(spec["fieldName"], spec["granularity"])
        return spec["fieldName"]

    @staticmethod
    def _column_name(column):
        """A list column is a string in old workbooks, ``{"name": ...}`` in new."""
        return column["name"] if isinstance(column, dict) else column

    def _evaluated_domain(self, domain):
        if isinstance(domain, str):
            return safe_eval(domain, {"context_today": safe_datetime.date.today})
        return domain

    # ------------------------------------------------------------------
    # Assertions
    # ------------------------------------------------------------------

    def _assert_chain(self, model_name, chain, where):
        """Assert ``chain`` (``partner_id.country_id``) resolves on the model.

        Return the last field of the chain.
        """
        self.assertIn(model_name, self.env, f"{where}: unknown model {model_name!r}")
        model = self.env[model_name]
        field = None
        for fname in self._field_name(chain).split("."):
            self.assertIn(
                fname,
                model._fields,
                f"{where}: field {fname!r} does not exist on {model._name} "
                f"(chain {chain!r})",
            )
            field = model._fields[fname]
            if field.relational:
                model = self.env[field.comodel_name]
        return field

    def _assert_domain(self, model_name, domain, where):
        # str(): JSON leaves are lists, which the list branch cannot hash
        field_names, _values = get_domain_value_names(str(domain))
        for fname in field_names:
            self._assert_chain(model_name, fname, f"{where} domain")
        # the domain must be something the ORM accepts, not only valid names
        self.env[model_name].search_count(self._evaluated_domain(domain), limit=1)

    def _assert_selection_values(self, model_name, domain, where):
        """Each selection leaf must keep at least one existing value.

        A leaf like ``state in ['purchase', 'done']`` still works when 'done' is
        gone (it simply never matches), but a leaf whose values are ALL gone
        would silently empty the whole data source.
        """
        model = self.env[model_name]
        for leaf in self._evaluated_domain(domain):
            if not isinstance(leaf, (list, tuple)) or len(leaf) != 3:
                continue
            fname, operator, value = leaf
            field = model._fields.get(fname)
            if not field or field.type != "selection" or operator not in EQ_OPERATORS:
                continue
            keys = set(field.get_values(self.env))
            values = set(value) if isinstance(value, (list, tuple)) else {value}
            self.assertTrue(
                values & keys,
                f"{where}: none of {sorted(values)} is a value of "
                f"{model_name}.{fname} (valid: {sorted(keys)})",
            )

    def _measure_aggregate(self, model_name, fname):
        field = self.env[model_name]._fields[fname]
        if field.type in ("many2one", "many2many", "one2many"):
            return f"{fname}:count_distinct"
        return f"{fname}:{field.aggregator or 'sum'}"

    def _source_parts(self, label, definition):
        """``(measures, groupbys, domain)`` of one data source."""
        if label.startswith("pivot"):
            measures = [
                self._field_name(m)
                for m in definition.get("measures", [])
                if "computedBy" not in m
            ]
            sorted_column = definition.get("sortedColumn") or {}
            if sorted_column.get("measure"):
                measures.append(self._field_name(sorted_column["measure"]))
            groupbys = [
                self._field_name(g)
                for g in definition.get("rows", []) + definition.get("columns", [])
            ]
            return measures, groupbys, definition.get("domain", [])
        if label.startswith("list"):
            groupbys = [
                self._field_name(self._column_name(c))
                for c in definition.get("columns", [])
            ]
            groupbys += [o["name"] for o in definition.get("orderBy", [])]
            return [], groupbys, definition.get("domain", [])
        meta = definition["metaData"]
        search = definition.get("searchParams") or {}
        groupbys = meta.get("groupBy", []) + search.get("groupBy", [])
        return [meta["measure"]], groupbys, search.get("domain", [])

    def assert_workbook_matches_registry(self, data=None):
        """Check every data source, filter matching and menu of the workbook."""
        data = self.data if data is None else data
        filters = {gf["id"]: gf for gf in data.get("globalFilters", [])}
        sources = list(self._data_sources(data))
        self.assertTrue(sources, "the dashboard has no Odoo data source")
        for label, model_name, definition in sources:
            self.assertIn(model_name, self.env, f"{label}: unknown model")
            measures, groupbys, domain = self._source_parts(label, definition)
            for fname in [m for m in measures if m != "__count"] + groupbys:
                self._assert_chain(model_name, fname, label)
            self._assert_domain(model_name, domain, label)
            self._assert_selection_values(model_name, domain, label)
            for filter_id, matching in (definition.get("fieldMatching") or {}).items():
                where = f"{label} filter {filter_id}"
                self.assertIn(filter_id, filters, f"{where}: unknown global filter")
                chain = matching.get("chain")
                if not chain:
                    continue
                field = self._assert_chain(model_name, chain, where)
                global_filter = filters[filter_id]
                if global_filter["type"] == "relation":
                    self.assertEqual(
                        field.comodel_name,
                        global_filter["modelName"],
                        f"{where}: {chain!r} does not point to "
                        f"{global_filter['modelName']}",
                    )
                elif global_filter["type"] == "date":
                    self.assertIn(field.type, TEMPORAL_TYPES, where)
        for global_filter in filters.values():
            if global_filter["type"] == "relation":
                self.assertIn(global_filter["modelName"], self.env)
        for where, xmlid in self._menu_xmlids(data):
            menu = self.env.ref(xmlid, raise_if_not_found=False)
            self.assertTrue(menu, f"{where}: menu {xmlid} does not exist")
            self.assertEqual(menu._name, "ir.ui.menu")
            self.assertTrue(
                menu.action or not menu.parent_id,
                f"{where}: menu {xmlid} has no action to open",
            )

    def assert_data_sources_load(self, user=None, data=None):
        """Run the read_group / search_read each data source triggers."""
        data = self.data if data is None else data
        env = self.env(user=user) if user else self.env
        for label, model_name, definition in self._data_sources(data):
            model = env[model_name]
            measures, _groupbys, domain = self._source_parts(label, definition)
            if label.startswith("list"):
                order = ", ".join(
                    "{} {}".format(o["name"], "asc" if o.get("asc") else "desc")
                    for o in definition.get("orderBy", [])
                )
                model.search_read(
                    self._evaluated_domain(domain),
                    [
                        self._field_name(self._column_name(c))
                        for c in definition.get("columns", [])
                    ],
                    order=order or None,
                    limit=5,
                )
                continue
            if label.startswith("pivot"):
                groupby = [
                    self._groupby_spec(g)
                    for g in definition.get("rows", []) + definition.get("columns", [])
                ]
            else:
                groupby = definition["metaData"].get("groupBy", [])
            aggregates = [
                self._measure_aggregate(model_name, m)
                for m in measures
                if m != "__count"
            ] or ["__count"]
            model._read_group(
                self._evaluated_domain(domain), groupby=groupby, aggregates=aggregates
            )

    def assert_core_validator_accepts_workbook(self, dashboard=None):
        # the core constraint checks fields and menus in test mode
        (dashboard or self.dashboard)._check_spreadsheet_data()

    # ------------------------------------------------------------------
    # The generic contract, run for every dashboard the module declares
    # ------------------------------------------------------------------

    def test_module_ships_a_dashboard(self):
        self.assertTrue(
            self.dashboards,
            f"{self._addon_name()} declares no spreadsheet.dashboard record, so "
            "this case has nothing to check - set DASHBOARD_XMLIDS or "
            "DASHBOARD_MODULE",
        )

    def test_every_odoo_chart_is_recognised(self):
        """No figure that names a model may be invisible to the walker.

        The walker is what every other check here reads the charts through, so a
        workbook shape it does not understand would make all of them pass while
        checking nothing.
        """
        for dashboard in self.dashboards:
            with self.subTest(dashboard=dashboard.name):
                data = self._load_dashboard_data(dashboard)
                expected = self._figures_with_a_model(data)
                found = set(self._odoo_charts(data))
                self.assertFalse(
                    expected - found,
                    f"{sorted(expected - found)} name a model but the chart walker "
                    f"does not see them: the workbook is in a shape "
                    f"_odoo_chart_source() does not know",
                )

    def test_workbooks_match_registry(self):
        for dashboard in self.dashboards:
            with self.subTest(dashboard=dashboard.name):
                self.assert_workbook_matches_registry(
                    self._load_dashboard_data(dashboard)
                )

    def test_workbooks_load_their_data(self):
        for dashboard in self.dashboards:
            with self.subTest(dashboard=dashboard.name):
                data = self._load_dashboard_data(dashboard)
                self.assert_data_sources_load(data=data)
                self.assert_core_validator_accepts_workbook(dashboard)
