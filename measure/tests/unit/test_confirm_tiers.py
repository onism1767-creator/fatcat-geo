"""确认页三张档位卡片 + 自定义 + 预估按档位(S9.1;架构书附录 v0.4.27 第 3 节;用户定默认「中」)。
页面流用假仪器与桩执行器,零网络零数据库。"""

from fastapi.testclient import TestClient

from adapters.base import CapabilityRegistry, MethodNote, SurfaceAdapter, SurfaceMeta
from engine.judge import JudgeConfig, JudgeModel
from engine.models import Target
from engine.tiers import MentionMethod
from report.app import create_app
from report.jobs import MAX_UNSURE_JUDGED, DiagnosisJob
from tests.unit.test_report_page import REGISTRY, UI_FORBIDDEN, DummyAdapter, visible_text


class TwoModelAdapter(SurfaceAdapter):
    """两个型号:m_cheap 是消费端默认、m_top 是主力(最新一代同款)——三档挑出来的型号不一样,卡片才有区别。"""

    def meta(self) -> SurfaceMeta:
        return SurfaceMeta(display_name="S2", api_name="S2 API", provider="test_provider2", surface="s2",
                           models=["m_cheap", "m_top"], default_model="m_cheap",
                           consumer_default_model="m_cheap", main_model="m_top", models_checked="test",
                           capabilities=CapabilityRegistry(supports_citations=True, supports_search_disabled=True),
                           est_cost_per_call_usd={"m_cheap": 0.01, "m_top": 0.10})

    def ask(self, request):
        raise AssertionError("测试不应触发真实采样")

    def healthcheck(self) -> bool:
        return True


JUDGES = JudgeConfig(candidates=[JudgeModel(name="乙家", surface="s2", model="m_cheap", est_cost_per_call_usd=0.0004)])


def _client(judges: JudgeConfig = JUDGES) -> tuple[TestClient, list]:
    calls: list = []

    def stub_runner(*, job, adapters, dsn, evidence, replay):
        calls.append(job.job_id)

    app = create_app(call_stats=lambda brand=None: [], adapters={"s1": DummyAdapter(), "s2": TwoModelAdapter()},
                     dsn="postgresql://unused", evidence=REGISTRY, job_runner=stub_runner, judges=judges,
                     calibration=None)  # 页面测试不读本机的校准文件:「还没校准」的样子也要能测
    return TestClient(app), calls


def _confirm_url(client: TestClient, questions: str = "问题一?\n问题二?") -> str:
    resp = client.post("/jobs?lang=zh", data={"brand_name": "极光CRM", "aliases": "", "website": "aurora-crm.com",
                                             "category": "CRM", "questions": questions, "generate": ""},
                       follow_redirects=False)
    return resp.headers["location"]


def _job_of(client: TestClient, url: str) -> DiagnosisJob:
    return client.app.state.ctx.registry.get(url.split("/jobs/")[1].split("/")[0].split("?")[0])


