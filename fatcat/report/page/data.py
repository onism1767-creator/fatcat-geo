"""The numbers the page draws, set out by AI company and kind of question, from what each step produced.

Nothing is judged or recomputed here: counts are added up across the models of one company (baseline 15.6:
"每家 AI 的比例按它在这一步的全部有效回答合并计算"), and the advice cards are the ones build.merge_advice makes.
"""
from __future__ import annotations

import re
from typing import Any

from fatcat.report.page import advice as A
from fatcat.report.page.cards import Card

AI_ORDER = (("anthropic", "Claude"), ("gemini", "Gemini"), ("xai", "Grok"), ("openai", "GPT"), ("perplexity", "Perplexity"))
INTENT_ORDER = ("category_discovery", "problem_solution", "comparison_alternative", "recommendation", "brand_fact")
STAGE_STEP = {"ACCESS": 1, "RETRIEVAL": 2, "CITATION": 3, "REPRESENTATION": 4}
META_STEP = {"read": 1, "find": 2, "cite": 3, "describe": 4}

# Clauses the user had removed from every card on 2026-11-28 ("这一点还没被证明，然后不要用网站权重猜，这两句话删掉").
# Reports made before the measurement tool's evidence table was rewritten carry them, some in older wording and with
# half-width punctuation, so the card titles are brought to today's style here.
CUT = (
    r"，这一点还没被证明", r"，不要用网站权重猜", r"[；，]这只是相关，不是证明", r"（还没被证明(有效)?）", r"，还没被证明",
    r"；哪些站算.*?(?=（实验卡）|$)", r"（[^（）]*第三方线[^（）]*）",
    r", but that is not proven", r"; do not guess from domain authority", r"[.;,] [Tt]his is a correlation, not proof",
    r"\s*\((still )?not proven\)", r"; which sites count comes from.*?(?=\(Experiment card\)|$)",
    r"\. To see which sites count,.*?\(the articles it cited that don't mention you\)",
    r"\s*\(each AI's third-party section[^()]*\)",
)
SWAP = (("——不是自己写一篇把自己排第一", "，不要自己写一篇把自己排第一"),
        (" — do not write your own list ranking yourself first", ", and do not write your own list ranking yourself first"))
# The card the user had reworded ("你的意思是FAQ页面?" "换成新写法"), and its older forms.
REWORD = {
    "为用户真正会问的问题写专门的页面、直接作答，可能让 AI 搜索时更容易找到你":
        "给用户常问的每个问题单独写一个页面，在页面开头直接回答它，可能让 AI 搜索时更容易找到你",
    "Write dedicated pages that answer the questions users ask. This may help AI search find you":
        "Write a separate page for each question users often ask, and answer the question at the top of that page. This may help AI search find you",
    "Write dedicated pages that directly answer the questions users actually ask; this may make AI search more likely to find you":
        "Write a separate page for each question users often ask, and answer the question at the top of that page. This may help AI search find you",
}
EXPERIMENT_TAILS = ("（实验卡）", "(Experiment card)")
# Older Chinese sentences were stored with half-width punctuation and corner quotes.
FULL_WIDTH = str.maketrans({",": "，", ";": "；", "(": "（", ")": "）", ":": "：", "「": "“", "」": "”"})


def short_long(label: str) -> tuple[str, str]:
    """'用户问这类产品有哪些好的时（品类发现）' -> ('品类发现', '用户问这类产品有哪些好的时')."""
    found = re.match(r"^(.*?)\s*[（(]([^（()）]*)[)）]\s*$", label)
    return (found[2].strip(), found[1].strip()) if found else (label, label)


def _add(total: list | None, pair: list | None) -> list | None:
    if pair is None:
        return total
    return [pair[0], pair[1]] if total is None else [total[0] + pair[0], total[1] + pair[1]]


