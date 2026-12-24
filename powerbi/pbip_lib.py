"""Small, dependency-free writer for Power BI Project (PBIP) files.

It writes the text formats Power BI Desktop itself saves:
  * semantic model as TMDL  (<name>.SemanticModel/definition/...)
  * report as PBIR JSON     (<name>.Report/definition/...)

The schema versions below were copied from a PBIP saved by Power BI Desktop
2.161 (December 2026). Open the generated <name>.pbip in Power BI Desktop and
refresh to load data.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path

SCHEMA = "https://developer.microsoft.com/json-schemas/fabric"
VISUAL_SCHEMA = f"{SCHEMA}/item/report/definition/visualContainer/2.4.0/schema.json"
PAGE_SCHEMA = f"{SCHEMA}/item/report/definition/page/2.2.0/schema.json"
PAGES_SCHEMA = f"{SCHEMA}/item/report/definition/pagesMetadata/1.1.0/schema.json"
REPORT_SCHEMA = f"{SCHEMA}/item/report/definition/report/3.5.0/schema.json"
VERSION_SCHEMA = f"{SCHEMA}/item/report/definition/versionMetadata/1.0.0/schema.json"
PLATFORM_SCHEMA = f"{SCHEMA}/gitIntegration/platformProperties/2.0.0/schema.json"
BASE_THEME = "Fluent2-CY26SU12"


def uid(*parts: str, n: int = 20) -> str:
    """Deterministic id, so regenerating gives identical files (clean git diffs)."""
    return hashlib.sha1("|".join(parts).encode()).hexdigest()[:n]


def guid(*parts: str) -> str:
    h = hashlib.sha1("|".join(parts).encode()).hexdigest()
    return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:32]}"


def q(name: str) -> str:
    """Quote a TMDL object name when needed."""
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
        return name
    return "'" + name.replace("'", "''") + "'"


def _indent(text: str, tabs: int) -> str:
    pad = "\t" * tabs
    return "\n".join(pad + line if line.strip() else "" for line in text.strip("\n").splitlines())


# ----------------------------------------------------------------------------- model
class Column:
    def __init__(self, name, data_type, *, hidden=False, summarize="none", fmt=None,
                 sort_by=None, key=False, category=None):
        self.name, self.data_type, self.hidden = name, data_type, hidden
        self.summarize, self.fmt, self.sort_by, self.key, self.category = summarize, fmt, sort_by, key, category

    def tmdl(self) -> str:
        out = [f"\tcolumn {q(self.name)}", f"\t\tdataType: {self.data_type}"]
        if self.fmt:
            out.append(f"\t\tformatString: {self.fmt}")
        if self.key:
            out.append("\t\tisKey")
        if self.hidden:
            out.append("\t\tisHidden")
        if self.category:
            out.append(f"\t\tdataCategory: {self.category}")
        out.append(f"\t\tsummarizeBy: {self.summarize}")
        out.append(f"\t\tsourceColumn: {self.name}")
        if self.sort_by:
            out.append(f"\t\tsortByColumn: {q(self.sort_by)}")
        return "\n".join(out)


class Measure:
    def __init__(self, name, expr, *, fmt=None, folder=None, description=None):
        self.name, self.expr, self.fmt, self.folder, self.description = name, expr.strip(), fmt, folder, description

    def tmdl(self) -> str:
        out = []
        if self.description:
            out += [f"\t/// {line}" for line in self.description.splitlines()]
        if "\n" in self.expr:
            out.append(f"\tmeasure {q(self.name)} =")
            out.append(_indent(self.expr, 3))
        else:
            out.append(f"\tmeasure {q(self.name)} = {self.expr}")
        if self.fmt:
            out.append(f"\t\tformatString: {self.fmt}")
        if self.folder:
            out.append(f"\t\tdisplayFolder: {self.folder}")
        return "\n".join(out)


class Table:
    def __init__(self, name, columns, m_source, *, hidden=False, date_table=False, measures=(),
                 description=None):
        self.name, self.columns, self.m_source = name, list(columns), m_source
        self.hidden, self.date_table, self.measures, self.description = hidden, date_table, list(measures), description

    def tmdl(self) -> str:
        out = []
        if self.description:
            out += [f"/// {line}" for line in self.description.splitlines()]
        out.append(f"table {q(self.name)}")
        if self.hidden:
            out.append("\tisHidden")
        if self.date_table:
            out.append("\tdataCategory: Time")
        out.append("")
        for m in self.measures:
            out += [m.tmdl(), ""]
        for c in self.columns:
            out += [c.tmdl(), ""]
        out.append(f"\tpartition {q(self.name)} = m")
        out.append("\t\tmode: import")
        out.append("\t\tsource =")
        out.append(_indent(self.m_source, 4))
        out.append("")
        return "\n".join(out) + "\n"


class Model:
    def __init__(self, name):
        self.name = name
        self.tables: list[Table] = []
        self.relationships: list[tuple[str, str, str, str]] = []
        self.expressions: list[tuple[str, str, str]] = []   # (name, M, description)

    def write(self, root: Path):
        sm = root / f"{self.name}.SemanticModel"
        d = sm / "definition"
        (d / "tables").mkdir(parents=True, exist_ok=True)
        (d / "cultures").mkdir(parents=True, exist_ok=True)
        _w(sm / "definition.pbism", json.dumps({"version": "4.2", "settings": {}}, indent=2))
        _w(sm / ".platform", json.dumps({
            "$schema": PLATFORM_SCHEMA,
            "metadata": {"type": "SemanticModel", "displayName": self.name},
            "config": {"version": "2.0", "logicalId": guid(self.name, "sm")}}, indent=2))
        _w(d / "database.tmdl", "database\n\tcompatibilityLevel: 1606\n")
        refs = "\n".join(f"ref table {q(t.name)}" for t in self.tables)
        order = json.dumps([e[0] for e in self.expressions] + [t.name for t in self.tables])
        _w(d / "model.tmdl", (
            "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
            "\tsourceQueryCulture: en-US\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"
            f"annotation PBI_QueryOrder = {order}\n\n"
            "annotation __PBI_TimeIntelligenceEnabled = 0\n\n"
            'annotation PBI_ProTooling = ["DevMode"]\n\n'
            f"{refs}\n\nref cultureInfo en-US\n"))
        _w(d / "cultures" / "en-US.tmdl", "cultureInfo en-US\n")
        if self.expressions:
            parts = []
            for name, m, desc in self.expressions:
                if desc:
                    parts.append(f"/// {desc}")
                parts.append(f"expression {q(name)} = {m}")
                parts.append("")
            _w(d / "expressions.tmdl", "\n".join(parts))
        for t in self.tables:
            _w(d / "tables" / f"{t.name}.tmdl", t.tmdl())
        rel = []
        for ft, fc, tt, tc in self.relationships:
            rel += [f"relationship {guid(ft, fc, tt, tc)}", f"\tfromColumn: {q(ft)}.{q(fc)}",
                    f"\ttoColumn: {q(tt)}.{q(tc)}", ""]
        _w(d / "relationships.tmdl", "\n".join(rel))


# ----------------------------------------------------------------------------- report
def lit(v):
    """Literal expression as PBIR stores it."""
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, int):
        s = f"{v}L"
    elif isinstance(v, float):
        s = f"{v}D"
    else:
        s = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def color(hex_):
    return {"solid": {"color": lit(hex_)}}


def M(entity, prop):
    return ("Measure", entity, prop)


def C(entity, prop):
    return ("Column", entity, prop)


def _field(f):
    kind, entity, prop = f
    return {kind: {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def _ref(f):
    return f"{f[1]}.{f[2]}"


def visual(vtype, x, y, w, h, *, roles=None, title=None, objects=None, container=None,
           sort=None, z=0, alt=None, filters=None, sync_group=None, extra=None, name=None):
    """One visual container. roles: {"Category": [C(..)], "Y": [M(..)]}."""
    v = {"visualType": vtype}
    if roles:
        qs = {}
        for role, fields in roles.items():
            projs = []
            for f in fields:
                p = {"field": _field(f), "queryRef": _ref(f), "nativeQueryRef": f[2]}
                projs.append(p)
            qs[role] = {"projections": projs}
        v["query"] = {"queryState": qs}
        if sort:
            f, direction = sort
            v["query"]["sortDefinition"] = {"sort": [{"field": _field(f), "direction": direction}],
                                            "isDefaultSort": True}
    if objects:
        v["objects"] = objects
    vco = dict(container or {})
    vco.setdefault("subTitle", [{"properties": {"show": lit(False)}}])
    if title is not None:
        vco.setdefault("title", [{"properties": {"show": lit(True), "text": lit(title)}}])
    else:
        vco.setdefault("title", [{"properties": {"show": lit(False)}}])
    if alt:
        vco["general"] = [{"properties": {"altText": lit(alt)}}]
    v["visualContainerObjects"] = vco
    v["drillFilterOtherVisuals"] = True
    if sync_group:
        v["syncGroup"] = {"groupName": sync_group, "fieldChanges": True, "filterChanges": True}
    if extra:
        v.update(extra)
    nm = name or uid(vtype, str(x), str(y), str(w), str(h), json.dumps(roles, default=str), str(title))
    out = {"$schema": VISUAL_SCHEMA, "name": nm,
           "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
           "visual": v}
    if filters:
        out["filterConfig"] = {"filters": filters}
    return out


def textbox(x, y, w, h, runs, *, z=0, name=None, bg=None):
    """runs: list of paragraphs; each paragraph is a list of (text, style dict)."""
    paragraphs = []
    for para in runs:
        paragraphs.append({"textRuns": [{"value": t, "textStyle": s} for t, s in para]})
    container = {"background": [{"properties": {"show": lit(bg is not None)} | (
        {"color": color(bg)} if bg else {})}],
                 "border": [{"properties": {"show": lit(False)}}]}
    v = {"visualType": "textbox",
         "objects": {"general": [{"properties": {"paragraphs": paragraphs}}]},
         "visualContainerObjects": container, "drillFilterOtherVisuals": True}
    nm = name or uid("textbox", str(x), str(y), json.dumps(runs))
    return {"$schema": VISUAL_SCHEMA, "name": nm,
            "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
            "visual": v}


def in_filter(alias_entity, prop, values, kind="Column"):
    """A Version-2 'In' filter (used by slicer selections and page filters)."""
    def val(v):
        if isinstance(v, bool):
            return {"Literal": {"Value": "true" if v else "false"}}
        if isinstance(v, int):
            return {"Literal": {"Value": f"{v}L"}}
        return {"Literal": {"Value": "'" + str(v).replace("'", "''") + "'"}}
    return {"Version": 2,
            "From": [{"Name": "t", "Entity": alias_entity, "Type": 0}],
            "Where": [{"Condition": {"In": {
                "Expressions": [{kind: {"Expression": {"SourceRef": {"Source": "t"}}, "Property": prop}}],
                "Values": [[val(v)] for v in values]}}}]}


def page_filter(entity, prop, values, name=None):
    return {"name": name or uid("pf", entity, prop, json.dumps(values)),
            "field": _field(("Column", entity, prop)),
            "type": "Categorical",
            "filter": in_filter(entity, prop, values)}


class Page:
    def __init__(self, display_name, *, width=1280, height=720, hidden=False, filters=None,
                 drillthrough=None, name=None):
        self.display_name, self.width, self.height = display_name, width, height
        self.hidden, self.filters, self.drillthrough = hidden, filters or [], drillthrough
        self.name = name or uid("page", display_name)
        self.visuals: list[dict] = []
        self.interactions: list[tuple[str, str]] = []   # (source visual, target visual) = NoFilter

    def add(self, v):
        self.visuals.append(v)
        return v

    def json(self):
        p = {"$schema": PAGE_SCHEMA, "name": self.name, "displayName": self.display_name,
             "displayOption": "FitToPage", "height": self.height, "width": self.width}
        filters = list(self.filters)
        if self.drillthrough:
            entity, prop = self.drillthrough
            fname = uid("dt", self.name, entity, prop)
            filters.append({"name": fname, "field": _field(("Column", entity, prop)), "type": "Categorical"})
            p["pageBinding"] = {"name": uid("pb", self.name), "type": "Drillthrough",
                                "parameters": [{"name": uid("pbp", self.name), "boundFilter": fname,
                                                "fieldExpr": _field(("Column", entity, prop))}]}
        if filters:
            p["filterConfig"] = {"filters": filters}
        if self.interactions:
            p["visualInteractions"] = [{"source": s, "target": t, "type": "NoFilter"} for s, t in self.interactions]
        if self.hidden:
            p["visibility"] = "HiddenInViewMode"
        return p


class Report:
    def __init__(self, name, theme_path: Path, base_theme_path: Path):
        self.name, self.theme_path, self.base_theme_path = name, theme_path, base_theme_path
        self.pages: list[Page] = []

    def write(self, root: Path):
        rp = root / f"{self.name}.Report"
        d = rp / "definition"
        if d.exists():
            shutil.rmtree(d)
        (d / "pages").mkdir(parents=True)
        _w(rp / "definition.pbir", json.dumps(
            {"version": "4.0", "datasetReference": {"byPath": {"path": f"../{self.name}.SemanticModel"}}}, indent=2))
        _w(rp / ".platform", json.dumps({
            "$schema": PLATFORM_SCHEMA, "metadata": {"type": "Report", "displayName": self.name},
            "config": {"version": "2.0", "logicalId": guid(self.name, "report")}}, indent=2))
        theme = json.loads(self.theme_path.read_text(encoding="utf-8"))
        theme_file = re.sub(r"[^A-Za-z0-9]+", "", theme["name"]) + ".json"
        res = rp / "StaticResources"
        (res / "SharedResources" / "BaseThemes").mkdir(parents=True, exist_ok=True)
        (res / "RegisteredResources").mkdir(parents=True, exist_ok=True)
        shutil.copy(self.base_theme_path, res / "SharedResources" / "BaseThemes" / f"{BASE_THEME}.json")
        _w(res / "RegisteredResources" / theme_file, json.dumps(theme, indent=2, ensure_ascii=False))
        ver = {"visual": "2.4.0", "report": "3.5.0", "page": "2.2.0"}
        _w(d / "report.json", json.dumps({
            "$schema": REPORT_SCHEMA,
            "themeCollection": {
                "baseTheme": {"name": BASE_THEME, "reportVersionAtImport": ver, "type": "SharedResources"},
                "customTheme": {"name": theme_file, "reportVersionAtImport": ver, "type": "RegisteredResources"}},
            "resourcePackages": [
                {"name": "SharedResources", "type": "SharedResources",
                 "items": [{"name": BASE_THEME, "path": f"BaseThemes/{BASE_THEME}.json", "type": "BaseTheme"}]},
                {"name": "RegisteredResources", "type": "RegisteredResources",
                 "items": [{"name": theme_file, "path": theme_file, "type": "CustomTheme"}]}],
            "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized",
                         "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True,
                         "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True}},
            indent=2, ensure_ascii=False))
        _w(d / "version.json", json.dumps({"$schema": VERSION_SCHEMA, "version": "2.0.0"}, indent=2))
        _w(d / "pages" / "pages.json", json.dumps({
            "$schema": PAGES_SCHEMA, "pageOrder": [p.name for p in self.pages],
            "activePageName": self.pages[0].name}, indent=2))
        for p in self.pages:
            pd = d / "pages" / p.name
            (pd / "visuals").mkdir(parents=True)
            _w(pd / "page.json", json.dumps(p.json(), indent=2, ensure_ascii=False))
            seen = set()
            for v in p.visuals:
                assert v["name"] not in seen, f"duplicate visual name on {p.display_name}"
                seen.add(v["name"])
                (pd / "visuals" / v["name"]).mkdir()
                _w(pd / "visuals" / v["name"] / "visual.json", json.dumps(v, indent=2, ensure_ascii=False))


def write_project(root: Path, name: str):
    root.mkdir(parents=True, exist_ok=True)
    _w(root / f"{name}.pbip", json.dumps({
        "version": "1.0", "artifacts": [{"report": {"path": f"{name}.Report"}}],
        "settings": {"enableAutoRecovery": True}}, indent=2))
    _w(root / ".gitignore", "**/.pbi/localSettings.json\n**/.pbi/cache.abf\n")


def _w(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8", newline="\n")


# ----------------------------------------------------------------------------- helpers
def parse_dax_library(path: Path):
    """Parse 'Name = expr' measures (with indented continuation lines) and
    '// ---- [N Folder]' section headers from a .dax library file."""
    measures, folder, cur = [], None, None
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.rstrip()
        m = re.match(r"//\s*-+\s*\[(.+?)\]", line)
        if m:
            folder = re.sub(r"^\d+\s*", "", m.group(1)).strip()
            cur = None
            continue
        if not line.strip() or line.lstrip().startswith("//"):
            if cur and not line.strip():
                cur = None
            continue
        if not raw.startswith((" ", "\t")):
            mm = re.match(r"(.+?)\s=\s?(.*)$", line)
            if mm:
                expr = re.sub(r"\s+//.*$", "", mm.group(2))
                cur = {"name": mm.group(1).strip(), "expr": expr, "folder": folder}
                measures.append(cur)
                continue
        if cur is not None:
            cur["expr"] += "\n" + re.sub(r"\s+//.*$", "", line)
    for m in measures:
        m["expr"] = _dedent(m["expr"])
    return measures


def _dedent(expr: str) -> str:
    lines = expr.split("\n")
    first, rest = lines[0].strip(), [l for l in lines[1:]]
    body = [l for l in rest if l.strip()]
    if not body:
        return first
    pad = min(len(l) - len(l.lstrip()) for l in body)
    rest = [l[pad:] for l in rest]
    return "\n".join(([first] if first else []) + rest).strip()
