"""What the Improve step read on the site, shown so that each result stands where the reader looks.

The owner, 2026-11-28: "4 类内容检查，每个圆点是一条检查结果，鼠标放上去没有检测结果；品牌事实什么意思，内容检查的明细又是什么意思".
So the checks are a table of pages by checks with the result written in every cell, the notices are listed under
it in plain words, and the brand facts are a table that says what each line is and where it was read.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from fatcat.report.page.ui import esc
from fatcat.report.page.words import COMMON, SITE

GLYPH = {"pass": "passed", "notice": "review", "problem": "crit", "fail": "crit", "not_applicable": "na", "not_checkable": "unable"}


class SiteRead:
    def __init__(self, improve: Path, lang: str) -> None:
        def read(name: str, empty: dict) -> dict:
            path = improve / name
            return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else empty

        self.audit = read("audit.json", {"findings": [], "pages_checked": []})
        self.facts = read("factbase.json", {"entity": {}, "products": [], "gaps": []})
        self.titles = read("change-package/suggestions/titles.json", {"pages": []})
        self.manifest = read("change-package/manifest.json", {"items": [], "site_url": ""})
        self.package = improve / "change-package"
        self.lang, self.w, self.c = lang, SITE[lang], COMMON[lang]

    # ------------------------------------------------------------ the facts, for the cards too

    def values(self, key: str) -> list[str]:
        return [v["value"] for v in (self.facts["entity"].get(key) or {}).get("values", [])]

    def typed_name(self) -> str:
        """The name the user typed for the project, when the site's own data calls the company something else."""
        entry = self.facts["entity"].get("name") or {}
        return next((a["value"] for a in entry.get("alternatives", []) if entry.get("conflict")), "")

    @staticmethod
    def path(url: str) -> str:
        parts = urlsplit(url)
        return parts.path or "/"

    # ------------------------------------------------------------ content checks

    def matrix(self) -> str:
        w = self.w
        pages = self.audit.get("pages_checked") or []
        if not pages:
            return ""
        checks = w["checks"]
        by = {(f.get("page_url"), f["check"]): f["level"] for f in self.audit["findings"]}
        head = f'<th scope="col">{esc(w["page"])}</th>' + "".join(f'<th scope="col">{esc(name)}<span>{esc(what)}</span></th>' for _k, name, what in checks)

        def cell(level: str | None) -> str:
            if level is None:
                return "<td></td>"
            return f'<td><span class="chip"><i class="g g-{GLYPH[level]}"></i>{esc(w["levels"][level])}</span></td>'

        body = "".join(f'<tr><th scope="row">{esc(self.path(page))}</th>{"".join(cell(by.get((page, k))) for k, _n, _w in checks)}</tr>' for page in pages)
        if any((None, k) in by for k, _n, _w in checks):
            body += f'<tr><th scope="row">{esc(w["site_row"])}</th>{"".join(cell(by.get((None, k))) for k, _n, _w in checks)}</tr>'
        legend = "".join(f'<span><i class="g g-{kind}"></i>{esc(text)}</span>' for kind, text in w["level_key"])
        title = w["matrix_h"].format(n=len(pages))
        return (f'<figure class="d2"><figcaption><b id="h-matrix">{esc(title)}</b></figcaption><div class="legend">{legend}</div>'
                f'<div class="table-wrapper" tabindex="0" role="region" aria-labelledby="h-matrix"><table class="data matrix">'
                f"<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>{self.notices()}</figure>")

    def notices(self) -> str:
        w = self.w
        found = [f for f in self.audit["findings"] if f["level"] in ("notice", "problem", "fail") and f["check"] in {k for k, _n, _w in w["checks"]}]
        if not found:
            return ""
        items = ""
        for f in found:
            where = self.path(f["page_url"]) if f.get("page_url") else w["site_row"]
            if f["check"] == "numeric_traceability":
                count = re.search(r"其中 (\d+) 处", f["message"])
                examples = [re.sub(r"^\[.*?\]\s*", "", v) for _k, v in sorted(f.get("evidence", {}).items())][:2]
                quoted = ("、" if self.lang == "zh" else ", ").join(f"“{x}”" for x in examples)
                text = w["notice_numbers"].format(n=count[1] if count else len(examples), examples=quoted)
            else:
                text = f["message"]
            items += f'<li><b>{esc(where)}</b>{esc(self.c["colon"])}{esc(text)}</li>'
        return (f'<div class="tight"><h4>{esc(w["notices_h"].format(n=len(found)))}</h4><ul class="plain">{items}</ul>'
                f'<p class="sub measure">{esc(w["notice_fix"])}</p></div>')

    # ------------------------------------------------------------ what the site says about the brand

    def facts_table(self) -> str:
        w, entity = self.w, self.facts["entity"]
        rows = ""
        for key in ("name", "aliases", "official_domain", "description"):
            entry = entity.get(key) or {}
            values = entry.get("values", [])
            if not values:
                continue
            shown = ("、" if self.lang == "zh" else ", ").join(v["value"] for v in values)
            lang = ' lang="en"' if key == "description" and shown.isascii() else ""
            kinds = list(dict.fromkeys(w["from"].get(v["source_kind"], v["source_kind"]) for v in values))
            note = w["also"].format(value=self.typed_name()) if key == "name" and self.typed_name() else ""
            rows += (f'<tr><th scope="row">{esc(w["labels"][key])}</th><td{lang}>{esc(shown)}</td>'
                     f'<td>{esc(self.c["sep"].join(kinds) + note)}</td></tr>')
        empty = [key for key in ("category", "same_as", "logo") if not (entity.get(key) or {}).get("values")]
        if not self.facts.get("products"):
            empty.append("products")
        for key in empty:
            rows += (f'<tr><th scope="row">{esc(w["labels"][key])}</th><td><span class="chip"><i class="g g-unable"></i>{esc(w["missing"])}</span></td>'
                     f'<td>{esc(w["missing_why"][key])}</td></tr>')
        head = "".join(f'<th scope="col">{esc(w[k])}</th>' for k in ("col_fact", "col_value", "col_from"))
        return (f'<figure class="d2"><figcaption><b id="h-facts">{esc(w["facts_h"])}</b><span>{esc(w["facts_p"])}</span></figcaption>'
                f'<div class="table-wrapper" tabindex="0" role="region" aria-labelledby="h-facts"><table class="data">'
                f"<thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div></figure>")

    def block(self) -> str:
        w = self.w
        return (f'<div class="stack d2"><h3>{esc(w["h"])}</h3><p class="measure">{esc(w["p"].format(n=len(self.audit["pages_checked"])))}</p>'
                f'{self.matrix()}{self.facts_table()}</div>')

    # ------------------------------------------------------------ page titles, for the titles card

    def title_rows(self, words: dict) -> list[tuple[str, str, str]]:
        """(page, title now, what to fix) for every page read."""
        out = []
        for page in self.titles["pages"]:
            fixes = []
            for issue in page["issues"]:
                same = re.search(r"与另外 (\d+) 个页面标题相同", issue)
                if same:
                    fixes.append(words["issue_dup"].format(n=same[1]))
                elif "H1" in issue and "缺" in issue:
                    fixes.append(words["issue_h1"])
                elif "meta description" in issue:
                    fixes.append(words["issue_desc"])
                elif "标题里没有出现名称" in issue:
                    fixes.append(words["issue_name"])
                else:
                    fixes.append(issue)
            out.append((self.path(page["url"]), page["title"], ("、" if self.lang == "zh" else ", ").join(fixes) or words["issue_none"]))
        return out