class Measured:
    """The measurement, ready to draw. Empty when the report has no measurement."""

    def __init__(self, toast: dict[str, Any] | None, lang: str) -> None:
        self.ais: list[tuple[str, str, str]] = []
        self.find: list[dict] = []
        self.cite: list[dict] = []
        self.mention: list[dict] = []
        self.compares: dict[str, list[dict]] = {}
        self.tones: dict[str, list[dict]] = {}
        self.prompts: dict[str, list[str]] = {}
        self.cited: list[dict] = []
        self.direct_ok = False
        self.target_ai: dict[str, str] = {}
        self.labels: dict[str, tuple[str, str]] = {}
        self.supporters: dict[str, set] = {}
        self.sources: dict[str, list[str]] = {}
        if not toast or not toast.get("data"):
            return
        data, targets = toast["data"], toast.get("targets") or []
        self.target_ai = {f"{t['surface']}|{t['model']}": (t.get("provider") or t["surface"]) for t in targets}
        present = list(dict.fromkeys(self.target_ai.values()))
        order = [key for key, _s in AI_ORDER]
        present.sort(key=lambda k: order.index(k) if k in order else len(order))
        shorts = dict(AI_ORDER)
        self.ais = [(key, shorts.get(key, key), "、".join(t["name"] for t in targets if self.target_ai[f"{t['surface']}|{t['model']}"] == key))
                    for key in present]
        labels = (toast.get("text") or {}).get(lang, {}).get("intent_labels") or {}
        self.labels = {code: short_long(text) for code, text in labels.items()}
        for prompt in toast.get("prompts") or []:
            self.prompts.setdefault(prompt["intent"], []).append(prompt["text"])
        classes = sorted(data.get("classes") or [], key=lambda c: INTENT_ORDER.index(c["intent"]) if c["intent"] in INTENT_ORDER else 9)
        for cls in classes:
            code = cls["intent"]
            short, long = self.labels.get(code, (code, code))
            per: dict[str, dict] = {}
            compare: dict[str, dict] = {}
            tone: dict[str, list[int]] = {}
            for row in cls["rows"]:
                ai = self.target_ai.get(row["key"])
                if ai is None:
                    continue
                slot = per.setdefault(ai, {"not_searched": 0})
                for name in ("retrieval", "citation", "mention", "third_retrieval", "third_citation"):
                    slot[name] = _add(slot.get(name), row.get(name))
                slot["not_searched"] += row.get("not_searched") or 0
                if row.get("compare"):
                    entry = compare.setdefault(ai, {"you": None, "rivals": {}})
                    entry["you"] = _add(entry["you"], row["compare"]["you"])
                    for name, k, n, _relation in row["compare"]["rivals"]:
                        entry["rivals"][name] = _add(entry["rivals"].get(name), [k, n])
                if row.get("tone"):
                    tone[ai] = [a + b for a, b in zip(tone.get(ai, [0, 0, 0, 0]), row["tone"], strict=True)]
                for url, title, answers in row.get("cited_elsewhere") or []:
                    self.cited.append({"ai": ai, "kind": code, "url": url, "title": title, "answers": answers})

            def intent(lines: tuple[tuple[str, str], ...], per=per, code=code, short=short, long=long, cls=cls) -> dict:
                rows = []
                for key, short_ai, name in self.ais:
                    slot = per.get(key, {})
                    row = {"ai": key, "short": short_ai, "name": name, "not_searched": slot.get("not_searched", 0)}
                    for line, source in lines:
                        pair = slot.get(source)
                        row[line] = {"k": pair[0], "n": pair[1]} if pair and pair[1] else {"k": None, "n": None}
                    rows.append(row)
                return {"code": code, "short": short, "long": long, "questions": cls.get("n_prompts", 0), "rows": rows}

            self.find.append(intent((("own", "retrieval"), ("third", "third_retrieval"))))
            self.cite.append(intent((("own", "citation"), ("third", "third_citation"))))
            self.mention.append(intent((("own", "mention"),)))
            self.compares[code] = [{"ai": key, "you": tuple(e["you"]), "rivals": [{"name": n, "k": p[0], "n": p[1]} for n, p in e["rivals"].items()]}
                                   for key, e in compare.items() if e["you"]]
            self.tones[code] = [{"ai": key, "pos": v[0], "neu": v[1], "neg": v[2], "mixed": v[3]} for key, v in tone.items()]
        prompted = [ok for key, ok in data.get("prompted") or [] if key in self.target_ai]
        self.direct_ok = bool(prompted) and all(ok is True for ok in prompted)
        for ident, card in (data.get("cards") or {}).items():
            self.supporters[ident] = {(self.target_ai[key], code) for code, key in card.get("supporters", []) if key in self.target_ai}
            self.sources[ident] = (card.get("sources") or {}).get(lang) or []


# ---------------------------------------------------------------- the cards

# What the improve tool's change items are about, when the measurement gave the card no sentence of its own.
ITEM_TITLES = {
    "zh": {"jsonld_organization": "让页面标题、大标题和给机器看的信息说清这一页讲什么", "heading_suggestion": "让页面标题和大标题说清这一页讲什么",
           "jsonld_product": "给商品页面加一段给机器看的商品信息", "fact_block": "在商品页面写明价格和规格"},
    "en": {"jsonld_organization": "Make titles, headings and machine-readable data say what each page covers",
           "heading_suggestion": "Make page titles and headings say what each page covers",
           "jsonld_product": "Add machine-readable product information to product pages", "fact_block": "State prices and specifications on product pages"},
}


def clean_title(title: str, lang: str) -> tuple[str, bool]:
    experiment = False
    if lang == "zh":
        title = title.translate(FULL_WIDTH)
    for old, new in SWAP:
        title = title.replace(old, new)
    for cut in CUT:
        title = re.sub(cut, "", title)
    title = title.strip()
    for tail in EXPERIMENT_TAILS:
        if title.endswith(tail):
            title, experiment = title.removesuffix(tail).rstrip(), True
    for head in ("【实验卡】", "[Experiment card]"):
        if title.startswith(head):
            title, experiment = title.removeprefix(head).lstrip(), True
    return REWORD.get(title, title), experiment


def cards_of(merged: list[Any], measured: Measured, lang: str) -> list[Card]:
    out = []
    for c in merged:
        toast, ident = c.toast, c.evidence_id
        meta = A.CARDS.get(ident, {})
        if toast:
            title, tail = clean_title(toast["title"], lang)
            experiment = tail or bool(toast.get("needs_experiment"))
            step = STAGE_STEP.get(toast.get("stage"))
            level = toast.get("evidence_level")
        else:
            kinds = [item.get("kind") or item.get("item_id") for item in c.items]
            title = next((ITEM_TITLES[lang][k] for k in kinds if k in ITEM_TITLES[lang]), str(c.items[0].get("target") or ident))
            experiment = any(item.get("validation_state") == "假设" for item in c.items)
            step = META_STEP.get(meta.get("step", ""))
            if ident == "EVIDENCE_ACCESS_ROBOTS_V1":
                step = 1
            level = None
        if ident in A.TITLES[lang]:
            title = A.TITLES[lang][ident]
        out.append(Card(ident=ident, title=title, step=step, level=level, experiment=experiment,
                        pairs=measured.supporters.get(ident, set()), sources=measured.sources.get(ident, []), items=list(c.items)))
    return out
