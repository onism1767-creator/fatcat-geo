"""The body of one advice card: what to do, how to tell whether it worked, why, and which results it comes from.

Everything a reader needs is in the card itself: the text to send, the lines to add, the pages to change, the
sites AI cited. No file paths and no internal reference numbers (the user, 2026-11-28: "对于一个没有任何编程基础
的人来说，你为什么会觉得他们能理解呢").
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from fatcat.report.page import advice as A
from fatcat.report.page import score as sc
from fatcat.report.page import ui
from fatcat.report.page.sitecheck import SiteRead
from fatcat.report.page.ui import esc

QUESTION_KINDS = ("category_discovery", "problem_solution", "comparison_alternative", "recommendation")
# Change files small and readable enough to put in the page with a copy button.
_SHOWN_FILES = (".html", ".json", ".txt", ".md", ".xml")


@dataclass
class Card:
    """One change: the measurement tool's advice, the site reading's change items, or both."""

    ident: str
    title: str
    step: int | None = None  # 1 to 4; None = about the site's content
    level: str | None = None  # the evidence table's A to D
    experiment: bool = False
    pairs: set = field(default_factory=set)  # (AI, kind of question) the advice came from
    sources: list[str] = field(default_factory=list)  # the evidence table's own source lines
    items: list[dict[str, Any]] = field(default_factory=list)  # the improve tool's change items


def clean_url(url: str) -> str:
    parts = urlsplit(url)
    query = urlencode([(k, v) for k, v in parse_qsl(parts.query) if not k.startswith("utm_")])
    return urlunsplit((parts.scheme, parts.netloc, parts.path, query, ""))


class Cards:
    def __init__(self, report: Any, site: SiteRead | None, cited: list[dict]) -> None:
        """cited: third-party pages AI cited that did not name the brand: {ai, kind, url, title, answers}."""
        self.r, self.site, self.cited = report, site, cited
        self.lang = report.lang
        self.u = A.UI[self.lang]
        self.c = report.c
        self.ids = 0

    def new_id(self) -> str:
        self.ids += 1
        return f"x{self.ids}"

    # ------------------------------------------------------------ tags

    def strength(self, card: Card) -> str:
        meta = A.CARDS.get(card.ident, {})
        if card.level in A.LEVEL[self.lang]:
            return A.LEVEL[self.lang][card.level]
        return A.STRENGTH[self.lang].get(meta.get("strength", ""), "")

    def who(self, card: Card) -> str:
        meta = A.CARDS.get(card.ident)
        return A.WHO[self.lang][meta["who"]] if meta else A.WHO[self.lang]["web"]

    # ------------------------------------------------------------ small pieces

    def copy_button(self, target: str, label: str) -> str:
        return (f'<span class="btns"><button type="button" class="btn" data-copy="{target}" data-done="{esc(self.c["copied"])}" '
                f'data-fail="{esc(self.c["copy_failed"])}">{esc(label)}</button><span class="sub" role="status"></span></span>')

    def code(self, text: str, label: str) -> str:
        ident = self.new_id()
        return f'<div class="code"><pre id="{ident}" tabindex="0">{esc(text)}</pre>{self.copy_button(ident, label)}</div>'

    @staticmethod
    def steps(lines: tuple[str, ...] | list[str]) -> str:
        return '<ol class="do">' + "".join(f"<li><span>{esc(line)}</span></li>" for line in lines) + "</ol>"

    @staticmethod
    def block(title: str, inner: str) -> str:
        return f'<div class="blk"><h3>{esc(title)}</h3>{inner}</div>' if inner else ""

    def disclosed(self, summary: str, inner: str) -> str:
        return f'<details class="calc"><summary>{esc(summary)}</summary><div class="in">{inner}</div></details>'

    # ------------------------------------------------------------ what to do

    def questions(self, pairs: set) -> str:
        picked = []
        for kind in QUESTION_KINDS:
            if (not pairs or any(k == kind for _a, k in pairs)) and self.r.prompts.get(kind):
                picked.append(self.r.prompts[kind][0])
        if not picked:
            return ""
        items = "".join(f"<li>“{esc(q)}”</li>" for q in picked[:3])
        return f'<h4>{esc(self.u["questions"])}</h4><ul class="plain">{items}</ul>'

    def listed(self, pairs: set, what: str) -> str:
        """The sites or the articles AI cited that did not name the brand, most cited first."""
        rows: dict[str, int] = {}
        example: dict[str, str] = {}
        for item in self.cited:
            if (item["ai"], item["kind"]) not in pairs or "vertexaisearch" in item["url"]:
                continue
            url = clean_url(item["url"])
            host = urlsplit(url).netloc.removeprefix("www.")
            key = host if what == "sites" else url
            rows[key] = rows.get(key, 0) + item["answers"]
            example.setdefault(key, url)
        if not rows:
            return ""
        ordered = sorted(rows, key=lambda k: (-rows[k], k))

        def line(key: str) -> str:
            url = example[key]
            shown = key if what == "sites" else (urlsplit(url).netloc.removeprefix("www.") + urlsplit(url).path)
            return (f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer" lang="en">{esc(shown)}</a>'
                    f'<span class="n">{esc(self.u["cited_times" if what == "sites" else "cited_n"].format(n=rows[key]))}</span>')

        top, rest = ordered[:6], ordered[6:16]
        out = f'<h4>{esc(self.u[what])}</h4><div class="sites">{"".join(line(k) for k in top)}</div>'
        if rest:
            out += self.disclosed(self.u["pages_more"].format(n=len(rest)), f'<div class="sites">{"".join(line(k) for k in rest)}</div>')
        return out

    def facts_list(self) -> str:
        u, s = self.u, self.site
        sep = "、" if self.lang == "zh" else ", "
        domain = s.values("official_domain")
        rows = [(u["facts_name"], sep.join(s.values("name"))), (u["facts_aliases"], sep.join(s.values("aliases"))),
                (u["facts_url"], ("https://www." + domain[0].removeprefix("www.") + "/") if domain else ""),
                (u["facts_desc"], sep.join(s.values("description")))]
        return '<dl class="kv">' + "".join(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>" for k, v in rows if v) + "</dl>"

    def _file(self, name: str) -> str:
        if not self.site:
            return ""
        path = (self.site.package / name).resolve()
        if not path.is_relative_to(self.site.package.resolve()) or not path.is_file() or path.suffix not in _SHOWN_FILES:
            return ""
        return path.read_text(encoding="utf-8", errors="replace").strip()

    def struct(self) -> str:
        """The two changes behind the structured-signals card: the company block for the home page, and the titles."""
        u, s = self.u, self.site
        manifest = {item["item_id"]: item for item in s.manifest.get("items", [])}
        out = ""
        if "jsonld-organization" in manifest and manifest["jsonld-organization"].get("action") != "none":
            url = s.manifest.get("site_url", "")
            snippet = re.sub(r"<!--.*?-->\s*", "", self._file("jsonld/snippets.html"), flags=re.S).strip()
            decide = []
            if s.typed_name() and s.values("name"):
                decide.append(u["struct_a_name"].format(site=s.values("name")[0], yours=s.typed_name()))
            decide.append(u["struct_a_home"])
            send = (f'<p>{esc(u["struct_a_send"])}</p>{self.code(u["struct_a_msg"].format(url=url) + chr(10) + chr(10) + snippet, u["copy_code"])}'
                    if snippet else "")
            out += (f'<div class="blk"><h3>{esc(u["struct_a"])}</h3><p>{esc(u["struct_a_p"])}</p>{self.facts_list()}'
                    f'<h4>{esc(u["struct_a_decide"])}</h4>{self.steps(decide)}{send}</div>')
        rows = s.title_rows(u)
        wrong = [r for r in rows if r[2] != u["issue_none"]]
        if wrong:
            table = ui.table(u["struct_b_table"], [u["col_page"], u["col_title"], u["col_fix"]], [list(r) for r in wrong], self.new_id())
            tsv = "\n".join(["\t".join((u["col_page"], u["col_title"], u["col_fix"]))] + ["\t".join(r) for r in wrong])
            ident = self.new_id()
            out += (f'<div class="blk"><h3>{esc(u["struct_b"].format(n=len(wrong)))}</h3><p>{esc(u["struct_b_p"])}</p>{table}'
                    f'<p class="measure">{esc(u["struct_b_do"])}</p><pre id="{ident}" hidden>{esc(tsv)}</pre>{self.copy_button(ident, u["copy_table"])}</div>')
        return out

    def files_of(self, card: Card) -> str:
        """For a change the cards have no special layout for: each prepared file, ready to copy."""
        out = ""
        for item in card.items:
            for name in item.get("files") or []:
                text = self._file(name)
                if text:
                    target = str(item.get("target") or name)
                    out += self.disclosed(self.u["file_for"].format(target=target), self.code(text, self.u["copy_code"]))
        return out

    def what_to_do(self, card: Card) -> str:
        ident = card.ident
        if ident == "EVIDENCE_STRUCT_V1" and self.site and card.items:
            special = self.struct()
            if special:
                return special
        meta = A.CARDS.get(ident, {})
        lines = A.DO[self.lang].get(ident)
        intro = A.WHAT_IS[self.lang].get(ident, "")
        if ident == "EVIDENCE_ACCESS_ROBOTS_V1" and not self._robots_open():
            intro = A.WHAT_IS[self.lang].get("robots_plain", "")
        inner = (f"<p>{esc(intro)}</p>" if intro else "") + (self.steps(lines) if lines else "")
        if meta.get("questions"):
            inner += self.questions(card.pairs)
        if meta.get("list"):
            inner += self.listed(card.pairs, meta["list"])
        if ident == "EVIDENCE_ACCESS_ROBOTS_V1" and self.site:
            block = self._file("robots/butter-block.txt")
            if block:
                inner += self.disclosed(self.u["send_robots"], self.code(block, self.u["copy_code"]))
        elif ident == "EVIDENCE_FACT_PAGE_V1" and self.site:
            page = self._file("pages/facts.html")
            inner += f'<h4>{esc(self.u["file_facts"])}</h4>{self.facts_list()}'
            if page:
                inner += self.disclosed(self.u["send_facts"], self.code(page, self.u["copy_code"]))
        else:
            inner += self.files_of(card)
        return self.block(self.u["do"], inner)

    def _robots_open(self) -> bool:
        """True when this report's Quick check found every search crawler let in."""
        quick = self.r.quick
        if not quick:
            return False
        a08 = next((f for f in quick["findings"]["findings"] if f["rule_id"] == "A08"), None)
        return bool(a08 and a08["state"] == "passed")

    # ------------------------------------------------------------ how to tell, why, and from where

    def how_to_tell(self, card: Card) -> str:
        meta = A.CARDS.get(card.ident, {})
        fixed = A.CHECK[self.lang].get(card.ident)
        step = meta.get("step")
        if not fixed and step == "read":
            fixed = A.CHECK[self.lang]["access"]
        if not fixed and step == "describe":
            fixed = A.CHECK[self.lang]["describe"]
        if fixed:
            return self.block(self.u["check"], f'<p class="measure">{esc(fixed)}</p>')
        if step not in ("find", "cite"):
            return ""
        value = self.r.average(step, meta["line"])
        if value is None:
            return ""
        n = {"find": 2, "cite": 3}[step]
        weeks = meta.get("weeks", "2 到 4")
        if self.lang == "en":
            weeks = weeks.replace(" 到 ", " to ")
        line = self.r.w[f'line_{step}_{meta["line"]}']
        text = A.CHECK[self.lang]["measure"].format(weeks=weeks, n=n, name=self.r.step_name(n - 1), line=line, value=value)
        return self.block(self.u["check"], f'<p class="measure">{esc(text)}</p>')

    def ref(self, key: str, verdict: str) -> str:
        name, who, kind, url, found = A.SOURCES[key]
        head = (f'<b lang="en">{esc(name)}</b><span class="sub">{esc(who[self.lang])}{esc(self.c["sep"])}{esc(A.KIND[self.lang][kind])}</span>'
                if name else f'<b>{esc(who[self.lang])}</b>')
        link = f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(self.u["read"])}</a>' if url else ""
        cls = " other" if verdict == "no" else ""
        return (f'<li class="ref"><span class="who"><span class="verdict{cls}">{esc(A.SUPPORT[self.lang][verdict])}</span>{head}</span>'
                f'<span>{esc(found[self.lang])}</span>{link}</li>')

    def why(self, card: Card) -> str:
        refs = A.REFS.get(card.ident, ())
        if not refs:
            if not card.sources:
                return ""
            # a card this version has no plain summary for: the evidence table's own source lines, as written
            items = "".join(f"<li>{esc(s)}</li>" for s in card.sources)
            return self.block(self.u["why"], f'<ul class="plain">{items}</ul>')
        first, rest = refs[:3], refs[3:]
        inner = f'<ul class="refs">{"".join(self.ref(*r) for r in first)}</ul>'
        if rest:
            inner += self.disclosed(self.u["more_refs"].format(n=len(rest)), f'<ul class="refs">{"".join(self.ref(*r) for r in rest)}</ul>')
        return self.block(self.u["why"], inner)

    def from_results(self, card: Card) -> str:
        meta = A.CARDS.get(card.ident, {})
        if meta.get("step") not in ("find", "cite") or not card.pairs:
            return ""
        step, line = meta["step"], meta["line"]
        n = {"find": 2, "cite": 3}[step]
        intents = self.r.find if step == "find" else self.r.cite
        head = '<th scope="col"><span class="visually-hidden">AI</span></th>' + "".join(
            f'<th scope="col">{esc(i["short"][:1].upper() + i["short"][1:])}</th>' for i in intents)
        body = ""
        for key, short, _name in self.r.ais:
            cells = ""
            for intent in intents:
                cell = next((row[line] for row in intent["rows"] if row["ai"] == key), None)
                if not cell or cell["k"] is None:
                    cells += f'<td class="sub">{esc(self.c["not_shown_short"])}</td>'
                    continue
                value = sc.half_up(100 * cell["k"] / cell["n"]) if cell["n"] else 0
                hit = (key, intent["code"]) in card.pairs
                mark = f'<span class="visually-hidden">{esc(self.c["paren"].format(text=self.u["from_key"]))}</span>' if hit else ""
                cells += f'<td class="{"hit" if hit else ""}">{value}{mark}</td>'
            body += f'<tr><th scope="row">{esc(short)}</th>{cells}</tr>'
        label = self.r.w[f"line_{step}_{line}"]
        text = self.u["from_p"].format(line=label, line_lower=A.LINE_LOWER[f"{step}_{line}"], n=n, name=self.r.step_name(n - 1))
        legend = (f'<div class="legend"><span><i class="sw k-hit"></i>{esc(self.u["from_key"])}</span>'
                  f'<span><i class="sw k-rest"></i>{esc(self.u["from_other"])}</span></div>')
        cols = '<colgroup><col class="k">' + "<col>" * len(intents) + "</colgroup>"
        return self.block(self.u["from"], f'<p class="measure">{esc(text)}</p>{legend}<table class="from">{cols}<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>')

    def body(self, card: Card) -> str:
        return self.what_to_do(card) + self.how_to_tell(card) + self.why(card) + self.from_results(card)


def site_of(run_dir: str | None, lang: str) -> SiteRead | None:
    return SiteRead(Path(run_dir), lang) if run_dir and Path(run_dir).is_dir() else None