def test_confirm_page_shows_three_tier_cards_with_medium_selected():
    client, _ = _client()
    html = client.get(_confirm_url(client)).text
    assert 'name="tier" value="low"' in html and 'name="tier" value="high"' in html
    assert 'name="tier" value="medium" checked' in html  # 默认「中」(用户定)
    assert "低档" in html and "中档" in html and "高档" in html
    # 卡片写每家按这一档测哪些型号(页面脚本只留勾上的那几家):低档每家一个消费端默认型号;
    # 中档 s2 两个(主力 + 默认)、s1 一个;高档全部
    def model(surface: str, name: str) -> str:
        return f'<span class="tier-model" data-surface="{surface}">{name}</span>'
    assert "测这些 AI 型号：" + model("s1", "S1 · m1") + model("s2", "S2 API · m_cheap") + "</li>" in html
    assert ("测这些 AI 型号：" + model("s1", "S1 · m1") + model("s2", "S2 API · m_top")
            + model("s2", "S2 API · m_cheap") + "</li>") in html
    assert "每道题原样问 5 次" in html and "每道题原样问 7 次" in html
    assert "按你的名字和别名精确匹配" in html  # 「提到你」怎么认,从配置来
    assert "自动校准还没有做" in html  # 准确率对比只写实测,没有就说没有
    # 测哪几家 AI 由用户自己勾(用户 2026-11-20 定):每家一个开关,一开始一家都不勾,自定义区的型号也一个都不勾
    assert 'class="ai-pick" value="s1"> S1' in html and 'class="ai-pick" value="s2"> S2' in html
    assert "测哪几家 AI。至少勾一家，这里只列出你填了 key 的。" in html
    # 勾了至少一家,档位和预估那一块才展开(用户 2026-11-20 定);那一块在开关行和提示的后面,收起由页面脚本做
    assert "先勾上要测的 AI，下面才会展开档位和预估。" in html
    assert html.index('class="ai-pick"') < html.index('id="est-pick-first"') < html.index('<div id="after-ai">')
    assert html.index('<div id="after-ai">') < html.index('name="tier"') < html.index('id="est-calls"')
    assert "getElementById('after-ai').hidden = picked.length === 0" in html
    assert 'name="targets_selected" value="s2::m_top" data-surface="s2">' in html
    assert html.count('name="targets_selected"') == 3 and "ai-pick\" value=\"s1\" checked" not in html
    assert not [line for line in html.splitlines() if 'name="targets_selected"' in line and "checked" in line]
    assert not [line for line in html.splitlines() if 'class="ai-pick"' in line and "checked" in line]
    # 次数默认 5、范围 3–10
    assert 'name="runs" step="1" min="3" max="10" value="5"' in html
    text = visible_text(html)
    assert not any(token in text for token in UI_FORBIDDEN), text[:300]
    en = client.get(_confirm_url(client).replace("lang=zh", "lang=en")).text
    assert "Medium" in en and "asked 5 times" in en and "AI models checked:" in en
    assert "Which AIs to test. Tick at least one." in en


def test_estimate_endpoint_returns_every_tier_and_flags_custom():
    client, _ = _client()
    url = _confirm_url(client)
    path = url.split("?")[0].rsplit("/", 1)[0]
    base = {"prompts_selected": ["0", "1"], "custom": ""}
    low = client.post(f"{path}/estimate", data={**base, "tier": "low", "runs": "3",
                                                "targets_selected": ["s1::m1", "s2::m_cheap"]}).json()
    assert low["calls"] == 2 * 3 * 2 and low["custom"] is False
    assert low["tiers"]["low"]["calls"] == 12 and low["tiers"]["medium"]["calls"] == 2 * 5 * 3
    assert low["tiers"]["high"]["calls"] == 2 * 7 * 3
    assert low["tiers"]["medium"]["cost_usd"] == round(10 * (0.005 + 0.10 + 0.01), 4)
    # 改了次数 → 自定义;只改型号也是自定义
    more = client.post(f"{path}/estimate", data={**base, "tier": "low", "runs": "4",
                                                 "targets_selected": ["s1::m1", "s2::m_cheap"]}).json()
    assert more["calls"] == 2 * 4 * 2 and more["custom"] is True
    swapped = client.post(f"{path}/estimate", data={**base, "tier": "low", "runs": "3",
                                                    "targets_selected": ["s1::m1", "s2::m_top"]}).json()
    assert swapped["custom"] is True
    # 只勾一家 AI 不算自定义(用户 2026-11-20 定:测哪几家自己勾);三张卡片的预估也只算勾上的这一家
    one_ai = client.post(f"{path}/estimate", data={**base, "tier": "low", "runs": "3",
                                                   "targets_selected": ["s1::m1"]}).json()
    assert one_ai["custom"] is False and one_ai["calls"] == 2 * 3 * 1
    assert {name: est["calls"] for name, est in one_ai["tiers"].items()} == {"low": 6, "medium": 10, "high": 14}
    two_models = client.post(f"{path}/estimate", data={**base, "tier": "medium", "runs": "5",
                                                       "targets_selected": ["s2::m_top", "s2::m_cheap"]}).json()
    assert two_models["custom"] is False and two_models["tiers"]["medium"]["calls"] == 2 * 5 * 2
    none = client.post(f"{path}/estimate", data={**base, "tier": "medium", "runs": "5"})
    assert none.status_code == 400 and none.json() == {"error": "FORM_NO_TARGET"}  # 一家都没勾:页面显示「先勾上」
    bad = client.post(f"{path}/estimate", data={**base, "tier": "low", "runs": "11", "targets_selected": ["s1::m1"]})
    assert bad.status_code == 400 and bad.json() == {"error": "FORM_RUNS_RANGE"}


