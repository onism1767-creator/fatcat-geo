"""The long report's page: what GEO is and its four steps, the total score on a dial, each step with its score,
a chart and how to read it, the changes to make, measuring again, and the method.

The layout is the one the user signed off on 2026-11-28 (drafts in 肥猫与GEO/report-templates). Every number
comes from build.Sources; this file only arranges them and computes the scores of baseline 15.6.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from fatcat.report.page import data as page_data
from fatcat.report.page import score as sc
from fatcat.report.page import ui
from fatcat.report.page.cards import Cards, site_of
from fatcat.report.page.checks import Checks
from fatcat.report.page.ui import esc, rich
from fatcat.report.page.weblite_zh import translate
from fatcat.report.page.words import COMMON, FULL, GROUP_TITLES

STEP_KEYS = ("read", "find", "cite", "describe")

# The site reading's own limits, as the improve tool writes them (Chinese only, with internal product names),
# said again plainly in the report's language. Matched by how each line starts.
SITE_LIMITS = (
    ("Butter 不执行页面脚本", {"zh": "读网站时不运行页面脚本。靠脚本显示的文字和结构化数据看不到，相关检查可能漏报或误报。",
                         "en": "Reading your site does not run page scripts, so text and structured data added by scripts are not seen, and related checks can miss or misreport."}),
    ("隐藏文本只看", {"zh": "隐藏文字只按页面自身的样式判断，不读外部样式表，可能有漏掉的。",
                 "en": "Hidden text is judged from the page's own styles only, not external style sheets, so some can be missed."}),
    ("「可见日期真实性」", {"zh": "日期检查只能看出前后矛盾，不能证明日期是真的。", "en": "The date check can only find contradictions. It cannot prove a date is true."}),
    ("「数值可溯源」", {"zh": "数字出处是按规则判断的，只给提醒，可能看错。", "en": "The check for sources of numbers is a rule that only raises notices and can be wrong."}),
    ("robots 放行、可达性", {"zh": "爬虫能不能访问、页面打不打得开，在第 1 步检查。", "en": "Whether crawlers may visit and whether pages load is checked in step 1."}),
    ("只检查了本次读到的页面", {"zh": "只检查了这次读到的页面，结果不代表整个网站。", "en": "Only the pages read this time were checked, not the whole site."}),
)


def plain_limit(text: str, lang: str) -> str:
    for start, said in SITE_LIMITS:
        if text.startswith(start):
            return said[lang]
    return translate(text) if lang == "zh" else text


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def _pct(k: int, n: int) -> int | None:
    return sc.half_up(100 * k / n) if n else None


def _pool(cells: list[dict | None]) -> tuple[int, int] | None:
    seen = [c for c in cells if c and c["k"] is not None]
    return (sum(c["k"] for c in seen), sum(c["n"] for c in seen)) if seen else None


def _first_sentence(text: str, lang: str) -> str:
    cut = text.find("。") if lang == "zh" else text.find(". ")
    return text[: cut + 1] if cut >= 0 else text


GROUP_OF_RULE = {"A": "access", "I": "indexability", "R": "representation", "C": "content"}


def readable(bundle: dict | None) -> dict | None:
    """A copy of the Quick check bundle in which every finding has the fields the page draws. A bundle that
    lacks one (an older or newer ruleset) is still shown, with what it has."""
    if not bundle or not (bundle.get("findings") or {}).get("findings"):
        return None
    findings = []
    for f in bundle["findings"]["findings"]:
        f = dict(f)
        f.setdefault("group", GROUP_OF_RULE.get(str(f.get("rule_id", "")).strip()[:1], "content"))
        f.setdefault("label", f.get("name") or f.get("rule_id", ""))
        f.setdefault("name", f["label"])
        f["value"] = f.get("value") or ""
        f.setdefault("observation", "")
        f.setdefault("rule_version", "")
        if f.get("state") == "issue" and not f.get("severity"):
            f["severity"] = "low"
        findings.append(f)
    return {**bundle, "findings": {**bundle["findings"], "findings": findings}}


def _day(stamp: Any) -> str:
    try:
        return datetime.fromisoformat(str(stamp).replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d")
    except ValueError:
        return ""


class Page:
    def __init__(self, builder: Any, lang: str, *, title: str, generated: str, warning: str | None = None,
                 project: dict | None = None) -> None:
        """builder: build._Builder over the report's Sources (its method / limits / files blocks are used as they are)."""
        self.b, self.s, self.lang = builder, builder.s, lang
        self.c, self.w = COMMON[lang], FULL[lang]
        self.title, self.generated, self.warning = title, generated, warning
        self.project = project or {}
        m = page_data.Measured(self.s.toast, lang)
        self.m = m
        self.ais, self.find, self.cite, self.mention, self.prompts = m.ais, m.find, m.cite, m.mention, m.prompts
        self.unprompted = [i for i in m.mention if i["code"] != "brand_fact"]
        self.direct = [i for i in m.mention if i["code"] == "brand_fact"]
        self.quick = readable(self.s.weblite)
        self.qscore = sc.quick(self.quick["findings"]["findings"]) if self.quick else None
        pooled = []
        for key, _short, _name in self.ais:
            def cells(stage, line, key=key):
                return [next((r[line] for r in i["rows"] if r["ai"] == key), None) for i in stage]
            pooled.append({"key": key, "find_own": _pool(cells(self.find, "own")), "find_third": _pool(cells(self.find, "third")),
                           "cite_own": _pool(cells(self.cite, "own")), "cite_third": _pool(cells(self.cite, "third")),
                           "mention": _pool(cells(self.unprompted, "own"))})
        self.pooled = {p["key"]: p for p in pooled}
        self.score = sc.toolkit(pooled, self.qscore["total"] if self.qscore else None)
        self.per_ai = {row["key"]: row for row in self.score["per_ai"]}
        job = (self.s.toast or {}).get("job") or {}
        self.brand = (job.get("brand") or {}).get("name") or title.split(" · ")[0]
        self.ids = 0
        butter = self.s.butter or {}
        self.site = site_of(butter.get("dir"), lang)
        self.card_list = page_data.cards_of(builder.cards, m, lang)
        self.cards = Cards(self, self.site, m.cited)

    # ------------------------------------------------------------ small things

    def new_id(self) -> str:
        self.ids += 1
        return f"t{self.ids}"

    def band(self, value: int | None) -> tuple[str, str]:
        name = sc.band(value)
        return name, self.c["band_" + name]

    def step_name(self, i: int) -> str:
        return self.c["step_names"][i]

    def step_ref(self, i: int) -> str:
        return self.c["step_ref"].format(n=i + 1, name=self.step_name(i))

    def step_title(self, i: int) -> str:
        title = self.w[("read_title", "find_title", "cite_title", "describe_title")[i]]
        return self.c["step_title"].format(n=i + 1, name=self.step_name(i), title=title)

    def average(self, step: str, line: str) -> int | None:
        """The mean over the AIs of one row of a step: the number the step's opening sentence names."""
        rows = [self.per_ai[k] for k, _s, _n in self.ais if self.per_ai[k][step] is not None]
        value = sc.mean([r[f"{step}_{line}"] for r in rows])
        return None if value is None else sc.half_up(value)

    def summary_chart(self, pairs: list[tuple[int | None, str]], extra: str = "") -> str:
        """The opening sentence of a step, drawn: a hundred squares for each number in it."""
        squares = "".join(ui.waffle(value, label, self.w["w_unit"]) for value, label in pairs if value is not None)
        if not squares:
            return extra
        return f'<div class="sumchart"><div class="waffles">{squares}</div><p class="sub">{esc(self.w["w_key"])}</p>{extra}</div>'

    def step_label(self, i: int) -> str:
        value = self.score["steps"][STEP_KEYS[i]]
        if value is None:
            return self.c["step_label_none"].format(n=i + 1, name=self.step_name(i))
        return self.c["step_label"].format(n=i + 1, name=self.step_name(i), score=value, band=self.band(value)[1])

    def blocks(self, blocks: list[Any]) -> str:
        """The paragraphs, lists, tables and before/after pages the toolkit writes, set in this template's type."""
        out = []
        for b in blocks:
            foreign = f'<p class="sub">{esc(self.c["part_zh" if b.lang == "zh" else "part_en"])}</p>' if b.lang and b.lang != self.lang else ""
            attr = f' lang="{b.lang}"' if b.lang else ""
            if b.kind == "p":
                out.append(f'<p class="measure"{attr}>{rich(b.text)}</p>')
            elif b.kind == "note":
                out.append(f'<p class="field plain measure"{attr}>{rich(b.text)}</p>')
            elif b.kind == "list":
                items = "".join(f"<li>{rich(i)}</li>" for i in b.items)
                head = f"<h3>{esc(b.caption)}</h3>" if b.caption else ""
                out.append(f'<div class="tight">{head}{foreign}<ul class="plain"{attr}>{items}</ul></div>')
            elif b.kind == "table":
                out.append(f'<div class="tight">{foreign}{ui.table(b.caption, b.head, b.rows, self.new_id(), lang=b.lang)}</div>')
            elif b.kind == "pair":
                out.append(self.pair(b))
        return "".join(out)

    def pair(self, block: Any) -> str:
        parts = ""
        for side in block.sides:
            ident = self.new_id()
            units = side.units or [""] * len(side.head)
            head = "".join(f'<th scope="col">{esc(cell)}' + (f'<span class="unit">{esc(unit)}</span>' if unit else "") + "</th>"
                           for cell, unit in zip(side.head, units, strict=False))
            body = "".join("<tr>" + "".join(f'<th scope="row">{esc(c)}</th>' if i == 0 else f"<td>{esc(c)}</td>" for i, c in enumerate(row)) + "</tr>"
                           for row in side.rows)
            parts += (f'<section class="side {side.tone}" aria-labelledby="{ident}"><h3 id="{ident}">{esc(side.title)}</h3><p class="sub">{esc(side.sub)}</p>'
                      f'<div class="table-wrapper"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div></section>')
        return f'<div class="pair">{parts}</div>'

    def section(self, ident: str, inner: str, next_id: str | None = None, next_name: str = "") -> str:
        nxt = (f'<p class="next d2"><a href="#{next_id}">{esc(self.c["next"].format(name=next_name))}</a></p>' if next_id else "")
        return f'<section class="sec" id="{ident}" tabindex="-1" aria-labelledby="h-{ident}">{inner}{nxt}</section>'

    def legend(self, with_hidden: bool) -> str:
        items = "".join(f'<span><i class="sw h{i}"></i>{esc(text)}</span>' for i, text in enumerate(self.c["legend"]))
        if with_hidden:
            items += f'<span><i class="sw hx"></i>{esc(self.c["legend_none"])}</span>'
        return f'<div class="legend">{items}</div>'

    # ------------------------------------------------------------ charts

    def sample(self, intent: dict) -> str:
        found = self.prompts.get(intent["code"]) or []
        return found[0] if found else ""

    def _square(self, intent: dict, key: str, short: str, line: str) -> tuple[str, tuple | None]:
        cell = next((r[line] for r in intent["rows"] if r["ai"] == key), None)
        k, n = (cell["k"], cell["n"]) if cell and cell["k"] is not None else (None, None)
        if k is None:
            return (f'<td class="hx" data-tip="{esc(short + self.c["colon"] + self.c["not_shown"])}">'
                    f'<span class="visually-hidden">{esc(self.c["not_shown"])}</span></td>', None)
        p = _pct(k, n)
        level = 3 if p >= 80 else 2 if p >= 50 else 1 if p >= 20 else 0
        tip = f'{short}{self.c["sep"]}{intent["short"]}{self.c["colon"]}{self.c["answers"].format(k=k, n=n)}'
        return (f'<td class="h{level}" data-tip="{esc(tip)}">{p}%'
                f'<span class="visually-hidden">{self.c["paren"].format(text=self.c["answers"].format(k=k, n=n))}</span></td>', (k, n, p))

    def zones(self, title: str, intents: list[dict], lines: list[tuple[str, str]], *, hidden: bool = False) -> str:
        """Each kind of question in a field of its own: what it is, one of the questions, and a square per AI."""
        w, c = self.w, self.c
        head = f'<th scope="col"><span class="visually-hidden">{esc(w["kind"])}</span></th>' + "".join(
            f'<th scope="col" data-tip="{esc(name)}"><span class="colbtn">{esc(short)}</span></th>' for _k, short, name in self.ais)
        cols = '<colgroup><col class="k">' + "<col>" * len(self.ais) + "</colgroup>"
        groups = {False: "", True: ""}
        for intent in intents:
            body = ""
            for line, label in lines:
                body += f'<tr><th scope="row">{esc(label)}</th>' + "".join(
                    self._square(intent, key, short, line)[0] for key, short, _n in self.ais) + "</tr>"
            n = intent["questions"]
            count = w["kinds_n_1"] if n == 1 else w["kinds_n"].format(n=n)
            sample = self.sample(intent)
            sample_html = (f'<span class="sample"><span class="sub">{esc(w["eg_label"])}</span>“{esc(sample)}”</span>' if sample else "")
            groups[intent["code"] == "brand_fact"] += (
                f'<div class="zone"><div class="zhead"><b>{esc(_cap(intent["short"]))}</b>'
                f'<span class="sub">{esc(intent["long"])}{esc(c["paren"].format(text=count))}</span>{sample_html}</div>'
                f'<table class="heat">{cols}<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')
        out = ""
        for is_direct, label in ((False, w["kinds_indirect"]), (True, w["kinds_direct"])):
            if groups[is_direct]:
                out += f'<div class="zgroup"><p class="zg">{esc(label)}</p>{groups[is_direct]}</div>'
        return f'<figure class="d2"><figcaption><b>{esc(title)}</b></figcaption><div class="zones">{out}</div>{self.legend(hidden)}</figure>'

    def example(self, intents: list[dict], line: str, did: str) -> str:
        """One square read out in words, so the reader knows what a number means."""
        best = None
        for intent in intents:
            for key, short, _n in self.ais:
                got = self._square(intent, key, short, line)[1]
                if got and got[0] and (best is None or got[2] > best[0][2]):
                    best = (got, short, intent["short"])
        if not best:
            return ""
        (k, n, p), ai, kind = best
        return self.w["eg"].format(ai=ai, kind=kind, n=n, k=k, p=p, did=self.w[did])

    def counts(self, intents: list[dict], lines: list[tuple[str, str]]) -> str:
        """Every count behind the squares as one plain table."""
        w, c = self.w, self.c
        rows, any_note = [], False
        for intent in intents:
            for key, short, name in self.ais:
                row = [_cap(intent["short"]), name]
                for line, _label in lines:
                    got = self._square(intent, key, short, line)[1]
                    row.append(f'{c["answers"].format(k=got[0], n=got[1])}{c["paren"].format(text=str(got[2]) + "%")}' if got else c["not_shown"])
                found = next((r for r in intent["rows"] if r["ai"] == key), {})
                m = found.get("not_searched") or 0
                note = w["not_searched"].format(m=m) if m and lines[0][1] == w.get("line_find_own") else ""
                row.append(note)
                any_note = any_note or bool(note)
                rows.append(row)
        head = [w["kind"], w["byai_ai"], *[label for _l, label in lines], w["counts_note"]]
        if not any_note:
            head, rows = head[:-1], [r[:-1] for r in rows]
        return ui.table(w["counts_h"], head, rows, self.new_id())

    def by_ai(self) -> str:
        w = self.w
        head = f'<th scope="col">{esc(w["byai_ai"])}</th>' + "".join(f'<th scope="col">{esc(self.step_ref(i))}</th>' for i in (1, 2, 3))
        body = ""
        for key, short, name in self.ais:
            row = f'<th scope="row" data-tip="{esc(name)}">{esc(short)}</th>'
            for step in ("find", "cite", "describe"):
                value = self.per_ai[key][step]
                if value is None:
                    row += f'<td><span class="sub">{esc(self.c["not_shown_short"])}</span></td>'
                else:
                    shown = sc.half_up(value)
                    row += f'<td class="{ui.low(shown).strip()}"><span class="mini">{ui.bar(value)}<b>{shown}</b></span></td>'
            body += f'<tr data-ai="{key}">{row}</tr>'
        foot = f'<th scope="row">{esc(w["byai_avg"])}</th>' + "".join(
            f'<td><span class="mini{ui.low(self.score["steps"][s])}">{ui.bar(self.score["steps"][s])}<b>{"" if self.score["steps"][s] is None else self.score["steps"][s]}</b></span></td>'
            for s in ("find", "cite", "describe"))
        return (f'<figure class="d2"><figcaption><b>{esc(w["byai_h"])}</b></figcaption>'
                f'<div class="table-wrapper"><table class="grid"><thead><tr>{head}</tr></thead><tbody>{body}</tbody>'
                f"<tfoot><tr>{foot}</tr></tfoot></table></div></figure>")

    def bars(self) -> str:
        rows = ""
        for key, short, name in self.ais:
            pair = self.pooled[key]["mention"]
            if not pair:
                continue
            k, n = pair
            p = _pct(k, n)
            rows += (f'<div class="barrow{ui.low(p)}" data-tip="{esc(name)}">'
                     f'<span class="nm">{esc(short)}</span>{ui.bar(p)}<span class="val"><b>{p}%</b>{self.c["sep"]}{esc(self.c["answers"].format(k=k, n=n))}</span></div>')
        sample = self.sample(self.unprompted[0]) if self.unprompted else ""
        note = f'<span>{esc(self.w["sample_line"].format(sample=sample))}</span>' if sample else ""
        return f'<figure class="d2"><figcaption><b>{esc(self.w["bars_h"])}</b>{note}</figcaption><div class="bars">{rows}</div></figure>'

    def rivals(self) -> str:
        names: list[str] = []
        totals: dict[tuple[str, str], list[int]] = {}
        for intent in self.unprompted:
            for row in self.m.compares.get(intent["code"], []):
                you = totals.setdefault(("", row["ai"]), [0, 0])
                you[0] += row["you"][0]
                you[1] += row["you"][1]
                for rival in row["rivals"]:
                    if rival["name"] not in names:
                        names.append(rival["name"])
                    slot = totals.setdefault((rival["name"], row["ai"]), [0, 0])
                    slot[0] += rival["k"]
                    slot[1] += rival["n"]
        if not names:
            return ""
        head = f'<th scope="col">{esc(self.w["brand_col"])}</th>' + "".join(
            f'<th scope="col" data-ai="{key}">{esc(short)}</th>' for key, short, _n in self.ais)
        body = ""
        for brand in ["", *names]:
            row = f'<th scope="row">{esc(brand or self.w["you"] + self.c["paren"].format(text=self.brand))}</th>'
            for key, short, _n in self.ais:
                k, n = totals.get((brand, key), [0, 0])
                p = _pct(k, n)
                if p is None:
                    row += f'<td data-ai="{key}"></td>'
                else:
                    tip = f'{brand or self.brand}{self.c["sep"]}{short}{self.c["colon"]}{self.c["answers"].format(k=k, n=n)}'
                    row += (f'<td data-ai="{key}" data-tip="{esc(tip)}"><span class="mini">{ui.bar(p)}<b>{p}%</b></span>'
                            f'<span class="visually-hidden">{self.c["paren"].format(text=self.c["answers"].format(k=k, n=n))}</span></td>')
            body += f'<tr class="{"you" if not brand else "rival"}">{row}</tr>'
        w, gap = self.w, (" " if self.lang == "en" else "")
        note = w["rivals_p"]
        first = next(((key, short) for key, short, _n in self.ais if totals.get(("", key), [0, 0])[1]), None)
        if first:
            k, n = totals[("", first[0])]
            note += gap + w["rivals_eg"].format(ai=first[1], n=n, k=k, brand=self.brand, p=_pct(k, n))
        return (f'<figure class="d2"><figcaption><b>{esc(w["rivals_h"])}</b><span>{esc(note)}</span></figcaption>'
                f'<div class="table-wrapper"><table class="grid"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div></figure>')

    def tone(self) -> str:
        w = self.w
        rows, any_mixed = "", False
        for key, short, _name in self.ais:
            pos = neu = neg = mixed = 0
            for items in self.m.tones.values():
                for item in items:
                    if item["ai"] == key:
                        pos, neu, neg, mixed = pos + item["pos"], neu + item["neu"], neg + item["neg"], mixed + item["mixed"]
            total = pos + neu + neg + mixed
            if not total:
                continue
            any_mixed = any_mixed or bool(mixed)
            share = lambda v, whole=total: 100 * v / whole  # noqa: E731
            middle = neu + mixed
            left = (f'<i class="t-neg" style="inline-size:{share(neg):.1f}%"></i>' if neg else "") + f'<i class="t-neu" style="inline-size:{share(middle) / 2:.1f}%"></i>'
            right = f'<i class="t-neu" style="inline-size:{share(middle) / 2:.1f}%"></i>' + (f'<i class="t-pos" style="inline-size:{share(pos):.1f}%"></i>' if pos else "")
            said = w["tone_val"].format(pos=pos, neu=neu, neg=neg) + (w["tone_mixed"].format(m=mixed) if mixed else "")
            rows += (f'<div class="tonerow" data-ai="{key}"><span class="nm">{esc(short)}</span><span class="l">{left}</span><span class="r">{right}</span>'
                     f'<span class="val">{esc(said)}</span></div>')
        if not rows:
            return ""
        legend = (f'<div class="legend"><span><i class="sw t-neg"></i>{esc(w["tone_neg"])}</span><span><i class="sw t-neu"></i>{esc(w["tone_neu_mixed"] if any_mixed else w["tone_neu"])}</span>'
                  f'<span><i class="sw t-pos"></i>{esc(w["tone_pos"])}</span></div>')
        return f'<figure class="d2"><figcaption><b>{esc(w["tone_h"])}</b><span>{esc(w["tone_p"])}</span></figcaption>{legend}<div class="tone">{rows}</div></figure>'

    # ------------------------------------------------------------ the parts

    def rail(self, items: list[dict]) -> str:
        c = self.c
        lis = ""
        for item in items:
            node = f'<span class="node n">{item["no"]}</span>' if item.get("no") else '<span class="node"></span>'
            sc_html = f'<span class="sc">{item["score"]}</span>' if item.get("score") is not None else "<span></span>"
            lis += f'<li><a href="#{item["id"]}" data-name="{esc(item["name"])}">{node}<span>{esc(item["name"])}</span>{sc_html}</a></li>'
        return (f'<a class="skip" href="#main">{esc(c["skip"])}</a><div class="shell"><nav class="rail" aria-label="{esc(c["nav"])}">'
                f'<details class="route-box" open><summary><span class="brand">{esc(c["brand"])}</span><span class="here" data-here></span></summary>'
                f'<div class="route-panel"><ol class="route">{lis}</ol></div></details></nav>')

    def part_summary(self) -> str:
        c, w = self.c, self.w
        steps = ""
        for i in range(4):
            value = self.score["steps"][STEP_KEYS[i]]
            shown = ui.band_html(*self.band(value)) if value is None else f'{value} {ui.band_html(*self.band(value))}'
            steps += (f'<a class="step" href="#step-{i + 1}"><span class="k"><i>{i + 1}</i>{esc(self.step_name(i))}</span>'
                      f'<span>{esc(c["step_lines"][i])}</span><span class="s">{shown}</span></a>')
        warning = f'<p class="field warn measure" role="note">{esc(self.warning)}</p>' if self.warning else ""
        inner = (f'<header class="hero">{ui.CAT}<h1 id="h-summary">{esc(self.title)}</h1><p class="sub">{esc(self.generated)}</p></header>{warning}'
                 f'<div class="stack"><h2>{esc(w["intro_h"])}</h2><p class="measure">{esc(c["geo"])} {esc(w["intro_p"])}</p></div>'
                 f'<div class="steps">{steps}</div>')
        return self.section("summary", inner, "score", w["nav_score"])

    def part_score(self) -> str:
        c, w = self.c, self.w
        steps, total = self.score["steps"], self.score["total"]
        titles = (w["read_title"], w["find_title"], w["cite_title"], w["describe_title"])
        parts = [{"no": i + 1, "href": f"#step-{i + 1}", "score": steps[key], "label": self.step_label(i),
                  "name": self.step_name(i), "what": titles[i], "band": self.band(steps[key])} for i, key in enumerate(STEP_KEYS)]
        scored = [(i, steps[k]) for i, k in enumerate(STEP_KEYS) if steps[k] is not None]
        gap = " " if self.lang == "en" else ""
        named = self.brand + (" " if self.lang == "zh" and self.brand[-1:].isascii() else "")
        lede = w["score_none"] if total is None else w["score_line"].format(
            brand=named, total=total, band=self.band(total)[1].lower() if self.lang == "en" else self.band(total)[1])
        if len(scored) > 1:
            i, value = min(scored, key=lambda pair: pair[1])
            lede += gap + w["score_weakest"].format(n=i + 1, name=self.step_name(i), score=value)
        for i, key in enumerate(STEP_KEYS):
            if steps[key] is None and total is not None:
                lede += gap + w["score_missing"].format(n=i + 1, name=self.step_name(i))
        how = [w["score_howto"][0] + gap + c["bands_line"]]
        calc = None
        if scored:
            total_sum = " + ".join(f"{self.step_name(i)} {v}" for i, v in scored)
            calc = (c["calc"], [w["score_calc"].format(sum=total_sum, count=len(scored), total=total)])
        picks = "".join(f'<a class="pick" href="#card-{n}"><span>{rich(card.title)}</span></a>' for n, card in enumerate(self.card_list[:3], 1))
        first = f'<div class="stack d2"><h3>{esc(w["first_h"])}</h3><div class="picks">{picks}</div></div>' if picks else ""
        inner = (ui.opener("score", w["score_h"], lede)
                 + f'<div class="scoreblock dialwrap">{ui.dial(parts, total, self.band(total), c["out_of"], lede)}{ui.meters(parts)}</div>'
                 + ui.howto(c["howto"], how, calc) + (self.by_ai() if self.ais else "") + first)
        return self.section("score", inner, "step-1", self.step_ref(0))

    def _not_run(self, no: int, text: str, extra: str = "") -> str:
        inner = ui.opener(f"step-{no}", self.step_title(no - 1), text, score=None, band=self.band(None), out_of=self.c["out_of"], scored=True) + extra
        nxt = (f"step-{no + 1}", self.step_ref(no)) if no < 4 else ("advice", self.w["nav_advice"])
        return self.section(f"step-{no}", inner, *nxt)

    def part_read(self) -> str:
        c, w = self.c, self.w
        value = self.score["steps"]["read"]
        if not self.quick:
            extra = self.blocks(self.b.access()) if (self.s.toast or self.s.butter) else ""
            return self._not_run(1, w["read_none"], extra)
        q = self.qscore
        findings = self.quick["findings"]["findings"]
        checks = Checks(findings, self.lang, top_id=(self.quick["findings"].get("summary") or {}).get("top_finding_id"))
        issues = sum(f["state"] == "issue" for f in findings)
        issue_text = w["read_issues_0"] if not issues else w["read_issues_1"] if issues == 1 else w["read_issues_n"].format(n=issues)
        manifest = self.quick.get("manifest") or {}
        lede = w["read_lede"].format(done=q["completed"], total=q["checks"], issues=issue_text, url=manifest.get("final_url") or manifest.get("checked_url"))
        calc_lines = list(w["read_calc"])
        for key in sc.GROUPS:
            g = q["groups"][key]
            name = GROUP_TITLES[self.lang][key]
            calc_lines.append(w["read_calc_none"].format(name=name) if g["score"] is None
                              else w["read_calc_row"].format(name=name, kept=g["kept"], possible=g["possible"], score=g["score"]))
        unknown = "" if self.quick.get("ruleset_known", True) else f'<p class="field plain measure">{esc(self.b.w["c1_wl_unknown"].format(ruleset=manifest.get("ruleset_version")))}</p>'
        inner = (ui.opener("step-1", self.step_title(0), lede, score=value, band=self.band(value), out_of=c["out_of"], scored=True)
                 + unknown + checks.strip(findings) + ui.howto(c["howto"], list(w["read_howto"]), (c["calc"], calc_lines))
                 + checks.map(more_key="pick_full")
                 + ui.more(w["read_more"], checks.all_rows() + checks.noted(self.quick["findings"].get("informational") or [], "notes", self.new_id()), "read-more"))
        return self.section("step-1", inner, "step-2", self.step_ref(1))

    def part_two_lines(self, no: int, key: str, intents: list[dict]) -> str:
        c, w = self.c, self.w
        value = self.score["steps"][key]
        if not intents or value is None:
            return self._not_run(no, self.b.w["not_done_ai"] if not intents else w["step_unseen"])
        rows = [self.per_ai[k] for k, _s, _n in self.ais]
        own = sc.mean([r[key + "_own"] for r in rows if r[key] is not None])
        third = sc.mean([r[key + "_third"] for r in rows if r[key] is not None])
        lede = w[key + "_lede"].format(own=sc.half_up(own), third=sc.half_up(third))
        kinds = len(intents)
        lines = [("own", w[f"line_{key}_own"]), ("third", w[f"line_{key}_third"])]
        gap = " " if self.lang == "en" else ""
        how = [w[key + "_howto"][0], w[key + "_howto"][1].format(kinds=kinds) + gap + self.example(intents, "own", "did_" + key)]
        hidden = [short for k, short, _n in self.ais if self.per_ai[k][key] is None]
        if hidden:
            how.append(w[key + "_hidden" if key + "_hidden" in w else "find_hidden"].format(names=self.c["sep"].join(hidden)))
        calc_lines = list(w[key + "_calc"])
        used = []
        for k, short, _n in self.ais:
            r = self.per_ai[k]
            if r[key] is None:
                calc_lines.append(w["calc_ai_none"].format(name=short))
            else:
                used.append(r[key])
                calc_lines.append(w["calc_ai"].format(name=short, own=f"{r[key + '_own']:.1f}", third=f"{r[key + '_third']:.1f}", score=f"{r[key]:.1f}"))
        if used:
            calc_lines.append(w["calc_step"].format(sum=" + ".join(f"{v:.1f}" for v in used), count=len(used), score=value))
        heat = self.zones(w["zones_" + key].format(kinds=kinds), intents, lines, hidden=bool(hidden))
        extra = ""
        if key == "cite" and self.s.toast:
            listed = self.blocks(self.b._domains())
            extra = f'<div class="field plain d2">{listed}</div>' if listed else ""
        chart = self.summary_chart([(self.average(key, line), w[f"w_{key}_{line}"]) for line in ("own", "third")])
        inner = (ui.opener(f"step-{no}", self.step_title(no - 1), lede, score=value, band=self.band(value), out_of=c["out_of"], scored=True)
                 + chart + ui.howto(c["howto"], how, (c["calc"], calc_lines)) + heat + extra + ui.more(c["more"], self.counts(intents, lines)))
        return self.section(f"step-{no}", inner, f"step-{no + 1}", self.step_ref(no))

    def part_describe(self) -> str:
        c, w = self.c, self.w
        value = self.score["steps"]["describe"]
        rates = [(short, self.per_ai[k]["describe"]) for k, short, _n in self.ais if self.per_ai[k]["describe"] is not None]
        if value is None or not rates:
            return self._not_run(4, self.b.w["not_done_ai"] if not self.mention else w["step_unseen"])
        best = max(rates, key=lambda pair: pair[1])
        gap = " " if self.lang == "en" else ""
        lede = w["describe_lede"].format(avg=value, best=best[0], p=sc.half_up(best[1]))
        able = ""
        if self.direct and self.m.direct_ok:
            lede += gap + w["describe_direct"].format(n=len(self.ais))
            chips = "".join(f'<span class="pill"><i class="g g-passed"></i>{esc(short)}</span>' for _k, short, _n in self.ais)
            able = f'<div class="tight"><p class="sub">{esc(w["w_direct"])}</p><div class="whoq">{chips}</div></div>'
        calc_lines = list(w["describe_calc"])
        for k, short, _n in self.ais:
            pair = self.pooled[k]["mention"]
            if pair:
                calc_lines.append(w["calc_ai_one"].format(name=short, k=pair[0], n=pair[1], score=f"{self.per_ai[k]['describe']:.1f}"))
        calc_lines.append(w["calc_step"].format(sum=" + ".join(f"{v:.1f}" for _s, v in rates), count=len(rates), score=value))
        kinds = len(self.mention)
        lines = [("own", w["line_mention"])]
        heat = self.zones(w["zones_describe"].format(kinds=kinds), self.mention, lines)
        sample = self.sample(self.unprompted[0]) if self.unprompted else ""
        how = [w["describe_howto"][0] + (gap + w["sample_line"].format(sample=sample) if sample else ""),
               w["describe_howto"][1].format(kinds=kinds) + gap + self.example(self.unprompted, "own", "did_mention"), w["describe_howto"][2]]
        rest = [b for b in self.b.stage("mention") if not (b.kind == "table" and len(b.head) == 2)]
        old = self.counts(self.mention, lines) + self.blocks(rest)
        inner = (ui.opener("step-4", self.step_title(3), lede, score=value, band=self.band(value), out_of=c["out_of"], scored=True)
                 + self.summary_chart([(value, w["w_mention"])], able) + ui.howto(c["howto"], how, (c["calc"], calc_lines))
                 + self.bars() + heat + self.rivals() + self.tone() + ui.more(c["more"], old))
        return self.section("step-4", inner, "advice", w["nav_advice"])

    def deck(self) -> tuple[str, str]:
        """The sentence that counts the cards, and the same drawn: one shape per card, by where it came from."""
        cards = self.b.cards
        total = len(cards)
        if not total:
            return self.b.w["not_done"], ""
        measured, read = sum(1 for c in cards if c.toast), sum(1 for c in cards if c.items)
        both = sum(1 for c in cards if c.toast and c.items)
        lede = self.b.w["c8_stats"].format(cards=total, cards_s="" if total == 1 else "s", toast=measured, butter=read,
                                           both=self.b.w["c8_both"].format(n=both) if both else "")
        w = self.w
        shapes = '<i class="card"></i>' * (measured - both) + '<i class="card both"></i>' * both + '<i class="card site"></i>' * (read - both)
        legend = "".join(f'<span><i class="sw k-{kind}"></i>{esc(w[key].format(n=n))}</span>'
                         for kind, key, n in (("ink", "deck_m", measured - both), ("both", "deck_b", both), ("site", "deck_s", read - both)) if n)
        chart = (f'<div class="sumchart"><div class="strip" role="img" aria-label="{esc(w["deck"].format(n=total))}">{shapes}</div>'
                 f'<div class="legend">{legend}</div></div>')
        return lede, chart

    def part_advice(self) -> str:
        c, w = self.c, self.w
        lede, chart = self.deck()
        cards_html, used = "", set()
        for n, card in enumerate(self.card_list, 1):
            step = card.step
            used.add(step)
            tags = (f'<span class="tag">{esc(w["tag_step"].format(n=step, name=self.step_name(step - 1)))}</span>' if step
                    else f'<span class="tag">{esc(w["tag_site"])}</span>')
            for text in (self.cards.who(card), self.cards.strength(card)):
                if text:
                    tags += f'<span class="tag">{esc(text)}</span>'
            if card.experiment:
                tags += f'<span class="tag try">{esc(w["tag_try"])}</span>'
            kind = f"s{step}" if step else "site"
            cards_html += (f'<details class="adv" id="card-{n}" data-kind="{kind}"><summary><span class="head"><span class="t">{rich(card.title)}</span>'
                           f'<span class="tags">{tags}</span></span></summary><div class="in">{self.cards.body(card)}</div></details>')
        filters = ""
        if self.card_list:
            chips = f'<button type="button" data-want="" aria-pressed="true">{esc(w["advice_all"])}</button>'
            for step in (1, 2, 3, 4):
                if step in used:
                    chips += f'<button type="button" data-want="s{step}" aria-pressed="false">{esc(self.step_ref(step - 1))}</button>'
            if None in used:
                chips += f'<button type="button" data-want="site" aria-pressed="false">{esc(w["advice_site"])}</button>'
            filters = (ui.howto(c["howto"], list(w["advice_howto"]))
                       + f'<div class="ctl d2"><span id="advf">{esc(w["advice_filter"])}</span><div class="seg" role="group" aria-labelledby="advf" data-filter="#cards" data-how="hide">{chips}</div></div>'
                       + f'<div class="cards d2" id="cards">{cards_html}</div>')
        fine = (f'<p class="sub measure">{esc(self.b.w["c8_already"].format(n=self.b.already_fine, n_s="" if self.b.already_fine == 1 else "s"))}</p>'
                if self.b.already_fine else "")
        if self.site:
            read = self.site.block()
        elif self.s.butter:  # the run folder is gone: what the site reading wrote down, as plain lists and tables
            read = f'<div class="stack d2"><h3>{esc(w["site_h"]) if "site_h" in w else ""}</h3>{self.blocks(self.b.facts())}{self.blocks(self.b.content())}</div>'
        else:
            read = ""
        inner = ui.opener("advice", w["advice_title"], lede) + chart + filters + fine + read
        return self.section("advice", inner, "compare", w["nav_compare"])

    def part_compare(self) -> str:
        """When to measure again, where, and where the before and after show. The entry page does the work
        (recording the day, starting the paid measurement, comparing); this part leads there."""
        c, w = self.c, self.w
        job = (self.s.toast or {}).get("job") or {}
        spent = job.get("spent_usd")
        cost = f"${float(spent):.2f}" if spent is not None else ""
        day = _day(job.get("started_at") or job.get("created_at"))
        scope = w["arch_scope"].format(m=job.get("n_targets"), q=job.get("n_prompts"), a=job.get("n_runs")) if job.get("n_runs") else ""
        base = f'{self.project.get("hub", "")}/projects/{self.project["id"]}' if self.project.get("id") else ""
        link = lambda label, primary=False: (f'<a class="btn{" primary" if primary else ""}" href="{esc(base)}">{esc(label)}</a>' if base else "")  # noqa: E731
        compared = self.s.compare
        flow_4 = f'<span class="s">{link(w["flow_4_b"])}</span>' if compared else f'<span class="s sub">{esc(w["flow_4_wait"])}</span>'
        flow = (
            f'<li class="step"><span class="k"><i>1</i>{esc(w["flow_1_h"])}</span><span>{esc(w["flow_1_p"])}</span><span class="s">{link(w["flow_1_b"])}</span></li>'
            f'<li class="step" data-wait="{esc(self.project.get("id", ""))}"><span class="k"><i>2</i>{esc(w["flow_2_h"])}</span><span>{esc(w["flow_2_p"])}</span>'
            f'<label class="tight"><span class="sub">{esc(w["flow_2_label"])}</span><input type="date" value="{esc(self.project.get("deploy_day") or "")}"></label>'
            f'<span class="s" data-wait-out data-none="{esc(w["flow_2_none"])}" data-say="{esc(w["flow_2_say"])}" aria-live="polite">{esc(w["flow_2_none"])}</span></li>'
            f'<li class="step"><span class="k"><i>3</i>{esc(w["flow_3_h"])}</span><span>{esc(w["flow_3_p"].format(cost=cost) if cost else w["flow_3_p_nocost"])}</span>'
            f'<span class="s">{link(w["flow_3_b"], True)}</span></li>'
            f'<li class="step"><span class="k"><i>4</i>{esc(w["flow_4_h"])}</span><span>{esc(w["flow_4_p"])}</span>{flow_4}</li>')
        second = ([w["arch_second"], (compared.get("after") or {}).get("day", ""), "", "", w["arch_below"]] if compared
                  else [w["arch_second"], w["arch_todo"], "", "", ""])
        rows = [[w["arch_first"], day, scope, cost, w["arch_this"]], second]
        archive = ui.table(w["arch_h"], list(w["arch_cols"]), rows, self.new_id()) if self.s.toast else ""
        notes = self.b.compare()
        lede = next((x.text for x in notes if x.kind in ("note", "p")), "")
        shown = f'<div class="stack d2">{self.blocks(notes)}</div>' if compared else ""
        inner = (ui.opener("compare", w["compare_title"], "" if compared else _first_sentence(lede, self.lang)) + ui.howto(c["howto"], list(w["compare_howto"]))
                 + shown + f'<ol class="steps flow d2">{flow}</ol><div class="d2">{archive}</div>')
        return self.section("compare", inner, "method", w["nav_method"])

    def limits(self) -> list[Any]:
        out = []
        captions = self.w.get("limit_captions") or {}
        for b in self.b.limits():
            if b.kind == "list":
                b.items = [plain_limit(i, self.lang) for i in b.items]
                b.caption, b.lang = captions.get(b.caption, b.caption), None
            out.append(b)
        return out

    def part_method(self) -> str:
        c, w = self.c, self.w
        inner = (ui.opener("method", w["method_title"], "") + ui.howto(c["howto"], list(w["method_howto"]))
                 + ui.more(w["method_how"], self.blocks(self.b.method())) + ui.more(w["method_limits"], self.blocks(self.limits()))
                 + ui.more(w["method_files"], self.blocks(self.b.files())))
        return self.section("method", inner)

    def render(self) -> str:
        w = self.w
        steps = self.score["steps"]
        items = [{"id": "summary", "name": w["nav_summary"]}, {"id": "score", "name": w["nav_score"], "score": self.score["total"]}]
        items += [{"id": f"step-{i + 1}", "name": self.step_name(i), "no": i + 1, "score": steps[k]} for i, k in enumerate(STEP_KEYS)]
        items += [{"id": "advice", "name": w["nav_advice"]}, {"id": "compare", "name": w["nav_compare"]}, {"id": "method", "name": w["nav_method"]}]
        main = ('<main id="main">' + self.part_summary() + self.part_score() + self.part_read()
                + self.part_two_lines(2, "find", self.find) + self.part_two_lines(3, "cite", self.cite)
                + self.part_describe() + self.part_advice() + self.part_compare() + self.part_method() + "</main></div>")
        return ui.page(lang=self.lang, title=self.title, rail=self.rail(items), main=main)
