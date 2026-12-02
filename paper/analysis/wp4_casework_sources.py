#!/usr/bin/env python3
"""WP4 — collect the register and web evidence for the Tier B case work.

Reads the scoped sample (``results/tierb-scoped/tierb-A*.json``) and records,
per organisation, what the open sources named in PROTOCOL.md §9.2 say today:

- CORDIS organisation rows across FP7, H2020 and Horizon Europe: address, NUTS
  code, SME flag, last update;
- Eurostat regional employment (``nama_10r_3empers``), agriculture (NACE A) and
  total, for the organisation's NUTS-2 region;
- GLEIF: current entity status for name candidates;
- EU ETS (EEA Union Registry extract): a name scan of operators and installations;
- web presence: HTTP status, final URL, title, description, and short lines on
  founding or status (excerpts only, never whole pages);
- Wayback Machine: first and last capture of domains that may be dead;
- UK Companies House (public overview page): status, incorporation, accounts.

Every source is fetched independently; a failure is recorded, never fatal.
Evidence only: the case work itself is written by hand in ``paper/cases/``.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import io
import json
import re
import sys
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))

UA = {"User-Agent": "Mozilla/5.0 (compatible; research-evidence-collector/1.0)"}
TIMEOUT = 60
EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"

#: Web pages per case. CORDIS-listed URLs first, then current domains found by search.
WEB: Dict[str, List[str]] = {
    "A1-1": ["http://www.ntua.gr", "https://www.ntua.gr/en/"],
    "A1-2": ["https://www.cotr.pt"],
    "A1-3": ["http://www.boerenverstand.org", "https://www.boerenverstand.nl",
             "https://www.liza.nl/en/67658407/b-v-boerenverstand"],
    "A1-4": ["http://www.doren-koester.de"],
    "A1-5": ["http://www.leia.es", "https://www.tecnalia.com/en"],
    "A2-1": ["http://www.unimore.it", "https://www.unimore.it/en"],
    "A2-2": ["https://www.ofae.gr"],
    "A2-3": ["http://www.biotronics3d.com",
             "https://find-and-update.company-information.service.gov.uk/company/05029338"],
    "A2-4": ["http://www.geomail.biz", "https://www.forstware.de"],
    "A2-5": ["http://www.ctfc.cat", "https://www.ctfc.cat/en/"],
}
WAYBACK = {"A1-2": "cotr.pt", "A1-3": "boerenverstand.org", "A1-4": "doren-koester.de",
           "A1-5": "leia.es", "A2-3": "biotronics3d.com", "A2-4": "geomail.biz"}
#: Name patterns for the ETS scan (word-bounded, case-insensitive).
ETS_NAMES = {
    "A1-1": [r"metsovion", r"polytechn\w* (univ|school)", r"\bntua\b"],
    "A1-2": [r"regadio", r"\bcotr\b"],
    "A1-3": [r"boerenverstand"],
    "A1-4": [r"doren\W+k(o|oe|ö)ster"],
    "A1-5": [r"\bleia\b", r"tecnalia"],
    "A2-1": [r"modena e reggio"],
    "A2-2": [r"fortigon"],
    "A2-3": [r"biotronics"],
    "A2-4": [r"forstware"],
    "A2-5": [r"ciencia i tecnologia forestal", r"\bctfc\b"],
}
GLEIF_EXTRA = {"A1-5": ["TECNALIA"]}
#: NUTS-2 regions for cases whose CORDIS rows carry no NUTS code, from the CORDIS city
#: (Beja, Alentejo; Utrecht), in both the 2016/2021 and the 2024 NUTS versions.
EXTRA_NUTS = {"A1-2": ["PT18", "PT1C", "PT1D"], "A1-3": ["NL31", "NL35"]}
LINE_PAT = re.compile(
    r"(found|fundad|fundaci|gegr[üu]nd|establish|desde|since|seit|opgericht|ιδρ[υύ]θ|"
    r"status|actie[fv]|active|dissolv|liquidat|ontbonden|insolv|merger|fusi[oó]n|"
    r"employees|mitarbeiter|empleados|medewerkers|staff)", re.I)


def get(url: str, **kw) -> Optional[requests.Response]:
    try:
        return requests.get(url, headers=UA, timeout=TIMEOUT, allow_redirects=True, **kw)
    except Exception:                                             # noqa: BLE001
        return None


def case_ids(sample_files: List[Path]) -> List[Dict[str, Any]]:
    out = []
    for f in sample_files:
        d = json.loads(f.read_text())
        for i, s in enumerate(d["sample"], 1):
            out.append({"case": f"{d['arm']}-{i}", "key": s["key"], "name": s["name"],
                        "country": s["country"], "activityType": s["activityType"],
                        "frame_projects": s["frame_projects"]})
    return out


# ---------------------------------------------------------------- CORDIS

def cordis_rows(archives: Path, keys: set) -> Dict[str, List[Dict[str, str]]]:
    from gif import cordis
    keep = ("projectID", "name", "street", "postCode", "city", "country", "nutsCode",
            "organizationURL", "role", "SME", "activityType", "endOfParticipation",
            "active", "contentUpdateDate")
    out: Dict[str, List[Dict[str, str]]] = {k: [] for k in keys}
    for prog, fname in (("fp7", "cordis-fp7projects-csv.zip"), ("h2020", "cordis-h2020projects-csv.zip"),
                        ("he", "cordis-HORIZONprojects-csv.zip")):
        path = archives / fname
        if not path.exists():
            continue
        members = cordis.read_csv_members(zipfile.ZipFile(path))
        entry = members.get("organization.csv")
        if not entry:
            continue
        rows, _ = cordis._rows_as_dicts(*entry)
        for r in rows:
            oid = str(r.get("organisationID") or "").strip()
            if oid in keys:
                out[oid].append({"programme": prog, **{k: str(r.get(k) or "").strip() for k in keep}})
    return out


def cordis_projects(archives: Path, ids: set) -> Dict[str, Dict[str, Any]]:
    """Title, dates and any final-report summary for the given ``programme:id`` projects."""
    from gif import cordis
    out: Dict[str, Dict[str, Any]] = {}
    for prog, fname in (("fp7", "cordis-fp7projects-csv.zip"), ("h2020", "cordis-h2020projects-csv.zip"),
                        ("he", "cordis-HORIZONprojects-csv.zip")):
        path = archives / fname
        if not path.exists():
            continue
        members = cordis.read_csv_members(zipfile.ZipFile(path))
        want = {i.split(":", 1)[1] for i in ids if i.startswith(prog + ":")}
        if not want:
            continue
        if "project.csv" in members:
            rows, _ = cordis._rows_as_dicts(*members["project.csv"])
            for r in rows:
                pid = str(r.get("id") or "").strip()
                if pid in want:
                    out[f"{prog}:{pid}"] = {k: str(r.get(k) or "").strip()[:400] for k in
                                            ("acronym", "title", "startDate", "endDate", "status", "topics")}
        for name, entry in members.items():
            if "report" not in name.lower():
                continue
            rows, _ = cordis._rows_as_dicts(*entry)
            for r in rows:
                pid = str(r.get("projectID") or r.get("projectId") or "").strip()
                if pid in want:
                    rec = out.setdefault(f"{prog}:{pid}", {})
                    rec.setdefault("reports", []).append(
                        {k: str(v or "").strip()[:4000] for k, v in r.items()
                         if k and any(t in k.lower() for t in ("title", "summary", "result", "conclusion",
                                                               "work", "impact", "date", "type"))})
    return out


def scope_matches(archives: Path, study: Path, frame_ids: set) -> Dict[str, Any]:
    """Which B.6 scope keywords matched each frame project, with the registered rule and text."""
    from gif import cordis
    import wp3_outcomes as O
    out: Dict[str, Any] = {}
    for arm in ("A1", "A2"):
        kw = json.loads((study / "data" / f"frozen-{arm}" / "manifest.json").read_text())["keywords"]
        out[arm] = {"keywords": kw, "projects": {}}
    texts: Dict[str, str] = {}
    for prog, fname in (("fp7", "cordis-fp7projects-csv.zip"), ("h2020", "cordis-h2020projects-csv.zip"),
                        ("he", "cordis-HORIZONprojects-csv.zip")):
        path = archives / fname
        if not path.exists():
            continue
        members = cordis.read_csv_members(zipfile.ZipFile(path))
        items, _ = O.outcome_projects(members, prog, cordis)
        texts.update({p["id"]: p["text"] for p in items if p["id"] in frame_ids})
    for arm in out:
        for pid, text in texts.items():
            hits = {}
            for k in out[arm]["keywords"]:
                m = cordis.term_pattern([k]).search(text)
                if m:
                    hits[k] = text[max(0, m.start() - 100): m.end() + 100]
            out[arm]["projects"][pid] = hits
    return out


# ---------------------------------------------------------------- Eurostat

def jsonstat_rows(js: Dict[str, Any]) -> List[Dict[str, Any]]:
    ids, sizes = js["id"], js["size"]
    labels = {d: {v: k for k, v in js["dimension"][d]["category"]["index"].items()} for d in ids}
    rows = []
    for flat, val in js.get("value", {}).items():
        n, coords = int(flat), {}
        for d, s in zip(reversed(ids), reversed(sizes)):
            coords[d] = labels[d][n % s]
            n //= s
        rows.append({**coords, "value": val})
    return rows


def eurostat_employment(nuts2: str) -> Dict[str, Any]:
    params = [("format", "JSON"), ("lang", "EN"), ("geo", nuts2),
              ("nace_r2", "A"), ("nace_r2", "TOTAL")]
    r = get(f"{EUROSTAT}/nama_10r_3empers", params=params)
    if r is None or r.status_code != 200:
        return {"geo": nuts2, "error": f"HTTP {getattr(r, 'status_code', 'no response')}"}
    try:
        rows = jsonstat_rows(r.json())
    except Exception as exc:                                     # noqa: BLE001
        return {"geo": nuts2, "error": f"{type(exc).__name__}: {exc}"}
    keep = [x for x in rows if x.get("wstatus", "EMP") == "EMP" and "THS" in x.get("unit", "THS")]
    series: Dict[str, Dict[str, float]] = {}
    for x in keep:
        series.setdefault(x["nace_r2"], {})[x["time"]] = x["value"]
    return {"geo": nuts2, "unit": "thousand persons employed",
            "series": {k: dict(sorted(v.items())) for k, v in series.items()}}


# ---------------------------------------------------------------- GLEIF

def gleif(name: str, country: str) -> Dict[str, Any]:
    from wp4_tierb import gleif_candidates
    return gleif_candidates(name, country)


# ---------------------------------------------------------------- ETS

def ets_scan(patterns: Dict[str, List[str]]) -> Dict[str, Any]:
    """Name scan of the EEA Union Registry extract (route documented in PROTOCOL.md §6.1)."""
    log: List[str] = []
    r = get("https://data.europa.eu/api/hub/search/search",
            params={"q": "European Union Emissions Trading System EU ETS data from the Union Registry",
                    "limit": 10, "filter": "dataset"})
    share = None
    if r is not None and r.status_code == 200:
        for ds in (r.json().get("result") or {}).get("results") or []:
            for d in ds.get("distributions") or []:
                for k in ("access_url", "accessUrl", "download_url", "downloadUrl"):
                    v = d.get(k)
                    v = v[0] if isinstance(v, list) and v else v
                    if v and "sdi.eea.europa.eu" in str(v):
                        share = share or str(v)
    log.append(f"share page: {share}")
    if not share:
        return {"error": "no EEA share advertised", "log": log}
    if "/webdav/" in share:
        return ets_from_dav(share.rstrip("/") + "/", None, patterns, log)
    page = get(share)
    token = None
    if page is not None:
        for pat in (r'"sharingToken"\s*:\s*"([^"]+)"', r'data-sharingtoken="([^"]+)"',
                    r'/datashare/s/([A-Za-z0-9]+)'):
            m = re.search(pat, page.text)
            if m:
                token = m.group(1)
                break
    log.append(f"token found: {bool(token)}")
    if not token:
        return {"error": "no sharing token", "log": log}
    folder = share.rstrip("/").rsplit("/", 1)[-1]
    return ets_from_dav(f"https://sdi.eea.europa.eu/datashare/public.php/webdav/{folder}/", token, patterns, log)


def ets_from_dav(dav: str, token: Optional[str], patterns: Dict[str, List[str]], log: List[str]) -> Dict[str, Any]:
    auth = (token, "") if token else None
    try:
        pr = requests.request("PROPFIND", dav, headers={**UA, "Depth": "1"}, auth=auth, timeout=TIMEOUT)
    except Exception as exc:                                     # noqa: BLE001
        return {"error": f"PROPFIND {type(exc).__name__}", "log": log}
    log.append(f"PROPFIND {dav} -> HTTP {pr.status_code}")
    hrefs = re.findall(r"<d:href>([^<]+)</d:href>", pr.text, re.I)
    from urllib.parse import quote, unquote
    names = [unquote(h.rsplit("/", 1)[-1]) for h in hrefs]
    pick = next((n for n in names if n.lower().startswith("citl") and n.lower().endswith(".xlsx")), None) \
        or next((n for n in names if n.lower().endswith(".xlsx")), None)
    log.append(f"files: {names[:20]}; using {pick}")
    if not pick:
        return {"error": "no xlsx in share", "log": log}
    fr = requests.get(dav + quote(pick), headers=UA, auth=auth, timeout=300)
    if fr.status_code != 200:
        return {"error": f"download HTTP {fr.status_code}", "log": log}
    from openpyxl import load_workbook
    wb = load_workbook(io.BytesIO(fr.content), read_only=True, data_only=True)
    compiled = {c: [re.compile(p, re.I) for p in ps] for c, ps in patterns.items()}
    hits: Dict[str, List[List[str]]] = {c: [] for c in patterns}
    scanned = 0
    for ws in wb.worksheets:
        for row in ws.iter_rows(values_only=True):
            scanned += 1
            text = " | ".join(str(v) for v in row if isinstance(v, str))
            if not text:
                continue
            for c, pats in compiled.items():
                if len(hits[c]) < 10 and any(p.search(text) for p in pats):
                    hits[c].append([str(v) for v in row[:12]])
    return {"file": pick, "rows_scanned": scanned, "patterns": patterns, "hits": hits, "log": log}


# ---------------------------------------------------------------- web

def text_of(page: str) -> str:
    page = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", page)
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"(?s)<[^>]+>", " ", page))).strip()


def web_facts(url: str) -> Dict[str, Any]:
    r = get(url)
    if r is None:
        return {"url": url, "error": "no response (DNS, TLS or timeout)"}
    page = r.text if "html" in (r.headers.get("content-type") or "") else ""
    title = re.search(r"(?is)<title[^>]*>(.*?)</title>", page)
    desc = re.search(r'(?is)<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']*)', page)
    text = text_of(page)
    years = sorted({int(y) for y in re.findall(r"(?:©|&copy;|copyright)\s*(?:\d{4}\s*[-–]\s*)?((?:19|20)\d{2})",
                                                 page, re.I)})
    lines = []
    for m in LINE_PAT.finditer(text):
        s = text[max(0, m.start() - 120): m.end() + 120].strip()
        if not any(s[:60] in x for x in lines):
            lines.append(s)
        if len(lines) >= 6:
            break
    return {"url": url, "status": r.status_code, "final_url": r.url,
            "title": html.unescape(title.group(1).strip())[:200] if title else None,
            "description": html.unescape(desc.group(1).strip())[:300] if desc else None,
            "copyright_years": years, "last_modified": r.headers.get("last-modified"),
            "years_in_text": sorted({int(y) for y in re.findall(r"\b((?:199|20[0-2])\d)\b", text)}),
            "excerpts": lines}


def companies_house(url: str) -> Dict[str, Any]:
    r = get(url)
    if r is None or r.status_code != 200:
        return {"url": url, "error": f"HTTP {getattr(r, 'status_code', 'no response')}"}
    t = text_of(r.text)
    out: Dict[str, Any] = {"url": url}
    for label, pat in [("company_status", r"Company status\s+([A-Za-z ()\-]+?)\s+(?:Company type|Incorporated)"),
                       ("company_type", r"Company type\s+(.+?)\s+Incorporated on"),
                       ("incorporated_on", r"Incorporated on\s+(\d{1,2} \w+ \d{4})"),
                       ("accounts", r"Accounts\s+(.{0,220}?)\s+Confirmation statement"),
                       ("confirmation_statement", r"Confirmation statement\s+(.{0,220}?)\s+Nature of business"),
                       ("sic", r"Nature of business \(SIC\)\s+(.{0,200}?)\s+(?:Previous company names|Tell us|$)")]:
        m = re.search(pat, t)
        out[label] = m.group(1).strip() if m else None
    return out


def wayback(domain: str) -> Dict[str, Any]:
    out: Dict[str, Any] = {"domain": domain}
    for label, extra in (("first", {"limit": "1"}), ("last", {"limit": "-1"})):
        r = get("http://web.archive.org/cdx/search/cdx",
                params={"url": domain, "output": "json", "filter": "statuscode:200",
                        "fl": "timestamp,original", **extra})
        try:
            rows = r.json() if r is not None and r.status_code == 200 else []
            out[label] = rows[1] if len(rows) > 1 else None
        except ValueError:
            out[label] = None
    return out


# ---------------------------------------------------------------- run

def run(study: Path, archives: Path, out: Path) -> Dict[str, Any]:
    cases = case_ids(sorted((study / "results" / "tierb-scoped").glob("tierb-A*.json")))
    rows = cordis_rows(archives, {c["key"] for c in cases})
    result: Dict[str, Any] = {"retrieved": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                              "cases": {}}
    for c in cases:
        cid = c["case"]
        rec: Dict[str, Any] = {**c, "cordis_rows": rows.get(c["key"], [])}
        nuts = sorted({r["nutsCode"][:4] for r in rec["cordis_rows"] if len(r["nutsCode"]) >= 4}
                      | set(EXTRA_NUTS.get(cid, [])))
        rec["nuts2"] = nuts
        rec["eurostat"] = [eurostat_employment(n) for n in nuts]
        rec["gleif"] = [gleif(c["name"], c["country"])] + [gleif(n, c["country"]) for n in GLEIF_EXTRA.get(cid, [])]
        rec["web"] = [companies_house(u) if "company-information" in u else web_facts(u) for u in WEB.get(cid, [])]
        if cid in WAYBACK:
            rec["wayback"] = wayback(WAYBACK[cid])
        result["cases"][cid] = rec
        print(cid, c["name"], "nuts2", nuts, "web", [w.get("status") for w in rec["web"]], flush=True)
    frame_ids = {p for c in cases for p in c["frame_projects"]}
    he_ids = {f"he:{r['projectID']}" for c in cases for r in rows.get(c["key"], []) if r["programme"] == "he"}
    result["projects"] = cordis_projects(archives, frame_ids | he_ids)
    try:
        result["scope_matches"] = scope_matches(archives, study, frame_ids)
    except Exception as exc:                                     # noqa: BLE001
        result["scope_matches"] = {"error": f"{type(exc).__name__}: {exc}"}
    print("projects:", len(result["projects"]), "with reports:",
          sum(1 for v in result["projects"].values() if v.get("reports")), flush=True)
    result["ets"] = ets_scan(ETS_NAMES)
    print("ETS:", {k: len(v) for k, v in result["ets"].get("hits", {}).items()} or result["ets"].get("error"))
    out.mkdir(parents=True, exist_ok=True)
    (out / "sources.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
    return result


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--study", type=Path, default=Path("paper"))
    ap.add_argument("--archives", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path("paper/results/casework"))
    a = ap.parse_args(argv)
    run(a.study, a.archives, a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