def _estimate(client: TestClient, url: str) -> dict:
    path = url.split("?")[0].rsplit("/", 1)[0]
    form = {"prompts_selected": ["0", "1"], "custom": "", "tier": "low", "runs": "3",
            "targets_selected": ["s1::m1", "s2::m_cheap"]}
    return client.post(f"{path}/estimate", data=form).json()


def test_a_risky_name_is_explained_and_budgets_the_judge_on_the_medium_tier():
    """BR4:名字有风险才预留中档裁判的钱,写成「最多」;没风险的名字中档不多花。"""
    client, _ = _client()
    safe = _confirm_url(client)
    assert "光看字认不准" not in client.get(safe).text
    tiers = _estimate(client, safe)["tiers"]
    assert tiers["medium"]["judge_calls"] == 0 and tiers["high"]["judge_calls"] > 0 and not tiers["high"]["judge_upto"]

    resp = client.post("/jobs?lang=zh", data={"brand_name": "小米", "aliases": "", "website": "mi.com",
                                             "category": "手机", "questions": "问题一?\n问题二?", "generate": ""},
                       follow_redirects=False)
    risky = resp.headers["location"]
    assert "光看字认不准" in client.get(risky).text
    tiers = _estimate(client, risky)["tiers"]
    assert tiers["low"]["judge_calls"] == 0
    assert tiers["medium"]["judge_upto"] and 0 < tiers["medium"]["judge_calls"] <= MAX_UNSURE_JUDGED


def test_confirm_page_says_plainly_who_cannot_judge():
    """BR6(用户定):名单里一位裁判都用不上时(现有接口各自都能单独判,以后新接的没配裁判才会这样),
    开跑前直接说这几家无法进行 AI 判断、加哪家的 key 就能判;预估里没有裁判的钱。"""
    client, _ = _client(JudgeConfig(candidates=[
        JudgeModel(name="甲家", surface="not_loaded", model="m", est_cost_per_call_usd=1.0),
        JudgeModel(name="丙家", surface="gone", model="m", est_cost_per_call_usd=1.0)]))
    url = _confirm_url(client)
    text = visible_text(client.get(url).text)
    assert "S1 / S2 无法进行 AI 判断" in text and "再加一家 甲家 / 丙家 的 key 就能判" in text
    tiers = _estimate(client, url)["tiers"]
    assert tiers["high"]["judge_calls"] == 0 and tiers["high"]["judge_cost_usd"] == 0

    resp = client.post("/jobs?lang=zh", data={"brand_name": "小米", "aliases": "", "website": "mi.com",
                                             "category": "手机", "questions": "问题一?\n问题二?", "generate": ""},
                       follow_redirects=False)
    risky = visible_text(client.get(resp.headers["location"]).text)
    assert "光看字认不准" in risky and "中档和高档会请 AI 裁判" not in risky  # 没有裁判就别说会请人看

    client, _ = _client()
    resp = client.post("/jobs?lang=zh", data={"brand_name": "小米", "aliases": "", "website": "mi.com",
                                             "category": "手机", "questions": "问题一?\n问题二?", "generate": ""},
                       follow_redirects=False)
    assert "中档和高档会请 AI 裁判看一眼。" in visible_text(client.get(resp.headers["location"]).text)

    client, _ = _client()
    assert "无法进行 AI 判断" not in client.get(_confirm_url(client)).text


