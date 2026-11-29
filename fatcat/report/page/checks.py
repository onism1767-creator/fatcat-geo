"""The 29 checks, shown the same way in both reports.

A map of marks, one per check, with the result of the chosen check shown right under it (the owner, 2026-11-28:
"这个黑色圆圈鼠标放上去才能看到，缺乏引导"), and one row per check that opens for the detail.
In Chinese the sentence comes first and the original wording sits under it ("看到了什么不能翻译，然后下面放原文吗").
"""
from __future__ import annotations

# The same file is in Web Lite (weblite/report/): keep the two the same
from . import score as sc
from .ui import CURSOR, esc
from .weblite_zh import translate
from .words import CHECKS, COMMON, FULL, GROUP_TITLES, WHAT

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def glyph(finding: dict) -> str:
    """Which of the five marks a check gets."""
    state = finding["state"]
    if state == "issue":
        return "crit" if finding["severity"] == "critical" else "review"
    return {"passed": "passed", "unable_to_test": "unable", "not_applicable": "na"}[state]


class Checks:
    def __init__(self, findings: list[dict], lang: str, *, top_id: str | None = None) -> None:
        self.findings, self.lang = findings, lang
        self.c, self.w, self.f = COMMON[lang], CHECKS[lang], FULL[lang]
        top = next((f for f in findings if top_id and f.get("finding_id") == top_id), None)
        first = top or next((f for f in findings if f["state"] != "passed"), None) or (findings[0] if findings else None)
        self.picked = first["rule_id"] if first else ""

    # ------------------------------------------------------------ words

    def t(self, text: str | None) -> str:
        if not text:
            return ""
        return translate(text) if self.lang == "zh" else text

    def state_text(self, f: dict) -> str:
        kind = glyph(f)
        if kind == "review":
            return self.f["state_review"].format(sev=self.f["sev_" + f["severity"]])
        return self.f["state_" + kind]

    def chip(self, f: dict) -> str:
        return f'<span class="chip"><i class="g g-{glyph(f)}"></i>{esc(self.state_text(f))}</span>'

    def seen(self, f: dict, ident: str = "") -> str:
        """What the check saw. Our own sentence is given in the report's language with the original under it;
        text quoted from the site (a tag, a header, an address) is shown once, as it is."""
        obs = f.get("observation") or ""
        attr = f' id="{ident}"' if ident else ""
        translated = translate(obs) if self.lang == "zh" else obs
        if translated != obs:
            return (f'<p>{esc(translated)}</p><div class="orig"><span class="sub">{esc(self.w["orig"])}</span>'
                    f'<code class="obs"{attr} lang="en">{esc(obs)}</code></div>')
        return f'<code class="obs"{attr} lang="en">{esc(obs)}</code>'

    def tally(self, items: list[dict]) -> str:
        w = self.w
        crit = sum(f["state"] == "issue" and f["severity"] == "critical" for f in items)
        review = sum(f["state"] == "issue" and f["severity"] != "critical" for f in items)
        unable = sum(f["state"] == "unable_to_test" for f in items)
        na = sum(f["state"] == "not_applicable" for f in items)
        if not (crit or review or unable or na):
            return w["tally_good"].format(n=len(items))
        parts = []
        if crit:
            parts.append(w["tally_crit" if crit == 1 else "tally_crit_n"].format(n=crit))
        if review:
            parts.append(w["tally_review"].format(n=review))
        if unable:
            parts.append(w["tally_unable"].format(n=unable))
        if na:
            parts.append(w["tally_na"].format(n=na))
        return ("，" if self.lang == "zh" else ", ").join(parts)

    # ------------------------------------------------------------ the map and the check opened under it

    def headline(self, f: dict) -> str:
        """What the check found, in one line: 问题：sitemap 没有找到 (the owner's order: the state, then the problem, then the detail)."""
        colon = self.c["colon"]
        label, value = self.t(f["label"]), self.t(f.get("value")).replace(" · ", "，" if self.lang == "zh" else ", ")
        head = self.w["h_" + {"issue": "issue", "passed": "passed", "unable_to_test": "unable", "not_applicable": "na"}[f["state"]]]
        if f["state"] == "issue":
            if self.lang != "zh":
                what = f"{label}{colon}{value}"
            elif value.startswith(("是", "否", "不")):
                what = f"{label}{colon}{value}"
            else:
                what = label + (" " if label[-1:].isascii() and label[-1:].isalnum() else "") + value
        elif f["state"] == "not_applicable":
            what = label
        else:
            what = label + self.c["paren"].format(text=value)
        return f'<p class="pc-what">{esc(head)}{esc(colon)}<b>{esc(what)}</b></p>'

    def strip(self, items: list[dict]) -> str:
        """One square per check, coloured by its result, with the counts."""
        order = ("passed", "review", "crit", "unable", "na")
        kinds = [glyph(f) for f in items]
        squares, legend, said = "", "", []
        for kind in order:
            n = kinds.count(kind)
            if not n:
                continue
            squares += f'<i class="{"" if kind == "passed" else kind}"></i>' * n
            name = self.f["leg_" + kind]
            text = f"{name} {n} 项" if self.lang == "zh" else f"{name}: {n}"
            said.append(text)
            legend += f'<span><i class="sw k-{"ink" if kind == "passed" else kind}"></i>{esc(text)}</span>'
        return (f'<div class="sumchart"><div class="strip" role="img" aria-label="{esc(self.c["sep"].join(said))}">{squares}</div>'
                f'<div class="legend">{legend}</div></div>')

    def _facts(self, f: dict) -> str:
        w = self.w
        pairs = [(w["seen"], self.seen(f))]
        if f["state"] == "issue":
            pairs += [(w["why"], esc(self.t(f.get("why")))), (w["fix"], esc(self.t(f.get("fix"))))]
        elif f["state"] == "unable_to_test":
            pairs += [(w["reason"], esc(self.t(f.get("meaning")))), (w["next_step"], esc(self.t(f.get("next_step"))))]
        return '<dl class="facts">' + "".join(f'<div class="tight"><dt>{esc(k)}</dt><dd>{v}</dd></div>' for k, v in pairs if v) + "</dl>"

    def map(self, *, more_key: str) -> str:
        """Every check as a named button, grouped by question, so nothing waits on the pointer.
        more_key: which sentence leads from the opened check to its row ("pick_full" or "pick_proof").
        """
        w, groups = self.w, ""
        for i, key in enumerate(sc.GROUPS):
            items = [f for f in self.findings if f["group"] == key]
            tiles, cards = "", ""
            for f in items:
                rid, kind = f["rule_id"], glyph(f)
                open_ = rid == self.picked
                tiles += (f'<button type="button" class="tile" data-pick="{rid.lower()}" data-kind="{kind}" aria-controls="pc-{rid.lower()}" '
                          f'aria-expanded="{"true" if open_ else "false"}"><i class="g g-{kind}" aria-hidden="true"></i><span>{esc(self.t(f["label"]))}'
                          f'<span class="visually-hidden">{esc(self.c["colon"] + self.state_text(f))}</span></span></button>')
                cards += (f'<div class="pickcard field plain" id="pc-{rid.lower()}" data-check="{rid.lower()}"{"" if open_ else " hidden"}>'
                          f'<div class="pc-top">{self.chip(f)}<span class="rid">{esc(rid)}</span></div>'
                          f'{self.headline(f)}{self._facts(f)}'
                          f'<p><a href="#row-{rid.lower()}">{esc(w[more_key])}</a></p></div>')
            groups += (f'<div class="checkgroup"><p class="q"><i>{i + 1}</i>{esc(GROUP_TITLES[self.lang][key])}<span class="tally">{esc(self.tally(items))}</span></p>'
                       f'<div class="tiles">{tiles}</div><div class="picked" aria-live="polite">{cards}</div></div>')
        kinds = {glyph(f) for f in self.findings} | {"passed"}
        legend = "".join(f'<span><i class="g g-{k}"></i>{esc(self.f["leg_" + k])}</span>'
                         for k in ("passed", "review", "crit", "unable", "na") if k in kinds)
        return (f'<figure class="d2 checkmap"><figcaption><b>{esc(w["map_h"])}</b><span class="hint">{CURSOR}{esc(w["map_hint"])}</span></figcaption>'
                f'<div class="legend">{legend}</div><div class="checkgroups">{groups}</div></figure>')

    # ------------------------------------------------------------ one row per check

    def source_lines(self, f: dict) -> str:
        """The lines of the page or of robots.txt around the one the check points at, as the service kept them."""
        lines = "".join(f'<span class="line{" hit" if line.get("hit") else ""}"><span class="ln">{esc(line["n"])}</span>{esc(line["text"])}</span>'
                        for line in f.get("snippet") or [])
        return f'<pre class="src" lang="en">{lines}</pre>' if lines else ""

    def firewall(self, f: dict) -> str:
        """What to look at next when a firewall stopped the check: the product's own setting, with its documentation."""
        fw = f.get("firewall") or {}
        if not fw.get("text"):
            return ""
        src = ""
        if fw.get("source"):
            before, _, after = self.w["fw_source"].partition("{doc}")
            doc = self.w["fw_doc"].format(product=fw.get("product", ""))
            src = (f' <span class="sub">{esc(before)}<a href="{esc(fw["source"])}" rel="noopener noreferrer">{esc(doc)}</a>'
                   f'{esc(after.format(date=fw.get("checked", "")))}</span>')
        return esc(self.t(fw["text"])) + src

    def row(self, f: dict, *, copy: str = "") -> str:
        w, rid = self.w, f["rule_id"]
        pairs: list[tuple[str, str]] = [(w["seen"], self.seen(f, f"obs-{rid}") + copy)]
        if f.get("snippet"):
            pairs.append((w["in_source"], self.source_lines(f)))
        if f.get("evidence_location"):
            pairs.append((w["where"], f'<span lang="en">{esc(f["evidence_location"])}</span>'))
        pairs.append((w["rule"], f'<span lang="en">{esc(rid)} {esc(f["name"])}, v{esc(f["rule_version"])}</span>'))
        if f["state"] == "issue":
            pairs += [(w["why"], esc(self.t(f.get("why")))), (w["fix"], esc(self.t(f.get("fix")))),
                      (w["verify"], esc(self.t(f.get("verify"))) + esc(w["verify_tail"])),
                      (w["source"], f'<span lang="en">{esc(f.get("source", ""))}</span>')]
        elif f["state"] == "unable_to_test":
            pairs += [(w["reason"], esc(self.t(f.get("meaning")))), (w["next_step"], esc(self.t(f.get("next_step")))),
                      (w["next_look"], self.firewall(f)), (w["code"], f'<span lang="en">{esc(f.get("error_code", ""))}</span>')]
        dl = "".join(f"<dt>{esc(k)}</dt><dd>{v}</dd>" for k, v in pairs if v)
        return (f'<details class="row" id="row-{rid.lower()}" data-kind="{glyph(f)}"><summary><span class="nm"><span class="rid">{esc(rid)}</span>'
                f'{esc(self.t(f["label"]))}</span><span>{esc(self.t(f["value"]))}</span>{self.chip(f)}</summary>'
                f'<div class="ev"><dl class="kv">{dl}</dl></div></details>')

    @staticmethod
    def order(items: list[dict]) -> list[dict]:
        def key(f: dict) -> tuple:
            if f["state"] == "issue":
                return (0, SEVERITY_ORDER[f["severity"]])
            return ({"unable_to_test": 1, "not_applicable": 2, "passed": 3}[f["state"]], 0)
        return sorted(items, key=key)

    def all_rows(self) -> str:
        """Every check, question by question, the ones that need a look first. Used inside the Full Toolkit report."""
        out = ""
        for i, key in enumerate(sc.GROUPS):
            items = self.order([f for f in self.findings if f["group"] == key])
            out += (f'<div class="stack"><h3>{i + 1}. {esc(GROUP_TITLES[self.lang][key])}</h3>'
                    f'<div class="rows">{"".join(self.row(f) for f in items)}</div></div>')
        return out

    # ------------------------------------------------------------ what was noted beside the checks

    def noted(self, items: list[dict], kind: str, ident: str, *, cells: dict[str, str] | None = None) -> str:
        """Notes (neutral facts) or signals (rules of thumb): what each one is, and what was seen this time.
        cells: ready HTML for the "seen" cell of a rule, in place of its text (Web Lite's test in the browser)."""
        w = self.w
        items = [x for x in items if x.get("state") != "pending"]
        if not items:
            return ""
        rows = ""
        for x in items:
            what = WHAT[self.lang].get(x.get("rule_id", ""), "")
            what_html = f'<span class="what">{esc(what)}</span>' if what else ""
            cell = (cells or {}).get(x.get("rule_id", "")) or esc(self.t(x["text"]))
            rows += (f'<tr><th scope="row">{esc(self.t(x["label"]))}{what_html}</th><td>{cell}</td></tr>')
        head = f'<th scope="col">{esc(w["col_noted"])}</th><th scope="col">{esc(w["col_saw"])}</th>'
        return (f'<figure class="d2"><figcaption><b id="{ident}">{esc(w[kind + "_h"].format(n=len(items)))}</b><span>{esc(w[kind + "_p"])}</span></figcaption>'
                f'<div class="table-wrapper" tabindex="0" role="region" aria-labelledby="{ident}"><table class="data noted">'
                f"<thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div></figure>")
