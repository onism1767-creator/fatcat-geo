"""The scores of the two reports. One place, so the page, the baseline and the tests say the same thing.

Every score runs from 0 to 100 and falls in one of four bands. The band edges at 50 and 20 are the ones the
measurement tool already uses for a single rate (good from 50%, weak under 20%); 80 adds a top band.

Quick check (step 1, Read)
    Each of the 29 checks is worth 8, 4, 2 or 1 points: the points of the worst result that check can give
    (Critical, High, Medium, Low). A check that passes keeps its points. A check with an issue loses the points
    of the issue it has. A check that was not completed is left out.
    A question's score is the share of its points the page kept. The total is the average of the questions
    that have a score. An Important (Critical) issue holds its question and the total at 19 or below.
    When fewer than half of the checks were completed there is no score.

Full Toolkit
    Step 1 Read      the Quick check score of the page, when a Quick check is part of the report.
    Step 2 Find      for each AI that shows its search results: the average of two rates, "the search turned up
                     your site" and "the search turned up another page that mentions you". Then the average
                     over those AIs.
    Step 3 Cite      the same with the two citation rates.
    Step 4 Describe  for each AI: the rate at which it names you when the question does not. Then the average.
    Total            the average of the steps that have a score.
"""
from __future__ import annotations

BANDS = ((80, "strong"), (50, "good"), (20, "unstable"), (0, "weak"))
POINTS = {"critical": 8, "high": 4, "medium": 2, "low": 1}
CRITICAL_CAP = 19

# The worst result each check can give (baseline 9.2, 9.6, 9.8.4).
WORST = {
    "A01": "critical", "A02": "critical", "A03": "low", "A04": "high", "A05": "medium", "A06": "high",
    "A07": "critical", "A08": "critical",
    "I01": "medium", "I02": "medium", "I03": "critical", "I04": "high", "I05": "high", "I06": "medium",
    "I07": "high", "I08": "medium", "I09": "low", "I10": "medium", "I11": "low",
    "R01": "high", "R02": "medium", "R03": "low", "R04": "low", "R05": "medium", "R06": "low", "R07": "high",
    "R08": "medium",
    "C01": "medium", "C02": "high",
}
GROUPS = ("access", "indexability", "representation", "content")


def half_up(value: float) -> int:
    """Whole number, .5 goes up. The same rounding the measurement tool uses for every percentage it prints."""
    return int(value + 0.5)


def band(score: int | None) -> str:
    if score is None:
        return "none"
    return next(name for floor, name in BANDS if score >= floor)


def quick(findings: list[dict]) -> dict:
    """Score a Quick check from its 29 findings."""
    groups: dict[str, dict] = {}
    for key in GROUPS:
        rows = [f for f in findings if f["group"] == key]
        done = [f for f in rows if f["state"] in ("passed", "issue")]
        possible = sum(POINTS[WORST.get(f["rule_id"], "low")] for f in done)
        lost = sum(min(POINTS[f["severity"]], POINTS[WORST.get(f["rule_id"], "low")]) for f in done if f["state"] == "issue")
        critical = any(f["state"] == "issue" and f["severity"] == "critical" for f in done)
        raw = half_up(100 * (possible - lost) / possible) if possible else None
        score = min(raw, CRITICAL_CAP) if (critical and raw is not None) else raw
        groups[key] = {"score": score, "raw": raw, "possible": possible, "kept": possible - lost, "lost": lost,
                       "completed": len(done), "checks": len(rows), "capped": critical,
                       "issues": sum(f["state"] == "issue" for f in done)}
    completed = sum(g["completed"] for g in groups.values())
    scored = [g["score"] for g in groups.values() if g["score"] is not None]
    enough = completed * 2 >= len(findings) and bool(scored)
    total = half_up(sum(scored) / len(scored)) if enough else None
    capped = any(g["capped"] for g in groups.values())
    if total is not None and capped:
        total = min(total, CRITICAL_CAP)
    return {"total": total, "groups": groups, "completed": completed, "checks": len(findings), "capped": capped,
            "scored_groups": len(scored)}


def rate(k: int, n: int) -> float | None:
    return 100 * k / n if n else None


def mean(values: list[float]) -> float | None:
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def toolkit(ais: list[dict], read_score: int | None) -> dict:
    """Score the four steps of a Full Toolkit report.

    `ais`: one dict per AI with pooled counts over all its answers, each a (k, n) pair or None when the AI
    does not show that thing: find_own, find_third, cite_own, cite_third, and mention (the questions that do
    not name the brand).
    """
    per_ai = []
    for ai in ais:
        row = {"key": ai["key"]}
        for step, own, third in (("find", "find_own", "find_third"), ("cite", "cite_own", "cite_third")):
            pair = [rate(*ai[own]) if ai[own] else None, rate(*ai[third]) if ai[third] else None]
            row[step + "_own"], row[step + "_third"] = pair
            row[step] = mean(pair) if None not in pair else None  # one line unseen: this AI is left out of the step
        row["describe"] = rate(*ai["mention"]) if ai["mention"] else None
        per_ai.append(row)
    steps = {"read": read_score}
    for step in ("find", "cite", "describe"):
        value = mean([row[step] for row in per_ai])
        steps[step] = half_up(value) if value is not None else None
    scored = [v for v in steps.values() if v is not None]
    return {"total": half_up(sum(scored) / len(scored)) if scored else None, "steps": steps, "per_ai": per_ai,
            "scored_steps": len(scored)}