def test_the_estimate_breakdown_speaks_the_page_language():
    """真跑小米时看到:中文确认页的费用明细里混进一行英文「AI judge」——页面要预估时没带语言,服务端按默认英文写。"""
    client, _ = _client()
    url = _confirm_url(client)
    assert "/estimate?lang=zh" in client.get(url).text
    path = url.split("?")[0].rsplit("/", 1)[0]
    form = {"prompts_selected": ["0", "1"], "custom": "", "tier": "high", "runs": "7",
            "targets_selected": ["s1::m1", "s2::m_cheap"]}
    zh = client.post(f"{path}/estimate?lang=zh", data=form).json()["breakdown"]
    assert zh[-1]["display"].startswith("AI 裁判")


def test_estimate_prices_the_judge_each_target_would_really_get():
    """BR6:单价跟着这几个被测对象实际请到的裁判走,取最贵的;请到的是自家也算钱。"""
    client, _ = _client(JudgeConfig(candidates=[
        JudgeModel(name="乙家", surface="s2", model="m_cheap", est_cost_per_call_usd=0.0005),
    ]))
    tiers = _estimate(client, _confirm_url(client))["tiers"]
    assert tiers["high"]["judge_cost_usd"] == round(tiers["high"]["judge_calls"] * 0.0005, 4)


def test_confirm_freezes_the_tier_and_the_runner_reads_it():
    client, calls = _client()
    url = _confirm_url(client)
    resp = client.post(url, data={"prompts_selected": ["0", "1"], "custom": "", "tier": "low", "runs": "3",
                                  "targets_selected": ["s1::m1", "s2::m_cheap"]}, follow_redirects=False)
    assert resp.status_code == 303 and "error" not in resp.headers["location"]
    job = _job_of(client, resp.headers["location"])
    assert calls == [job.job_id]
    assert job.tier is not None and (job.tier.name, job.tier.runs_per_prompt, job.tier.custom) == ("low", 3, False)
    assert job.tier.mention_method is MentionMethod.RULES
    assert job.targets == [Target(surface="s1", model="m1"), Target(surface="s2", model="m_cheap")]
    assert job.policy().runs_per_prompt == 3  # 调度按档位跑
    restored = DiagnosisJob.from_snapshot(job.to_snapshot())
    assert restored.tier == job.tier and restored.fingerprint == job.fingerprint  # 档位进快照、进指纹
    assert "× 3 次" in client.get(f"/jobs/{job.job_id}?lang=zh").text  # 任务页写的是本单的次数


def test_custom_choice_keeps_the_base_tier_for_the_mention_method():
    client, _ = _client()
    url = _confirm_url(client)
    resp = client.post(url, data={"prompts_selected": ["0"], "custom": "", "tier": "high", "runs": "4",
                                  "targets_selected": ["s2::m_top"]}, follow_redirects=False)
    job = _job_of(client, resp.headers["location"])
    assert job.tier is not None and job.tier.custom is True and job.tier.name == "high"  # 起点档留着:认法跟它走
    assert job.tier.runs_per_prompt == 4 and job.targets == [Target(surface="s2", model="m_top")]


def test_tier_and_runs_are_validated_with_plain_errors():
    client, _ = _client()
    url = _confirm_url(client)
    base = {"prompts_selected": ["0"], "custom": "", "targets_selected": ["s1::m1"]}
    no_tier = client.post(url, data={**base, "runs": "3"}, follow_redirects=False)
    assert "error=FORM_BAD_TIER" in no_tier.headers["location"]
    too_many = client.post(url, data={**base, "tier": "low", "runs": "11"}, follow_redirects=False)
    assert "error=FORM_RUNS_RANGE" in too_many.headers["location"]
    page = visible_text(client.get(too_many.headers["location"]).text)
    assert "每题次数请填 3 到 10" in page
    not_int = client.post(url, data={**base, "tier": "low", "runs": "three"}, follow_redirects=False)
    assert "error=FORM_RUNS_RANGE" in not_int.headers["location"]
    for odd in ("nan", "inf", "1e400", "-0"):  # 费用上限收 nan 会让每条腿一次没问就「到上限」(第三轮审核 A12)
        bad = client.post(url, data={**base, "tier": "low", "runs": "3", "budget": odd}, follow_redirects=False)
        assert "error=FORM_BAD_BUDGET" in bad.headers["location"], odd


def test_fingerprint_changes_with_tier_runs():
    client, _ = _client()
    prints = []
    for runs in ("3", "4"):
        url = _confirm_url(client)
        resp = client.post(url, data={"prompts_selected": ["0"], "custom": "", "tier": "low", "runs": runs,
                                      "targets_selected": ["s1::m1"]}, follow_redirects=False)
        prints.append(_job_of(client, resp.headers["location"]).fingerprint)
    assert prints[0] != prints[1]  # 每题次数是口径的一部分,进指纹


def test_confirm_page_offers_spellings_and_ticked_ones_become_aliases():
    """S9.2b(用户定「甲」):确认页列 AI 查到的写法与网页里的次数,出现过的预勾、太短的不勾;勾上的进别名表、进指纹。"""
    from engine.spellings import SpellingCandidate

    client, _ = _client()
    url = _confirm_url(client)
    job = _job_of(client, url)
    job.spellings_suggested = [
        SpellingCandidate(text="Aurora CRM", reason="英文名加空格", pages_seen=5, pages_with=3, occurrences=7,
                          short=False),
        SpellingCandidate(text="JG", reason="拼音首字母", pages_seen=5, pages_with=2, occurrences=2, short=True),
        SpellingCandidate(text="Aurora", reason="只写前半截", pages_seen=5, pages_with=0, occurrences=0, short=False),
    ]
    html = client.get(url).text
    assert "AI 查到的你的常见写法" in html and "共 5 个网页" in html
    assert 'name="spellings_selected" value="0" checked' in html and "在 3 个网页里出现 7 次" in html
    assert 'name="spellings_selected" value="1" >' in html and "太短，容易把别家认成你" in html
    assert 'name="spellings_selected" value="2" >' in html and "查到的网页里没出现" in html
    base = {"prompts_selected": ["0"], "custom": "", "tier": "low", "runs": "3", "targets_selected": ["s1::m1"]}
    client.post(url, data={**base, "spellings_selected": ["0", "1"]}, follow_redirects=False)
    assert job.brand.aliases == ["Aurora CRM", "JG"] and job.fingerprint
    plain = _confirm_url(client)
    other = _job_of(client, plain)
    client.post(plain, data=base, follow_redirects=False)
    assert other.brand.aliases == [] and other.fingerprint != job.fingerprint  # 别名是口径的一部分


def test_tier_config_comments_name_the_detector_versions_actually_in_use():
    """tiers.yaml 头上写的判定器版本要和代码一致(第二轮审核 B12:模糊判定升 v2 后注释还写 v1)。"""
    import re
    from pathlib import Path

    from engine.detectors import brand_mention, brand_mention_fuzzy, brand_mention_judge

    text = (Path(__file__).resolve().parents[2] / "config" / "tiers.yaml").read_text(encoding="utf-8")
    written = {name: int(version) for name, version in re.findall(r"(brand_mention_\w+) v(\d+)", text)}
    assert written == {
        brand_mention.DETECTOR_NAME: brand_mention.DETECTOR_VERSION,
        brand_mention_fuzzy.DETECTOR_NAME: brand_mention_fuzzy.DETECTOR_VERSION,
        brand_mention_judge.DETECTOR_NAME: brand_mention_judge.DETECTOR_VERSION,
    }


class TickableVersionAdapter(TwoModelAdapter):
    """s2 多开一个开关的版本:是另一台仪器(自己的名字和估价),声明自己收在 s2 下面当一个可勾的选项。"""

    def meta(self) -> SurfaceMeta:
        return super().meta().model_copy(update={
            "surface": "s2_plus", "display_name": "S2 + 帖子", "api_name": "S2 API + 帖子",
            "est_cost_per_call_usd": {"m_cheap": 0.02, "m_top": 0.20},
            "variant_of": "s2", "variant_label": MethodNote(zh="也搜帖子(更贵)", en="Also search posts (costs more)"),
        })


def _client_with_option() -> TestClient:
    app = create_app(call_stats=lambda brand=None: [],
                     adapters={"s1": DummyAdapter(), "s2": TwoModelAdapter(), "s2_plus": TickableVersionAdapter()},
                     dsn="postgresql://unused", evidence=REGISTRY, job_runner=lambda **kw: None, judges=JUDGES,
                     calibration=None)
    return TestClient(app)


def test_a_tickable_version_sits_under_its_ai_as_an_option_not_as_another_ai():
    """用户 2026-11-20 定「多一个选项里可以打钩的选项」:声明了 variant_of 的仪器不在「测哪几家 AI」里单列,
    收在那一家下面当一个勾选框(默认不勾);它的型号照常列在自定义区,档位卡片里也有它(脚本只显示现在测的那台)。"""
    client = _client_with_option()
    url = _confirm_url(client)
    html = client.get(url).text
    assert html.count('class="ai-pick"') == 2 and 'class="ai-pick" value="s2_plus"' not in html
    assert '<input type="checkbox" class="ai-variant" data-base="s2" value="s2_plus"> 也搜帖子(更贵)</label>' in html
    assert 'class="ai-option" data-base="s2"' in html
    assert not [line for line in html.splitlines() if 'class="ai-variant"' in line and "checked" in line]
    assert 'name="targets_selected" value="s2_plus::m_top" data-surface="s2_plus">' in html
    assert '<span class="tier-model" data-surface="s2_plus">S2 API + 帖子 · m_top</span>' in html
    assert "Also search posts (costs more)" in client.get(url.replace("lang=zh", "lang=en")).text
    text = visible_text(html)
    assert not any(token in text for token in UI_FORBIDDEN), text[:300]


def test_picking_the_tickable_version_instead_of_the_plain_one_is_still_a_tier_not_custom():
    """勾上那个选项 = 测那一台、不测原来那台:型号仍是这一档给它挑的,不算自定义;预估按它自己的单价。"""
    client = _client_with_option()
    path = _confirm_url(client).split("?")[0].rsplit("/", 1)[0]
    base = {"prompts_selected": ["0", "1"], "custom": "", "tier": "medium", "runs": "5"}
    plain = client.post(f"{path}/estimate", data={**base, "targets_selected": ["s2::m_top", "s2::m_cheap"]}).json()
    plus = client.post(f"{path}/estimate",
                       data={**base, "targets_selected": ["s2_plus::m_top", "s2_plus::m_cheap"]}).json()
    assert plain["custom"] is False and plus["custom"] is False
    assert plain["cost_usd"] == round(10 * (0.10 + 0.01), 4) and plus["cost_usd"] == round(10 * (0.20 + 0.02), 4)
    assert [row["display"] for row in plus["breakdown"]] == ["S2 API + 帖子 · m_top", "S2 API + 帖子 · m_cheap"]
    assert plus["tiers"]["low"]["calls"] == 2 * 3 * 1 and plus["tiers"]["high"]["calls"] == 2 * 7 * 2
