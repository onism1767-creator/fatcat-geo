"""L4 页面测试,含 12.2「报告口径测试」的可执行化:

渲染输出不得匹配总分模式;每条指标携带 N 与 stop_reasons;
每条建议携带 evidence id;C 级以下带「建议实验验证」。
页面流用假 surface 与桩执行器,零网络零数据库。
"""

import re
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from adapters.base import BillingNote, CapabilityRegistry, MethodNote, SurfaceAdapter, SurfaceMeta
from diagnosis.citation_diag import VerificationSummary, diagnose_citation
from diagnosis.diagnose import access_finding, diagnose_class, diagnose_surface
from diagnosis.findings import Stage
from diagnosis.generative_retrieval import diagnose_generative_retrieval
from diagnosis.recommender import load_evidence_registry
from diagnosis.representation_diag import compare_mentions, diagnose_representation, sentiment_tally
from diagnosis.retrieval_dependency import diagnose_retrieval_dependency
from diagnosis.retrieval_diag import retrieval_not_observable
from diagnosis.verdict import SurfaceVerdict
from engine.aggregate import ClassSurfaceMetric, NameSpelling
from engine.drafting import PromptCandidate
from engine.metrics import account_outcomes, rate
from engine.models import (
    AnswerQuote,
    BrandSpec,
    Outcome,
    Prompt,
    PromptIntent,
    PromptOrigin,
    SearchMode,
    Sentiment,
    StopReason,
    Target,
)
from engine.scheduler import StopDetail
from engine.tiers import MentionMethod, ModelSwap, TierChoice
from report.app import create_app
from report.estimate import PREP_SECONDS as PREP  # 提问前的准备也算进预估(第二轮审核 B14)
from report.jobs import ClassReport, DiagnosisJob, JobState, SamplingNote, SurfaceQuotes

REGISTRY = load_evidence_registry()
LOW = TierChoice(name="low", runs_per_prompt=3, mention_method=MentionMethod.RULES, custom=False)  # 夹具用的档位(S9.1)


class DummyAdapter(SurfaceAdapter):
    def meta(self) -> SurfaceMeta:
        return SurfaceMeta(display_name="S1", api_name="S1", provider="test_provider", surface="s1", models=["m1"],
                           default_model="m1",
                           consumer_default_model="m1", main_model="m1", models_checked="test",
                           capabilities=CapabilityRegistry(supports_citations=True),
                           est_cost_per_call_usd={"m1": 0.005})

    def ask(self, request):
        raise AssertionError("测试不应触发真实采样")

    def healthcheck(self) -> bool:
        return True


def make_metric(k: int, n: int) -> ClassSurfaceMetric:
    return ClassSurfaceMetric(
        intent=PromptIntent.CATEGORY_DISCOVERY, provider="test_provider", surface="s1", model="m1",
        metric_label="test", k_hits=k,
        rate=rate(k, n),
        accounting=account_outcomes([Outcome.SUCCESS] * n),
        stop_reasons=[StopReason.COMPLETED],
        per_prompt=[rate(k, n)],
        prompt_coverage=rate(1 if k else 0, 1),
    )


def finished_job() -> DiagnosisJob:
    brand = BrandSpec(name="极光CRM", domains=["aurora-crm.com"])
    prompt = Prompt(text="中小团队用什么 CRM 好?", intent=PromptIntent.CATEGORY_DISCOVERY,
                    origin=PromptOrigin.USER, locale="zh-CN")
    access = access_finding(None)
    # v0.4.11 分家:两家 surface 各自分诊——s1 不暴露检索链路(检索不可观测),s2 自带生成端链路
    blind_block = diagnose_surface(
        provider="test_provider", surface="s1", model="m1",
        access=access,
        retrieval=retrieval_not_observable(),
        citation=diagnose_citation(
            make_metric(0, 30),
            [("竞品甲", rate(20, 30))],
            verification=VerificationSummary(
                attempted=2, verified_match=0, content_mismatch=1,
                fetch_blocked=1, unparsed=0, unreachable=0,
            ),
        ),
        # 提及 12/30 = 40%:黄灯(夹具要有 🟡;20/30 会成绿灯)
        representation=diagnose_representation(
            PromptIntent.CATEGORY_DISCOVERY, make_metric(12, 30), {Sentiment.POSITIVE: 5}
        ),
        intent=PromptIntent.CATEGORY_DISCOVERY, registry=REGISTRY,
        # 开卷 20/30 vs 闭卷 2/30:相差 60 个百分点且闭卷不足开卷一半 → HIGH
        retrieval_dependency=diagnose_retrieval_dependency(
            make_metric(20, 30), make_metric(2, 30)
        ),
        # S7:和竞品比谁被提得多——甲 20/30 比你(12/30)多 ≥ 20 个百分点;乙 10/30 和你差不多
        mention_compare=compare_mentions("极光CRM", make_metric(12, 30),
                                         [("竞品甲", rate(20, 30)), ("竞品乙", rate(10, 30))]),
        # S8.1:提到你的 18 句话里正面 1、中性 9、负面 8(混合 0 不写)
        sentiment=sentiment_tally({Sentiment.POSITIVE: 1, Sentiment.NEUTRAL: 9, Sentiment.NEGATIVE: 8}),
    )
    generative_block = diagnose_surface(
        provider="test_provider", surface="s2", model="m2",
        access=access,
        # 生成端链路作为该家自己的 RETRIEVAL:在场 0/30 → FAIL
        retrieval=diagnose_generative_retrieval(
            make_metric(0, 30), [], rate(1, 30), rate(0, 30), rate(25, 30),
        ),
        citation=diagnose_citation(make_metric(0, 30), [], verification=None),
        representation=diagnose_representation(PromptIntent.CATEGORY_DISCOVERY, make_metric(20, 30), {}),
        intent=PromptIntent.CATEGORY_DISCOVERY, registry=REGISTRY,
    )
    diagnosis = diagnose_class(PromptIntent.CATEGORY_DISCOVERY, access=access, surfaces=[blind_block, generative_block])
    job = DiagnosisJob(brand=brand, website="https://aurora-crm.com", category="CRM",
                       locale="zh-CN", candidates=[], competitors_suggested=[])
    job.freeze(prompts=[prompt], competitors=[], targets=[Target(surface="s1", model="m1")], budget_usd=1.0, tier=LOW)
    job.state = JobState.DONE
    job.phase = "phase_done"
    job.finished_at = datetime(2026, 8, 24, tzinfo=UTC)
    job.sampling = SamplingNote(  # S8.2:采样说明(实际发生的数字)
        n_prompts=1, n_targets=2, tier=LOW, n_runs=6, n_valid=5, n_offline_runs=3, n_cached=0, cache_hours=12,
        fresh=False,
        started_at=datetime(2026, 8, 24, 1, 0, tzinfo=UTC), finished_at=datetime(2026, 8, 24, 1, 30, tzinfo=UTC),
        targets=[Target(surface="s1", model="m1"), Target(surface="s2", model="m2")],
        domains_confirmed=1, domains_unconfirmed=2, domains_at=datetime(2026, 8, 24, tzinfo=UTC),
        method_version="0.4.26", judge_targets=[],
    )
    quotes = [SurfaceQuotes(surface="s1", model="m1", quotes=[  # S7:AI 原话只进证据区;外来文字含标签,须转义
        AnswerQuote(prompt_id="p", prompt_no=1, run_index=1, run_id="r1", mentioned=True,
                    sentence="极光CRM 适合中小团队 <script>alert(1)</script>"),
        AnswerQuote(prompt_id="p", prompt_no=1, run_index=2, run_id="r2", mentioned=False),
        AnswerQuote(prompt_id="p", prompt_no=1, run_index=3, run_id="r3", mentioned=None),
    ])]
    job.class_reports = [ClassReport(intent=PromptIntent.CATEGORY_DISCOVERY, prompt_texts=[prompt.text],
                                     diagnosis=diagnosis, quotes=quotes)]
    job.stop_details = [  # S10.2:s2 这条腿失败太多提前停了;s1 问完了
        StopDetail(surface="s2", model="m2", search_mode=SearchMode.DEFAULT,
                   stop_reason=StopReason.FAILURE_RATE_EXCEEDED,
                   n_attempts=12, n_valid=7, failure_counts={"AI_PROVIDER_RATE_LIMITED": 3, "AI_RESPONSE_INVALID": 2},
                   last_failure_message="429 Too Many Requests"),
        StopDetail(surface="s1", model="m1", search_mode=SearchMode.DEFAULT, stop_reason=StopReason.COMPLETED,
                   n_attempts=30, n_valid=30, failure_counts={}, last_failure_message=None),
    ]
    job.spellings = [  # S9.2b:AI 回答里的写法与次数(auroracrms 没登记,下次可加进别名)
        NameSpelling(text="极光CRM", count=12, registered=True),
        NameSpelling(text="auroracrms", count=3, registered=False),
    ]
    job.surface_verdicts = [  # 每家 AI 一句话(v0.4.14):s2 缺「直接问起」场景,句尾说明
        SurfaceVerdict(surface="s1", model="m1", code="verdict.only_when_named", missing=[]),
        SurfaceVerdict(surface="s2", model="m2", code="verdict.known_sometimes_site_rare",
                       missing=["verdict.missing.probe"]),
    ]
    return job


@pytest.fixture()
def client_and_job():
    calls = []

    def stub_runner(*, job, adapters, dsn, evidence, replay):
        calls.append(job.job_id)
        job.state = JobState.DONE
        job.phase = "phase_done"

    app = create_app(call_stats=lambda brand=None: [], adapters={"s1": DummyAdapter()}, dsn="postgresql://unused",
                     evidence=REGISTRY, job_runner=stub_runner)
    job = finished_job()
    app.state.ctx.registry.add(job)
    return TestClient(app), job, calls


# ── 12.2 报告口径测试 ─────────────────────────────────────────────────


def test_report_contains_no_score_patterns(client_and_job):
    client, job, _ = client_and_job
    html = client.get(f"/jobs/{job.job_id}/report?lang=zh").text
    assert not re.search(r"总分|得分|score\s*[::]", html, re.IGNORECASE)
    assert not re.search(r"\d+\s*/\s*100", html)


def test_report_metrics_carry_caliber(client_and_job):
    client, job, _ = client_and_job
    html = client.get(f"/jobs/{job.job_id}/report?lang=zh").text
    assert "N_valid" in html and "stop_reasons" in html
    assert "题数=1" in html and "/30 = " in html  # 计数 + 比例,不出区间(v0.4.26 S2)
    assert "操作阈值（v1 初始值，未经校准）" in html  # 阈值口径自报,且标明未校准
    assert "最强瓶颈信号在" in html and "失败最可能" not in html  # 定位措辞去因果
    assert job.fingerprint in html  # 任务快照指纹


def test_report_recommendations_carry_evidence_ids(client_and_job):
    client, job, _ = client_and_job
    html = client.get(f"/jobs/{job.job_id}/report?lang=zh").text
    assert "EVIDENCE_STRUCT_V1" in html  # RETRIEVAL FAIL → 结构信号建议(B 级)
    # GEO 方法一律实验卡:猜想 / 依据 / 怎么验证(硬边界 9,2026-10-28 落地)。比整行原文:单查「依据」两个字恒为真,
    # 「检测依据与方法」标题里就有(第二轮审核 B18)
    from report.i18n import LEVEL_LABELS, MESSAGES

    zh = MESSAGES["zh"]
    struct = next(e for e in REGISTRY if e.id == "EVIDENCE_STRUCT_V1")
    assert f'[{zh["kind_geo_method"]}]' in html
    level = LEVEL_LABELS["zh"][struct.evidence_level]
    assert f'{zh["card_basis"]}{zh["colon"]}{level}{zh["card_sources_below"]}' in html
    assert zh["card_disclaimer"] in html
    assert "证据等级" in html


USER_VIEW_FORBIDDEN = (  # v0.4.14 强制词典:主视图可见正文不得出现引擎内部语言(技术词只在「检测依据与方法」)
    "NOT_OBSERVABLE", "N_valid", "stop_reasons", "Jeffreys", "冻结题目集", "候选在场", "入场",
    "操作阈值", "EVIDENCE_", "surface=", "资格门", "瓶颈", "探针", "口径",
    "语义对齐", "语义覆盖", "检索阶段", "生成阶段", "检索层", "候选",  # 研究主张原句只在「为什么这么建议」与审计区
)


def user_view_of(html: str) -> str:
    """用户视图的可见正文 = 「检测依据与方法」之前,去掉样式块与折叠块,再剥掉标签。"""
    head = html.split('id="methods"')[0]
    head = re.sub(r"<style.*?</style>", "", head, flags=re.S)
    head = re.sub(r"<details.*?</details>", "", head, flags=re.S)
    return re.sub(r"<[^>]+>", " ", head)


def test_user_view_leads_with_plain_language(client_and_job):
    """v0.4.14:用户视图在前,全是人话——官网抓取一句、每家 AI 一句话(用显示名)、
    红绿灯状态、去重后的建议(标支持数);技术记录折叠在最后。"""
    client, job, _ = client_and_job
    html = client.get(f"/jobs/{job.job_id}/report?lang=zh").text
    assert "这次测量告诉了我们什么" in html and html.index("这次测量告诉了我们什么") < html.index('id="methods"')
    # 每个型号一句结论,S8.7 起在证据区
    assert "用户主动问起时 S1 · m1 能介绍你，但用户不提你时 S1 · m1 几乎不会想到你" in html
    assert "用户直接问起你时的表现本次没测" in html  # 缺项句尾说明
    view = user_view_of(html)
    # 各 AI 一句话(写法 1,用户定 2026-10-14):每个型号的百分比,不用灯、不用 emoji
    assert "S1：用户不提你时，m1 在 40% 的回答里提到你（30 次里 12 次）；用户直接问起时，本次没测直接问起的题。" in view
    assert "第二步 · 搜索（AI 搜索时有没有找到你的官网）" in view  # 四步各一张卡
    assert "1 个型号里：1 个看不到" in view  # 型号数数,用词不用灯
    assert "第四步 · 描述" in view and "1 个型号里：1 个不够稳定" in view
    assert "总的来说" in view and "也不打分" not in view  # 只为解释这段话自己的那句,2026-11-28 删了
    assert "这次测了 2 家 AI 的 2 个型号，一共 1 道题，每题问 3 次" in view
    assert "你的官网在本次所有回答里一次都没被当参考" in view  # 最高的一格也是 0 次:直说,不写「最高 0 次」
    assert "第一步 · 读取（爬虫能不能进你的网站）" in view  # 夹具没测官网抓取,只有标题与说明
    assert "🔴 较弱" in html and "🟡 不够稳定" in html  # 红绿灯 + 定性词(夹具无 PASS 项)
    assert "有 1 处测量结果支持这条建议" in html  # s1 卡在引用、s2 卡在检索,各自的建议互不重合
    assert html.count('class="rec"') == 5  # s1 引用三条 + s2 搜到两条(第三方内容那条 S6 起归第三方线,D9)
    assert "用户问这类产品有哪些好的时（品类发现）" in html  # 题型人话
    assert "搜索（AI 搜索时有没有找到你的官网）" in html  # 正式用词(口语解释),用户定 2026-10-13;步骤名 2026-11-29 统一成读取、搜索、引用、描述
    assert "本次 30 次回答里，0 次（0%）AI 搜到了你的官网" in html  # 计数在前、百分比跟在后面(用户定 S8)
    assert "让 AI 搜索时更容易找到你" in html  # 建议用人话版(注册表 plain)
    assert "建议先试" not in html  # 各 AI 详情不再重复列建议:「建议先做的事」已去重并标支持来源
    assert "研究主张原句" in html and "提高语义覆盖" in html  # 原句仍在「为什么这么建议」里
    assert "做完之后怎么检查效果" in html and "这一格有没有从 🔴 变成 🟡 或 🟢" in html  # v0.4.17 两列


USER_VIEW_FORBIDDEN_EN = (  # 英文主视图同样不得出现引擎内部语言(D16:人话规则两种语言都守;S8.6)
    "NOT_OBSERVABLE", "N_valid", "stop_reasons", "Jeffreys", "EVIDENCE_", "surface=", "bootstrap",
    "confidence interval",
)


def test_default_language_is_english_and_its_user_view_has_no_jargon(client_and_job):
    """界面默认英文(产品文档 D16,用户定;S8.6):不带 lang 就是英文;英文主视图与首页 / 任务页同样不出引擎内部语言。"""
    client, job, _ = client_and_job
    html = client.get(f"/jobs/{job.job_id}/report").text  # 不带 lang = 默认英文
    assert "AI Visibility Report" in html and 'lang="en"' in html and "AI 可见度报告" not in html
    user_view = user_view_of(html)
    for token in USER_VIEW_FORBIDDEN_EN:
        assert token not in user_view, token
    assert not re.search(r"\b(PASS|WEAK|FAIL)\b", user_view)
    for page in (client.get("/").text, client.get(f"/jobs/{job.job_id}").text):
        text = visible_text(page)
        for token in ("surface", "RUNNING", "DONE", "CONFIRMED", "INTERRUPTED", "fingerprint"):
            assert token not in text, token
    assert "品牌名" not in client.get("/").text and "Brand name" in client.get("/").text
    assert 'lang="zh"' in client.get(f"/jobs/{job.job_id}/report?lang=zh").text


def test_user_view_has_no_engine_jargon(client_and_job):
    client, job, _ = client_and_job
    html = client.get(f"/jobs/{job.job_id}/report?lang=zh").text
    user_view = user_view_of(html)
    for token in USER_VIEW_FORBIDDEN:
        assert token not in user_view, token
    assert not re.search(r"(PASS|WEAK|FAIL)", user_view)  # 状态只以红绿灯 + 定性词出现
    assert "N_valid" in html and "EVIDENCE_" in html  # 技术记录仍完整保留在折叠区


UI_FORBIDDEN = (  # v0.4.15:首页 / 确认页 / 任务页同样不得出现引擎内部语言
    "surface", "口径", "序贯", "指纹", "熔断", "探针", "变体", "闭卷", "开卷", "语境", "采样",
    "ACCESS 审计", "RUNNING", "DONE", "CONFIRMED", "INTERRUPTED",
)


def visible_text(html: str) -> str:
    body = html.split("<main", 1)[1]
    body = re.sub(r"<script.*?</script>", "", body, flags=re.S)
    body = re.sub(r"<details.*?</details>", "", body, flags=re.S)
    return re.sub(r"<[^>]+>", " ", body)


def test_interactive_pages_use_plain_language(client_and_job):
    """用户明令(2026-09-09):所有面向用户的页面只用简单中文,技术词只进折叠区。"""
    client, job, _ = client_and_job
    resp = client.post("/jobs?lang=zh", data={
        "brand_name": "极光CRM", "aliases": "", "website": "aurora-crm.com", "category": "CRM",
        "questions": "问题一?", "generate": "",
    }, follow_redirects=False)
    pages = [client.get("/?lang=zh").text, client.get(resp.headers["location"]).text,
             client.get(f"/jobs/{job.job_id}?lang=zh").text]
    for html in pages:
        text = visible_text(html)
        for token in UI_FORBIDDEN:
            assert token not in text, (token, text[:200])
    assert "S1" in pages[1]  # 确认页用 AI 产品名,不用内部名
    assert "完成" in visible_text(pages[2]) and "DONE" not in visible_text(pages[2])


def test_confirm_validation_errors_are_plain_codes_not_free_text(client_and_job):
    """确认页校验不过:跳回确认页,按错误码用人话说明(文案在 i18n,不带技术词);
    地址栏里的错误码只认 err_ 开头的已知码,别的一律不显示(不回显任意文字)。"""
    client, _, _ = client_and_job
    resp = client.post("/jobs?lang=zh", data={"brand_name": "极光CRM", "aliases": "", "website": "aurora-crm.com",
                                      "category": "CRM", "questions": "问题一?", "generate": ""},
                       follow_redirects=False)
    confirm_url = resp.headers["location"]
    job_path = confirm_url.split("?")[0].rsplit("/", 1)[0]
    back = client.post(f"{job_path}/confirm?lang=zh", data={"targets_selected": ["s1::m1"]}, follow_redirects=False)
    assert "error=FORM_PROMPTS_COUNT" in back.headers["location"]
    page = visible_text(client.get(back.headers["location"]).text)
    assert "要测的题请选 1 到 40 道" in page and not any(token in page for token in UI_FORBIDDEN)
    forged = visible_text(client.get(f"{job_path}/confirm?lang=zh&error=job_stalled").text)
    assert "卡住" not in forged


def test_job_page_shows_remaining_time_from_actual_pace(client_and_job):
    """v0.4.17:运行中的任务页按实际速度算剩余时间(已用时 ÷ 这次新问的次数 × 未完成)。
    续跑 / 缓存复用的旧样本不算进速度(第三轮审核 A15:原来复用 250 条后写「还需 0.1 分钟」)。"""
    from datetime import UTC, datetime, timedelta

    client, job, _ = client_and_job
    job.state = JobState.RUNNING
    job.phase = "phase_sampling"
    job.run_started_at = job.sampling_started_at = datetime.now(UTC) - timedelta(minutes=10)
    job.total_runs, job.completed_runs = 16, 4
    html = client.get(f"/jobs/{job.job_id}?lang=zh").text
    assert "预计还需约 30." in html  # 10 分钟完成 4/16 → 还需 30 分钟
    job.total_runs, job.sampling_base_runs, job.completed_runs = 300, 250, 260  # 开场复用 250 条,这次新问了 10 条
    assert "预计还需约 40." in client.get(f"/jobs/{job.job_id}?lang=zh").text  # 10 分钟 10 条 → 剩 40 条 40 分钟
    job.sampling_base_runs, job.completed_runs = 0, 0
    assert "第一批结果回来以后" in client.get(f"/jobs/{job.job_id}?lang=zh").text
    job.state, job.phase = JobState.DONE, "phase_done"


def test_manual_question_naming_the_brand_is_a_brand_question():
    """用户手填的问题:点了品牌名 / 别名 → 「直接询问品牌」;没点 → 「没有点名品牌」。
    点名的问题提及率天然接近 100%,归错场景会把「AI 会主动推荐你」的结论虚高(2026-09-21 真实页面暴露)。"""
    from engine.drafting import manual_intent
    from engine.models import PromptIntent

    brand = BrandSpec(name="始祖鸟", aliases=["Arc'teryx"], domains=["arcteryx.com"])
    assert manual_intent("始祖鸟的整体口碑和做工质量怎么样？", brand, "zh-CN") is PromptIntent.BRAND_FACT
    assert manual_intent("is ARC'TERYX worth the price?", brand, "en-US") is PromptIntent.BRAND_FACT  # 别名,不分大小写
    assert manual_intent("预算有限但想一步到位，哪些更值得先买？", brand, "zh-CN") is PromptIntent.CATEGORY_DISCOVERY


def test_preselect_candidates_checks_everything_by_default():
    """产品文档 15.2:默认全测(24 道);不想测的由用户自己去掉,预估实时更新。"""
    from engine.models import PromptIntent, PromptOrigin
    from report.forms import preselect_candidates

    drafted = [PromptCandidate(origin=PromptOrigin.ASSISTED, intent=PromptIntent.CATEGORY_DISCOVERY, text="a"),
               PromptCandidate(origin=PromptOrigin.USER, intent=PromptIntent.BRAND_FACT, text="c")]
    assert preselect_candidates(drafted) == [0, 1]
    assert preselect_candidates([]) == []


def test_report_shows_competitor_mentions_with_percentages_and_rings_and_quotes_only_in_the_fold(client_and_job):
    """S7(用户定):竞品提及对比放主视图,计数 + 百分比 + 每名一环,差 ≥ 20 个百分点才说多 / 少;
    AI 原话只进折叠的证据区、正文只给一句指引;原话里的标签要转义。"""
    client, job, _ = client_and_job
    html = client.get(f"/jobs/{job.job_id}/report?lang=zh").text
    view = user_view_of(html)
    assert "竞品提及对比（AI 回答里提到谁更多）" in view and "差 20 个百分点以上才说多或少" in view
    assert "12/30" in view and "40%" in view  # 你
    assert "竞品甲" in view and "20/30" in view and "67%" in view and "比你多" in view
    assert "竞品乙" in view and "10/30" in view and "33%" in view and "和你差不多" in view
    assert html.count('class="ring"') == 3  # 你 + 两个竞品,各一个环,不是一张饼
    assert "AI 的原话在页尾" in view
    assert "极光CRM 适合中小团队" in html and "极光CRM 适合中小团队" not in view  # 原话只在折叠区
    assert "<script>alert(1)</script>" not in html and "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "第 2 次：" in html and "这次没提到你" in html and "这次没有有效回答" in html
    assert f'href="/jobs/{job.job_id}/responses/r1?lang=zh"' in html  # 每条原话链到单条回答页(S8.3)
    en = client.get(f"/jobs/{job.job_id}/report?lang=en").text
    assert "Competitor mentions (who the AI brings up more often)" in en and "more than you" in en


def test_report_names_ai_as_api_and_model_and_shows_sentiment_tally_with_pie(client_and_job):
    """S8.1(用户定 2026-10-14):AI 名字「接口 · 型号」+ 顶部一句「接口回答 ≠ 产品界面」;
    「AI 怎么评价你」= 提到你的 N 句话里正面 / 中性 / 负面各几句(百分比)+ 一张饼(四类互斥);计数句后面跟百分比。"""
    client, job, _ = client_and_job
    html = client.get(f"/jobs/{job.job_id}/report?lang=zh").text
    view = user_view_of(html)
    assert "AI 的名字写成“接口 · 型号”" in view and "S1 · m1" in view
    assert "回答提及（AI 怎么评价你）" in view
    assert "提到你的 18 句话里：正面 1（6%）、中性 9（50%）、负面 8（44%）" in view  # 混合 0 不写
    assert html.count('class="pie"') == 1  # 只有 s1 有提到你的句子;s2 没有就不画
    assert "本次 30 次回答里，0 次（0%）拿你的官网当参考" in view  # 主视图「依据」:计数在前、百分比跟在后面
    en = client.get(f"/jobs/{job.job_id}/report?lang=en").text
    # 英文用半角括号(第三轮审核 A21:原来英文页也漏出中文括号)
    assert "Of the 18 sentences that mention you: positive 1 (6%), neutral 9 (50%), negative 8 (44%)" in en
    assert "AI names are written as" in en


def test_report_opens_with_a_sampling_note(client_and_job):
    """S8.2(架构书 v0.4.26 §10):报告最前面一块「这次是怎么测的」——题数 · 型号数 · 每题几次 → 提问数与有效数、
    对照次数、测试时间、实际调用的接口与型号、官网名单情况、方法版本与程序版本。"""
    client, job, _ = client_and_job
    html = client.get(f"/jobs/{job.job_id}/report?lang=zh").text
    view = user_view_of(html)
    assert "这次是怎么测的" in view
    assert "我们向 2 个型号问了 1 道题，每题问 3 次，一共提问 6 次，其中有效回答 5 次" in view
    assert "另有不用联网搜索的对照 3 次，单独算" in view
    # 当地时间 + 时区(测试当 UTC+8)
    assert "测试从 2026-08-24 09:00 UTC+8 开始，到 2026-08-24 09:30 UTC+8 结束。" in view
    assert "实际调用的接口和型号：S1 · m1、s2 · m2" in view  # s2 没加载的仪器如实用内部名
    assert "2026-08-24 的官网名单里，已确认 1 个，等你确认 2 个。" in view
    assert "方法版本 0.4.26" in view
    assert html.index("这次是怎么测的") < html.index("这次测量告诉了我们什么")  # 在最前面
    en = client.get(f"/jobs/{job.job_id}/report?lang=en").text
    assert "How this was measured" in en and "We asked 2 models 1 question, 3 times each." in en
    assert "The test ran from 2026-08-24 09:00 UTC+8 to 2026-08-24 09:30 UTC+8." in visible_text(en)


def test_sampling_note_says_what_a_tested_api_leaves_out(client_and_job):
    """用户 2026-11-18 定:接口这边没开、产品界面会用的那一路来源,在「这次是怎么测的」里说一句。
    句子由适配器声明、生成报告时冻进采样说明;报告层只挑语言,紧跟在「实际调用的接口和型号」后面;没声明就没有这句。"""
    client, job, _ = client_and_job
    assert "不包含" not in user_view_of(client.get(f"/jobs/{job.job_id}/report?lang=zh").text)
    job.sampling = job.sampling.model_copy(update={"method_notes": [
        MethodNote(zh="本次甲家的结果不包含乙站内容。",
                   en="Results from A in this run do not include content from B.")]})
    zh = user_view_of(client.get(f"/jobs/{job.job_id}/report?lang=zh").text)
    assert "本次甲家的结果不包含乙站内容。" in zh and "Results from A" not in zh
    note = zh.index("本次甲家的结果不包含乙站内容。")
    assert zh.index("实际调用的接口和型号") < note < zh.index("的官网名单里，已确认")
    en = visible_text(client.get(f"/jobs/{job.job_id}/report?lang=en").text)
    assert "Results from A in this run do not include content from B." in en and "本次甲家" not in en


def test_every_time_on_the_report_is_local_and_says_its_zone(client_and_job):
    """同一页的时刻原来两种时区、两处没标(测试时间 UTC、起测 UTC 没标、报告生成于本机时间没标);
    用户 2026-10-29 定一律显示电脑当地时间并带时区标记。"""
    from datetime import timedelta, timezone

    client, job, _ = client_and_job
    text = visible_text(client.get(f"/jobs/{job.job_id}/report?lang=zh").text)
    stamps = re.findall(r"\d{4}-\d\d-\d\d \d\d:\d\d(?: UTC[+-][\d:]+)?", text)
    assert stamps and all(stamp.endswith("UTC+8") for stamp in stamps), stamps
    # 起测 = 第一次开跑的时刻(采样说明里那个),不是建草稿的时刻(第三轮审核 B7)
    started = job.sampling.started_at.astimezone(timezone(timedelta(hours=8)))
    assert f"{started:%Y-%m-%d %H:%M} UTC+8 起测" in text
    assert "(UTC)" not in text


def test_summarize_orders_by_evidence_level_then_support():
    from report.summary import summarize

    job = finished_job()
    summary = summarize(job.class_reports, lambda surface, model: surface.upper(), lambda surface: surface.upper())
    levels = [a.recommendation.evidence_level for a in summary.actions]
    assert levels == sorted(levels)
    assert all(a.support_count == 1 for a in summary.actions)  # s1 卡在引用、s2 卡在检索:各家各自的建议
    assert [s.stage for s in summary.steps] == [Stage.RETRIEVAL, Stage.CITATION, Stage.REPRESENTATION]
    blocks = summary.steps[2].intents[0].apis  # 第四步 · 品类发现:每家 AI 一块,型号数数
    assert [b.api for b in blocks] == ["S1", "S2"] and blocks[0].status_counts == {"WEAK": 1}  # 12/30 = 40% 黄
    assert blocks[0].models[0].model == "m1" and blocks[0].models[0].third is None  # 第四步没有第三方列
    assert summary.steps[0].intents[0].apis[0].status_counts == {"NOT_OBSERVABLE": 1}  # s1 检索看不到
    [line_s1, line_s2] = summary.api_lines
    assert line_s1.api == "S1" and line_s1.unprompted == [("m1", rate(12, 30))] and line_s1.prompted == []
    w = summary.wrap_up
    assert w is not None and (w.n_apis, w.n_models, w.n_prompts, w.prompted_ok) == (2, 2, 1, None)
    assert w.unprompted == {"often": 1, "sometimes": 1, "rarely": 0}  # s2 67% 经常、s1 40% 偶尔
    assert w.best_unprompted is not None and w.best_unprompted[0] == "S2 · m2"
    empty = summarize([], lambda surface, model: surface, lambda surface: surface)
    assert empty.api_lines == [] and empty.wrap_up is None and empty.steps[0].intents == []


def test_retired_model_keeps_product_name_in_old_reports():
    """型号移出清单后(v0.4.23),历史报告里仍显示「产品名 · 型号」,不把内部名露给用户。"""

    class RetiredModelAdapter(DummyAdapter):
        def meta(self) -> SurfaceMeta:  # 清单里只剩 m-new;历史任务里的 m1 已移出
            return super().meta().model_copy(
                update={"models": ["m-new"], "default_model": "m-new", "est_cost_per_call_usd": {"m-new": 0.005}})

    app = create_app(call_stats=lambda brand=None: [], adapters={"s1": RetiredModelAdapter()}, dsn="postgresql://unused",
                     evidence=REGISTRY, job_runner=lambda **_: None)
    job = finished_job()
    app.state.ctx.registry.add(job)
    html = TestClient(app).get(f"/jobs/{job.job_id}/report").text
    assert "S1 · m1" in html and "s1 · m1" not in html


def test_report_shows_upstream_caution_and_competitor_gap(client_and_job):
    client, job, _ = client_and_job
    html = client.get(f"/jobs/{job.job_id}/report?lang=zh").text
    assert "不建议】进行全页" in html
    assert "落后竞品 竞品甲 20 个百分点以上" in html


# ── 页面流 ───────────────────────────────────────────────────────────


@pytest.mark.parametrize("method, path", [
    ("get", "/jobs/nope/category"), ("post", "/jobs/nope/category"), ("get", "/jobs/nope/confirm"),
    ("post", "/jobs/nope/confirm"), ("post", "/jobs/nope/resume"), ("post", "/jobs/nope/retest"),
    ("post", "/jobs/nope/official_domains"), ("get", "/jobs/nope"), ("get", "/jobs/nope/report"),
    ("get", "/jobs/nope/download"),
])
def test_every_job_page_says_not_found_the_same_way(client_and_job, method, path):
    """任务不存在:所有任务页都回同一个 404 页(第三轮审核 B3 把 13 处样板收成一个依赖之后把守);
    确认页的实时预估是给页面脚本用的,回 JSON。"""
    client, _, _ = client_and_job
    resp = getattr(client, method)(path)
    assert resp.status_code == 404 and resp.text == "Check not found / 任务不存在"
    estimate = client.post("/jobs/nope/estimate")
    assert estimate.status_code == 404 and estimate.json() == {"error": "not_found"}


def test_index_renders_form(client_and_job):
    client, _, _ = client_and_job
    html = client.get("/?lang=zh").text
    assert "品牌名" in html and "最可能会提问哪些和你相关的问题" in html  # 出题框问法(用户定 2026-10-14)


def test_manual_flow_to_confirm_and_launch(client_and_job):
    client, _, calls = client_and_job
    resp = client.post("/jobs?lang=zh", data={
        "brand_name": "极光CRM", "aliases": "AuroraCRM",
        "website": "aurora-crm.com", "category": "CRM",
        "questions": "问题一?\n问题二?", "generate": "",
    }, follow_redirects=False)
    assert resp.status_code == 303
    confirm_url = resp.headers["location"]
    html = client.get(confirm_url).text
    assert "问题一?" in html and "确认，开始测量" in html

    resp = client.post(confirm_url, data={
        "prompts_selected": ["0", "1"], "targets_selected": ["s1::m1"], "budget": "1.0", "custom": "",
        "tier": "low", "runs": "3",
    }, follow_redirects=False)
    assert resp.status_code == 303
    job_id = resp.headers["location"].rsplit("/", 1)[-1].split("?")[0]
    assert calls == [job_id]  # 执行器被触发
    job = client.app.state.ctx.registry.get(job_id)
    assert len(job.prompts) == 2 and job.fingerprint


def test_confirm_rejects_empty_selection(client_and_job):
    client, _, _ = client_and_job
    resp = client.post("/jobs?lang=zh", data={
        "brand_name": "X", "website": "x.com", "category": "C",
        "questions": "q1?", "generate": "",
    }, follow_redirects=False)
    confirm_url = resp.headers["location"]
    resp = client.post(confirm_url, data={"targets_selected": ["s1::m1"], "custom": ""},
                       follow_redirects=False)
    assert resp.status_code == 303 and "error=" in resp.headers["location"]


def test_unfinished_report_redirects_to_status(client_and_job):
    client, _, _ = client_and_job
    resp = client.post("/jobs?lang=zh", data={
        "brand_name": "X", "website": "x.com", "category": "C",
        "questions": "q1?", "generate": "",
    }, follow_redirects=False)
    job_id = resp.headers["location"].split("/")[2].split("?")[0]
    resp = client.get(f"/jobs/{job_id}/report?lang=zh", follow_redirects=False)
    assert resp.status_code == 303


# ── 预估与指纹 ────────────────────────────────────────────────────────


def test_confirm_estimate_prefers_measured_history():
    """预估口径(v0.4.17):有足量历史按实测均价与均时,没有的 AI 按声明单价,并在确认页说明依据。
    预估公式只在服务端:确认页的实时数字来自 /jobs/{id}/estimate(审查 #3)。"""
    from engine.storage import CallStat

    def run(stats):
        app = create_app(call_stats=lambda brand=None: [] if brand else stats, adapters={"s1": DummyAdapter()},
                         dsn="postgresql://unused", evidence=REGISTRY, job_runner=lambda **kw: None)
        client = TestClient(app)
        resp = client.post("/jobs?lang=zh", data={"brand_name": "极光CRM", "aliases": "", "website": "aurora-crm.com",
                                          "category": "CRM", "questions": "问题一?", "generate": ""},
                           follow_redirects=False)
        page = client.get(resp.headers["location"]).text
        job_id = resp.headers["location"].split("/")[2]
        estimate = client.post(f"/jobs/{job_id}/estimate?lang=zh", data={
            "prompts_selected": ["0"], "targets_selected": ["s1::m1"], "tier": "low", "runs": "3"}).json()
        return page, estimate

    def stat(n: int) -> CallStat:
        return CallStat(surface="s1", model="m1", search_mode="default", locale="zh-CN", n=n,
                        avg_cost_usd=0.02, avg_latency_ms=15000)

    page, est = run([stat(12)])
    assert "预估按过去实测的平均费用和耗时算：S1" in page
    assert est["calls"] == 3  # 1 道题 × 3 次
    assert est["cost_usd"] == pytest.approx(3 * 0.02)
    assert est["minutes"] == pytest.approx((PREP + 3 * 15) / 60)  # 1 条腿:串行
    assert est["breakdown"] == [{"display": "S1 · m1", "cost_usd": pytest.approx(3 * 0.02)}]
    page, est = run([stat(2)])  # 只有一两次:不算数,声明单价 + 兜底时长
    assert "S1 · m1 还没有足够的历史记录" in page  # 确认页也用「接口 · 型号」
    assert est["cost_usd"] == pytest.approx(3 * 0.005) and est["minutes"] == pytest.approx((PREP + 3 * 20) / 60)
    # 自己有几次(3–9 次):按这几次的均价,页面写明次数少、可能不太准(2026-11-20);时长仍用兜底(不够 10 次)
    page, est = run([stat(3)])
    assert "S1 · m1 只实测过几次（不到 10 次），先按这几次的平均费用算，可能不太准。" in page
    assert est["cost_usd"] == pytest.approx(3 * 0.02) and est["minutes"] == pytest.approx((PREP + 3 * 20) / 60)


def test_estimate_job_arithmetic():
    from report.estimate import PriceBasis, UnitPrice, UnitPrices, estimate_job

    cheap, pricey = Target(surface="a", model="x"), Target(surface="b", model="y")
    declared = lambda cost: UnitPrice(cost_usd=cost, basis=PriceBasis.DECLARED, high_cost_usd=cost)  # noqa: E731
    prices = UnitPrices(locale="zh-CN", default={cheap.key: declared(0.005), pricey.key: declared(0.17)},
                        search_disabled={pricey.key: declared(0.04)}, seconds_per_call=20.0)
    # 按对象分价(v0.4.6):便宜通道与贵通道混选,成本逐个计价求和;次数固定(v0.4.26 S2)
    est = estimate_job(n_prompts=3, runs_per_prompt=3, targets=[cheap, pricey], dependency=False, prices=prices)
    assert est.calls == 18  # 3 题 × 3 次 × 2 对象
    assert est.cost_usd == pytest.approx(9 * (0.005 + 0.17))
    # 检索依赖对照:只有支持闭卷的对象多一条闭卷腿,按闭卷单价另计(每腿次数与开卷相同)
    est_dep = estimate_job(n_prompts=3, runs_per_prompt=3, targets=[cheap, pricey], dependency=True, prices=prices)
    assert est_dep.calls == 27
    assert est_dep.cost_usd == pytest.approx(9 * (0.005 + 0.17 + 0.04))
    assert est_dep.per_target == [(cheap, pytest.approx(9 * 0.005)), (pricey, pytest.approx(9 * (0.17 + 0.04)))]
    assert est_dep.minutes == pytest.approx((PREP + 27 * 20 / 3) / 60)
    # 高档(S9.3):每条回答(含闭卷腿)另请 AI 裁判判一次,按裁判单价与每条几秒另计
    judged = estimate_job(n_prompts=3, runs_per_prompt=3, targets=[cheap, pricey], dependency=True, prices=prices,
                          judge_cost_per_call=0.001)
    assert judged.calls == 27 and judged.judge_calls == 27 and judged.judge_cost_usd == pytest.approx(0.027)
    assert judged.cost_usd == pytest.approx(est_dep.cost_usd + 0.027)
    assert judged.minutes == pytest.approx((PREP + (27 * 20 + 27 * 4) / 3) / 60)
    assert est_dep.judge_calls == 0 and est_dep.judge_cost_usd == 0.0
    # 时长按真实并发算(审核 2026-10-27 黄 16):并发按腿分、一条腿内部串行——1 条腿全程串行,4 条腿要跑两轮
    one_leg = estimate_job(n_prompts=3, runs_per_prompt=3, targets=[cheap], dependency=False, prices=prices)
    assert one_leg.minutes == pytest.approx((PREP + 9 * 20) / 60)
    third = Target(surface="c", model="z")
    wide = UnitPrices(locale="zh-CN", default={cheap.key: declared(0.005), pricey.key: declared(0.17),
                                                third.key: declared(0.01)},
                      search_disabled={pricey.key: declared(0.04)}, seconds_per_call=20.0)
    four_legs = estimate_job(n_prompts=3, runs_per_prompt=3, targets=[cheap, pricey, third], dependency=True,
                             prices=wide)
    assert four_legs.calls == 36 and four_legs.minutes == pytest.approx((PREP + 2 * 9 * 20) / 60)


def test_job_snapshot_round_trip():
    """快照往返(v0.4.9):冻结配置全保留;报告不入快照,续跑/重算时重建。"""
    job = finished_job()
    restored = DiagnosisJob.from_snapshot(job.to_snapshot())
    assert restored.job_id == job.job_id
    assert restored.fingerprint == job.fingerprint  # 同快照同指纹,续跑不换基线
    assert restored.state is JobState.DONE and restored.phase == "phase_done"
    assert [p.prompt_id for p in restored.prompts] == [p.prompt_id for p in job.prompts]
    assert restored.targets == job.targets
    assert restored.tier == job.tier  # 档位参数进快照(S9.1)
    assert restored.dependency_enabled == job.dependency_enabled
    assert restored.class_reports == []


def test_resume_endpoint_relaunches_interrupted_job(client_and_job):
    client, job, calls = client_and_job
    job.state = JobState.INTERRUPTED
    resp = client.post(f"/jobs/{job.job_id}/resume?lang=zh", follow_redirects=False)
    assert resp.status_code == 303
    assert calls == [job.job_id]  # 执行器被再次触发(可重入,只补缺口)


class NotingAdapter(DummyAdapter):
    """记账规则改过的仪器(Q8):since 之前建的单,报告注明这家的费用按旧规则记高;since 之后的不提。"""

    def meta(self) -> SurfaceMeta:
        return super().meta().model_copy(update={"billing_notes": [
            BillingNote(since=datetime(2099, 1, 1, tzinfo=UTC), zh="旧规则记高(测试)", en="Old rule overstated (test)"),
            BillingNote(since=datetime(2000, 1, 1, tzinfo=UTC), zh="不该出现", en="must not appear"),
        ]})


def test_report_notes_charges_recorded_under_an_old_billing_rule():
    """用户 2026-11-03 定 Q8:已记的费用不改,旧单的报告注明记高——只对建单早于规则改动的单、只列那家声明的说明,
    报告层不认厂商名(说明由适配器声明)。"""
    app = create_app(call_stats=lambda brand=None: [], adapters={"s1": NotingAdapter()}, dsn="postgresql://unused",
                     evidence=REGISTRY, job_runner=lambda **_: None)
    job = finished_job()
    app.state.ctx.registry.add(job)
    client = TestClient(app)
    zh = client.get(f"/jobs/{job.job_id}/report?lang=zh").text
    assert "旧规则记高(测试)" in zh and "不该出现" not in zh
    en = client.get(f"/jobs/{job.job_id}/report?lang=en").text
    assert "Old rule overstated (test)" in en and "must not appear" not in en


def _sync_app(monkeypatch, runs: list, job_runner=None):
    """线程换成同步执行;执行器桩只记下被怎么叫(不改状态)。"""

    class SyncThread:
        def __init__(self, *, target, kwargs, daemon):
            self._target, self._kwargs = target, kwargs

        def start(self):
            self._target(**self._kwargs)

    monkeypatch.setattr("report.launcher.threading.Thread", SyncThread)
    return create_app(call_stats=lambda brand=None: [], adapters={"s1": DummyAdapter()}, dsn="postgresql://unused",
                      evidence=REGISTRY, job_runner=job_runner or (lambda *, job, replay, **_: runs.append(replay)))


def test_choosing_official_domains_updates_list_and_only_recomputes(monkeypatch):
    """报告列出主站承认的官网(附依据)与看起来像但主站没承认的网址;用户去掉 A 类 / 确认 B 类后:
    官网名单与口径指纹更新,按新名单只重算(replay,不向 AI 提问);没列出的网址一律不认;没改就不重算(S5)。"""
    from datetime import UTC, datetime

    from engine.models import BrandDomain, BrandDomainList, DomainEvidence, DomainStatus, DomainTier

    runs: list = []
    app = _sync_app(monkeypatch, runs)
    job = finished_job()
    job.adopt_domain_list(BrandDomainList(
        primary="aurora-crm.com", discovered_at=datetime(2026, 10, 13, tzinfo=UTC), public_suffix_list="test",
        domains=[
            BrandDomain(domain="aurora-crm.de", tier=DomainTier.A1, status=DomainStatus.CONFIRMED, bidirectional=True,
                        evidence=[DomainEvidence(kind="hreflang", source="https://aurora-crm.com/", detail="de"),
                                  DomainEvidence(kind="back_link")]),
            BrandDomain(domain="aurora-crm.jp", tier=DomainTier.B1, status=DomainStatus.UNCONFIRMED,
                        evidence=[DomainEvidence(kind="seen", detail="5")], seen_count=5),
        ],
    ))
    assert job.brand.domains == ["aurora-crm.com", "aurora-crm.de"]
    app.state.ctx.registry.add(job)
    client = TestClient(app)
    page = user_view_of(client.get(f"/jobs/{job.job_id}/report?lang=zh").text)
    assert "aurora-crm.de" in page and "双向声明" in page and "aurora-crm.jp" in page and "出现 5 次" in page
    assert not any(token in page for token in USER_VIEW_FORBIDDEN)
    before = job.fingerprint
    resp = client.post(f"/jobs/{job.job_id}/official_domains?lang=zh",
                       data={"confirm": ["aurora-crm.jp", "evil.example"], "remove": ["aurora-crm.de"]},
                       follow_redirects=False)
    assert resp.status_code == 303
    assert job.brand.domains == ["aurora-crm.com", "aurora-crm.jp"]  # 确认的进、去掉的出;evil.example 不在名单里,不认
    assert job.fingerprint != before and job.domain_list is not None and job.domain_list.user_changed
    assert runs == [True]  # 只重算
    resp = client.post(f"/jobs/{job.job_id}/official_domains?lang=zh", data={"confirm": ["evil.example"]},
                       follow_redirects=False)
    assert resp.status_code == 303 and runs == [True]  # 名单没变,不重算
    restored = DiagnosisJob.from_snapshot(job.to_snapshot())  # 名单随快照冻结
    assert restored.domain_list == job.domain_list and restored.brand.domains == job.brand.domains


def test_regenerate_only_recomputes_but_resuming_an_interrupted_job_may_sample(monkeypatch):
    runs: list = []
    app = _sync_app(monkeypatch, runs)
    done, interrupted = finished_job(), finished_job()
    interrupted.state = JobState.INTERRUPTED
    for job in (done, interrupted):
        app.state.ctx.registry.add(job)
        TestClient(app).post(f"/jobs/{job.job_id}/resume", follow_redirects=False)
        job.state = JobState.INTERRUPTED  # 桩不改状态;复位,免得影响下一单
    assert runs == [True, False]


def test_resume_clicked_twice_launches_one_runner(monkeypatch):
    """连点两下「接着跑」:执行器线程还没来得及改状态时,第二下也不能再起一个——
    同一单同时两个执行器会重复采样、重复花钱。线程换成同步执行,执行器桩不改状态(= 还没开跑)。"""

    class SyncThread:
        def __init__(self, *, target, kwargs, daemon):
            self._target, self._kwargs = target, kwargs

        def start(self):
            self._target(**self._kwargs)

    monkeypatch.setattr("report.launcher.threading.Thread", SyncThread)
    calls = []
    app = create_app(call_stats=lambda brand=None: [], adapters={"s1": DummyAdapter()}, dsn="postgresql://unused",
                     evidence=REGISTRY, job_runner=lambda *, job, **_: calls.append(job.job_id))
    job = finished_job()
    job.state = JobState.INTERRUPTED
    app.state.ctx.registry.add(job)
    client = TestClient(app)
    for _ in range(2):
        assert client.post(f"/jobs/{job.job_id}/resume?lang=zh", follow_redirects=False).status_code == 303
    assert calls == [job.job_id]


def test_resume_endpoint_regenerates_completed_job(client_and_job):
    """v0.4.16:已完成任务也可「重新生成报告」——追加一版快照,旧版本留档。"""
    client, job, calls = client_and_job
    resp = client.post(f"/jobs/{job.job_id}/resume?lang=zh", follow_redirects=False)
    assert resp.status_code == 303
    assert calls == [job.job_id]


def test_retest_opens_a_fresh_job_with_the_same_frozen_scope(monkeypatch):
    """「修好后再测」(S11.3):报告页一键按同一份冻结口径新开一单——同样的品牌、题(换新编号)、竞品、对象、档位、费用上限、
    官网名单;fresh=True 一律重新提问、不走缓存;新单直接开跑并跳到它的任务页;没跑完的单不能再测;
    上一次再测还在跑时再点不另开一单(连点两下不花两份钱);再测标记与上一单编号随快照往返。"""
    from datetime import UTC, datetime

    from engine.models import BrandDomain, BrandDomainList, DomainEvidence, DomainStatus, DomainTier

    launched: list[tuple[str, bool]] = []
    app = _sync_app(monkeypatch, [], job_runner=lambda *, job, replay, **_: launched.append((job.job_id, replay)))
    job = finished_job()
    job.adopt_domain_list(BrandDomainList(
        primary="aurora-crm.com", discovered_at=datetime(2026, 10, 13, tzinfo=UTC), public_suffix_list="test",
        domains=[BrandDomain(domain="aurora-crm.de", tier=DomainTier.A1, status=DomainStatus.CONFIRMED,
                             bidirectional=True, evidence=[DomainEvidence(kind="back_link")])],
    ))
    registry = app.state.ctx.registry
    registry.add(job)
    client = TestClient(app)

    resp = client.post(f"/jobs/{job.job_id}/retest?lang=zh", follow_redirects=False)
    assert resp.status_code == 303
    new = registry.get(resp.headers["location"].removeprefix("/jobs/").split("?")[0])
    assert new is not None and new is not job and new.fresh is True and new.parent_job_id == job.job_id
    assert launched == [(new.job_id, False)]  # 新单直接开跑,是真提问不是重算
    assert [(p.text, p.intent, p.locale) for p in new.prompts] == [(p.text, p.intent, p.locale) for p in job.prompts]
    assert {p.prompt_id for p in new.prompts}.isdisjoint({p.prompt_id for p in job.prompts})  # 题换新编号
    same = ("brand", "website", "category", "locale", "competitors", "targets", "tier", "budget_usd",
            "dependency_enabled", "domain_list")
    assert all(getattr(new, f) == getattr(job, f) for f in same)
    assert new.brand.domains == ["aurora-crm.com", "aurora-crm.de"] and new.fingerprint != job.fingerprint
    assert registry.retests_of(job.job_id) == [new]
    # 再测还在跑(排队中):再点一次跳到它,不另开一单
    again = client.post(f"/jobs/{job.job_id}/retest?lang=zh", follow_redirects=False)
    assert again.headers["location"] == f"/jobs/{new.job_id}?lang=zh" and len(registry.recent()) == 2
    # 没跑完的单不能再测
    blocked = client.post(f"/jobs/{new.job_id}/retest?lang=zh", follow_redirects=False)
    assert blocked.headers["location"] == f"/jobs/{new.job_id}?lang=zh" and len(registry.recent()) == 2
    restored = DiagnosisJob.from_snapshot(new.to_snapshot())
    assert restored.fresh is True and restored.parent_job_id == job.job_id and restored.fingerprint == new.fingerprint


def test_retest_pages_say_everything_was_asked_afresh(client_and_job):
    """再测的单(S11.3):报告顶部与任务页写明「全部重新提问、没用缓存」并链到上一单报告;上一单的报告有再测按钮并列出它的再测;
    首页历史里标「再测」;英文页同样;页面不带技术词。"""
    client, job, _ = client_and_job
    ctx = client.app.state.ctx
    retest = job.retest(ctx.adapters, ctx.tiers)
    assert retest.model_swaps == []  # 型号都还在清单里:原样再测
    retest.state, retest.phase = JobState.DONE, "phase_done"
    retest.class_reports, retest.surface_verdicts = job.class_reports, job.surface_verdicts
    retest.sampling = job.sampling.model_copy(update={"fresh": True})
    client.app.state.ctx.registry.add(retest)

    report = client.get(f"/jobs/{retest.job_id}/report?lang=zh").text
    assert "修好后再测" in report and "全部重新提问" in report and f"/jobs/{job.job_id}/report?lang=zh" in report
    assert not any(token in user_view_of(report) for token in USER_VIEW_FORBIDDEN)
    parent = client.get(f"/jobs/{job.job_id}/report?lang=zh").text
    assert "修好后再测（全部重新提问）" in parent and "这次测量已经再测过" in parent
    assert f"/jobs/{retest.job_id}/report?lang=zh" in parent
    page = visible_text(client.get(f"/jobs/{retest.job_id}?lang=zh").text)
    assert "修好后再测" in page and "没有用缓存" in page and not any(token in page for token in UI_FORBIDDEN)
    assert "再测" in visible_text(client.get("/?lang=zh").text)
    en = client.get(f"/jobs/{retest.job_id}/report?lang=en").text
    assert "re-test after fixes" in en and "asked afresh" in en


def test_retest_swaps_a_model_no_longer_on_the_list_and_says_so(monkeypatch):
    """上一单测过的型号已移出清单(工程原则 9):旧报告的再测按钮旁先说一句;再测换成这家同一档现在的型号,
    换了什么随快照往返;任务页、报告顶部、结果文件、英文页都写明换了哪个、这家前后不能直接对照
    (用户 2026-11-13 定 甲)。"""
    from report.export import _summary_md
    from report.summary import summarize

    class SwappedAdapter(DummyAdapter):
        def meta(self) -> SurfaceMeta:  # 清单里只剩 m-new,它也是消费端默认与主力;上一单测的 m1 已移出
            return super().meta().model_copy(update={
                "models": ["m-new"], "default_model": "m-new", "consumer_default_model": "m-new",
                "main_model": "m-new", "est_cost_per_call_usd": {"m-new": 0.005}})

    class SyncThread:
        def __init__(self, *, target, kwargs, daemon):
            self._target, self._kwargs = target, kwargs

        def start(self):
            self._target(**self._kwargs)

    monkeypatch.setattr("report.launcher.threading.Thread", SyncThread)
    app = create_app(call_stats=lambda brand=None: [], adapters={"s1": SwappedAdapter()}, dsn="postgresql://unused",
                     evidence=REGISTRY, job_runner=lambda **_: None)
    registry = app.state.ctx.registry
    job = finished_job()
    registry.add(job)
    client = TestClient(app)

    parent = client.get(f"/jobs/{job.job_id}/report?lang=zh").text  # 再测按钮在报告末尾
    assert "这次测量用过的 S1 · m1 已经不在型号清单里。再测时会换成这家同一档现在的型号" in parent

    resp = client.post(f"/jobs/{job.job_id}/retest?lang=zh", follow_redirects=False)
    new = registry.get(resp.headers["location"].removeprefix("/jobs/").split("?")[0])
    assert new is not None and new.targets == [Target(surface="s1", model="m-new")]
    assert new.model_swaps == [ModelSwap(surface="s1", retired=["m1"], current=["m-new"])]
    restored = DiagnosisJob.from_snapshot(new.to_snapshot())
    assert restored.model_swaps == new.model_swaps and restored.targets == new.targets
    old_snapshot = {k: v for k, v in job.to_snapshot().items() if k != "model_swaps"}  # 11-13 之前的快照没有这一项
    assert DiagnosisJob.from_snapshot(old_snapshot).model_swaps == []

    line = "S1 · m1 已经不在型号清单里，这次换成 S1 · m-new。这家前后两次的结果不能直接对照。"
    page = visible_text(client.get(f"/jobs/{new.job_id}?lang=zh").text)
    assert line in page and "型号除了下面写明换掉的也相同" in page and not any(t in page for t in UI_FORBIDDEN)
    new.state, new.phase = JobState.DONE, "phase_done"
    new.class_reports, new.surface_verdicts = job.class_reports, job.surface_verdicts
    new.sampling = job.sampling.model_copy(update={"fresh": True})
    report = client.get(f"/jobs/{new.job_id}/report?lang=zh").text
    assert line in report and not any(token in user_view_of(report) for token in USER_VIEW_FORBIDDEN)
    english = client.get(f"/jobs/{new.job_id}/report?lang=en").text
    assert "S1 · m1 is no longer on the model list, so this measurement used S1 · m-new." in english
    ctx = app.state.ctx
    summary = summarize(new.class_reports, ctx.target_name, ctx.api_name)
    assert "- " + line in _summary_md(new, "zh", ctx.target_name, summary, [])


def test_report_payload_round_trip_rehydrates_messages():
    """报告快照往返(v0.4.16):结论以码 + 参数存,嵌套 Msg 从 JSON 复活,渲染逐字一致。"""
    import json

    from diagnosis.messages import render_msg

    job = finished_job()
    payload = json.loads(json.dumps(job.report_payload()))  # 走一遍真实的 JSON 序列化
    restored = DiagnosisJob.from_snapshot(job.to_snapshot())
    restored.load_report(payload)
    assert restored.class_reports == job.class_reports
    assert restored.surface_verdicts == job.surface_verdicts
    assert restored.sampling == job.sampling  # 采样说明随快照往返(S8.2)
    original = job.class_reports[0].diagnosis.surfaces[0]
    revived = restored.class_reports[0].diagnosis.surfaces[0]
    assert [render_msg(c, "zh") for c in revived.cautions] == [render_msg(c, "zh") for c in original.cautions]
    assert any("ACCESS" in render_msg(c, "zh") for c in revived.cautions)  # 嵌套阶段码复活后可渲染


def test_attach_latest_report_restores_report_and_spend(storage):
    """启动恢复(v0.4.16):已完成任务从库里装回最新一版报告与花费,首页直接「看报告」。"""
    from report.archive import attach_latest_report

    job = finished_job()
    job.spent_usd = 6.46
    restored = DiagnosisJob.from_snapshot(job.to_snapshot())
    attach_latest_report(restored, storage)
    assert restored.class_reports == [] and restored.report_meta is None  # 没有快照就保持空,不编
    storage.insert_report_snapshot(job_id=job.job_id, fingerprint=job.fingerprint, code_version="t",
                                   spent_usd=job.spent_usd, payload=job.report_payload())
    attach_latest_report(restored, storage)
    assert restored.class_reports == job.class_reports and restored.spent_usd == 6.46
    assert restored.report_meta.versions == 1 and restored.report_meta.code_version == "t"


def test_attach_latest_report_skips_unreadable_snapshot(storage):
    """报告结构演进后旧快照读不动(v0.4.17 真实发生):不加兼容层,花费照常装回,
    报告留空让用户重新生成;不能让服务起不来。"""
    from report.archive import attach_latest_report

    job = finished_job()
    stale = job.report_payload()
    for report in stale["class_reports"]:
        for surface in report["diagnosis"]["surfaces"]:
            for rec in surface["recommendations"]:
                del rec["verify"]  # 模拟旧代码存的快照
    storage.insert_report_snapshot(job_id="stale-job", fingerprint="f", code_version="old",
                                   spent_usd=3.0, payload=stale)
    restored = DiagnosisJob.from_snapshot(job.to_snapshot())
    restored.job_id = "stale-job"
    attach_latest_report(restored, storage)
    assert restored.class_reports == [] and restored.report_meta is None and restored.spent_usd == 3.0


def test_fingerprint_sensitive_to_dependency_flag():
    def build(dependency_enabled: bool) -> str:
        job = DiagnosisJob(brand=BrandSpec(name="X", domains=["x.com"]), website="https://x.com",
                           category="C", locale="zh-CN", candidates=[],
                           competitors_suggested=[])
        job.freeze(prompts=[Prompt(prompt_id="fixed", text="问法甲", intent=PromptIntent.CATEGORY_DISCOVERY,
                                   origin=PromptOrigin.USER, locale="zh-CN",
                                   created_at=datetime(2026, 8, 24, tzinfo=UTC))],
                   competitors=[], targets=[Target(surface="s1", model="m1")], budget_usd=None, tier=LOW,
                   dependency_enabled=dependency_enabled)
        return job.fingerprint

    assert build(False) != build(True)  # 闭卷对照开关是口径的一部分,必须进指纹


def test_fingerprint_stable_and_sensitive():
    def build(statement: str) -> str:
        job = DiagnosisJob(brand=BrandSpec(name="X", domains=["x.com"]), website="https://x.com",
                           category="C", locale="zh-CN", candidates=[],
                           competitors_suggested=[])
        job.freeze(prompts=[Prompt(prompt_id="fixed", text=statement, intent=PromptIntent.CATEGORY_DISCOVERY,
                                   origin=PromptOrigin.USER, locale="zh-CN",
                                   created_at=datetime(2026, 8, 24, tzinfo=UTC))],
                   competitors=[], targets=[Target(surface="s1", model="m1")], budget_usd=None, tier=LOW)
        return job.fingerprint

    assert build("问法甲") == build("问法甲")  # 同快照同指纹
    assert build("问法甲") != build("问法乙")  # 改题 = 新基线


# ── 启动恢复:已下线仪器 ────────────────────────────────────────────


def test_retired_surfaces_only_flags_surfaces_missing_from_registry():
    """v0.4.26 S1:被测对象里的仪器已不在 surfaces.yaml 上 → 任务不装回;清单上有、只是缺 key 的不算。"""
    from report.archive import retired_surfaces

    job = finished_job()  # 被测对象只有 s1
    assert retired_surfaces(job, known_surfaces={"s1", "s2"}) == []
    assert retired_surfaces(job, known_surfaces={"s2"}) == ["s1"]


def test_restore_registry_skips_job_snapshots_it_cannot_read(storage):
    """S9.1 加了档位:更早的任务快照没有 tier,读不动就记警告跳过(不加兼容层、不猜默认档);库里的快照原样保留。"""
    from report.archive import restore_registry

    job = finished_job()
    stale = job.to_snapshot()
    del stale["tier"]
    storage.upsert_job_snapshot(stale)
    assert job.job_id not in {j.job_id for j in restore_registry(storage, known_surfaces={"s1"}).recent(limit=100)}


def test_restore_registry_does_not_restore_jobs_with_retired_surface(storage):
    """含已下线仪器的任务:快照留库,但启动时不装回(首页不列,点不到会炸的报告)。"""
    from report.archive import restore_registry

    job = finished_job()
    storage.upsert_job_snapshot(job.to_snapshot())
    restored_without = {j.job_id for j in restore_registry(storage, known_surfaces={"s2"}).recent(limit=100)}
    restored_with = {j.job_id for j in restore_registry(storage, known_surfaces={"s1"}).recent(limit=100)}
    assert job.job_id not in restored_without
    assert job.job_id in restored_with


def test_restart_recounts_progress_and_spend_of_interrupted_jobs_and_keeps_finished_ones(storage):
    """重启后(第三轮审核):被中断的单按库里重数问到哪、花了多少(原来任务页「已问 0/0」、首页「已花费 $0」);
    跑完的单进度随快照往返(原来也是 0/0);起测时刻随快照往返、续跑不改。"""
    from datetime import UTC, datetime
    from uuid import uuid4

    from report.archive import restore_registry
    from tests.unit.test_storage import make_run

    job = finished_job()
    job.state, job.phase = JobState.RUNNING, "phase_sampling"  # 进程死在提问中途
    job.total_runs, job.completed_runs, job.spent_usd = 3, 0, 0.0  # 快照停在开跑那刻
    job.started_at = datetime(2026, 11, 3, 11, 52, tzinfo=UTC)
    prompt = job.prompts[0]
    storage.insert_prompt(prompt)
    for index in (1, 2):
        run = make_run(f"restart-{uuid4().hex[:8]}")
        storage.insert_surface_run(run.model_copy(update={"prompt_id": prompt.prompt_id, "run_index": index}))
    storage.insert_aux_call(job_id=job.job_id, task="出题", run=make_run(f"aux-{uuid4().hex[:8]}"))
    storage.upsert_job_snapshot(job.to_snapshot())
    done = finished_job()
    done.total_runs, done.completed_runs, done.spent_usd = 6, 6, 0.42
    storage.upsert_job_snapshot(done.to_snapshot())

    restored = {j.job_id: j for j in restore_registry(storage, known_surfaces={"s1"}).recent(limit=100)}
    back = restored[job.job_id]
    assert back.state is JobState.INTERRUPTED and (back.total_runs, back.completed_runs) == (3, 2)
    assert back.spent_usd == pytest.approx(3 * 0.0056)  # 两条回答 + 一笔出题
    assert back.started_at == job.started_at
    assert (restored[done.job_id].total_runs, restored[done.job_id].completed_runs) == (6, 6)


def test_report_lists_how_the_ais_write_the_name(client_and_job):
    """S9.2b(用户定):报告末尾列 AI 回答里最常见的写法,按次数,标出还没登记的。"""
    client, job, _ = client_and_job
    html = client.get(f"/jobs/{job.job_id}/report?lang=zh").text
    assert "AI 回答里写你的名字，最常见的几种写法" in html
    assert "下面是 AI 回答里出现过的你的品牌写法" in html
    assert "<td>极光CRM</td><td>12</td><td>已登记</td>" in html
    assert "<td>auroracrms</td><td>3</td><td>还没登记，下次可以加进别名</td>" in html
    en = client.get(f"/jobs/{job.job_id}/report?lang=en").text
    assert "How the AIs write your name" in en and "not registered" in en
    restored = DiagnosisJob.from_snapshot(job.to_snapshot())
    restored.load_report(job.report_payload())
    assert restored.spellings == job.spellings  # 进报告快照


def test_legs_that_stopped_early_are_explained_on_job_page_and_report(client_and_job):
    """S10.2(用户定「熔断要说清原因」):哪条腿提前停了、几次里几次没拿到回答、按码分组、平台原话、下一步;链到错误码说明。"""
    client, job, _ = client_and_job
    expected = ("s2 的 m2 提前停了：失败太多。 12 次尝试里 5 次没拿到有效回答："
                "3 次限流（平台要求放慢）、2 次拒答或空回答。 "
                "最后一条平台原话：429 Too Many Requests "
                "先看任务页的失败明细是哪一类：限流就调低并发或换时段；接口错误就等平台恢复；key / 型号停用就换。"
                "问题过去后点“接着跑”只补空槽位，已花的钱不重花。")
    report = client.get(f"/jobs/{job.job_id}/report?lang=zh").text
    assert "提前停的型号" in report and expected in report and "#FAILURE_RATE_EXCEEDED" in report
    assert "s1 的 m1" not in report.split("提前停的型号")[1].split("</div>")[0]  # 问完的那条不列
    job.state, job.phase = JobState.PARTIAL, "phase_partial"
    page = client.get(f"/jobs/{job.job_id}?lang=zh").text
    assert "提前停的型号" in page and expected in page
    en = client.get(f"/jobs/{job.job_id}/report?lang=en").text
    assert "Models that stopped early" in en and "3 rate-limited (platform asked us to slow down)" in en
    restored = DiagnosisJob.from_snapshot(job.to_snapshot())
    restored.load_report(job.report_payload())
    assert restored.stop_details == job.stop_details  # 进报告快照


def test_partial_job_can_resume_to_fill_gaps_and_raise_the_cap(monkeypatch):
    """S10.3(用户定 T7 ④):部分完成的单开放「接着跑」——只补空槽位(replay=False),可顺手提高费用上限(只能往上);
    任务页与首页都给入口;报告里提前停的型号带标记。"""
    runs: list = []
    app = _sync_app(monkeypatch, runs)
    client = TestClient(app)
    job = finished_job()
    job.state, job.phase = JobState.PARTIAL, "phase_partial"
    app.state.ctx.registry.add(job)
    page = client.get(f"/jobs/{job.job_id}?lang=zh").text
    assert "接着跑（只补没问完的）" in page and "提高费用上限" in page and "看报告" in page
    home = client.get("/?lang=zh").text
    assert "接着跑（只补没问完的）" in home and "看报告" in home
    report = client.get(f"/jobs/{job.job_id}/report?lang=zh").text
    assert "· m2 <span class=\"muted\">（提前停，没问完）</span>" in report and "· m1 <span" not in report
    before = job.fingerprint
    resp = client.post(f"/jobs/{job.job_id}/resume?lang=zh", data={"budget": "5.0"}, follow_redirects=False)
    assert resp.status_code == 303 and runs == [False]  # 补缺口,不是只重算
    assert job.budget_usd == 5.0 and job.fingerprint == before  # 上限不是口径,编号不变(用户 2026-11-12 定 B8)
    job.state = JobState.PARTIAL
    bad = client.post(f"/jobs/{job.job_id}/resume?lang=zh", data={"budget": "0.5"}, follow_redirects=False)
    assert "error=FORM_BAD_BUDGET" in bad.headers["location"] and job.budget_usd == 5.0 and runs == [False]
    assert "预算填得不对" in client.get(bad.headers["location"]).text
    for odd in ("nan", "inf"):  # 续跑提高上限同样不收 nan / inf(第三轮审核 A12)
        odd_resp = client.post(f"/jobs/{job.job_id}/resume?lang=zh", data={"budget": odd}, follow_redirects=False)
        assert "error=FORM_BAD_BUDGET" in odd_resp.headers["location"] and job.budget_usd == 5.0, odd
    job.state = JobState.DONE
    client.post(f"/jobs/{job.job_id}/resume?lang=zh", follow_redirects=False)
    assert runs == [False, True]  # 全部完成的单:重新生成报告,不提问


def test_drafting_account_problem_sends_the_user_back_home_with_the_credit_sentence(storage):
    """S11.1:出题时就撞上额度问题,不再是 500——回首页用同一套「充值」句子说明,出题花掉的钱已记账(走真库的账本)。"""
    from adapters.base import AdapterAccountError
    from engine.models import RunErrorType
    from tests.unit.conftest import TEST_DSN

    class BrokeAdapter(DummyAdapter):
        def ask(self, request):
            raise AdapterAccountError("Your credit balance is too low", error_type=RunErrorType.ACCOUNT_CREDIT,
                                      http_status=402, response_body="{}")

    app = create_app(call_stats=lambda brand=None: [], adapters={"s1": BrokeAdapter()}, dsn=TEST_DSN, evidence=REGISTRY,
                     job_runner=lambda **kw: None, calibration=None)
    client = TestClient(app)
    resp = client.post("/jobs?lang=zh", data={"brand_name": "极光CRM", "aliases": "", "website": "aurora-crm.com",
                                              "category": "CRM", "questions": "", "generate": "1"},
                       follow_redirects=False)
    assert resp.status_code == 303 and "error=ACCOUNT_CREDIT" in resp.headers["location"]
    page = client.get(resp.headers["location"]).text
    assert "S1（型号 m1）的 API 账户额度不足、欠费或到了花费上限" in page and "Your credit balance is too low" in page


def test_main_view_does_not_claim_it_can_describe_you_when_answers_mostly_failed():
    """第二轮:主视图「直接问起时能介绍你」也认低置信——说不准就说说不准,不说能、不说没测。"""
    from report.narrative import api_line_text
    from report.summary import ApiLine

    unsure_only = ApiLine(surface="s", api="S", unprompted=[], prompted=[("m1", None)])
    assert "说不准" in api_line_text(unsure_only, "zh") and "没测直接问起" not in api_line_text(unsure_only, "zh")
    mixed = ApiLine(surface="s", api="S", unprompted=[], prompted=[("m1", True), ("m2", None)])
    text = api_line_text(mixed, "zh")
    assert "能介绍你" in text and "另 1 个型号" in text and "说不准" in text
    assert "to tell" in api_line_text(unsure_only, "en")


def test_result_file_cards_are_complete_in_both_languages():
    """结果文件(summary.md)里的卡要完整:实验卡带依据、怎么验证、免责句;技术修复带出处(第二轮:原来只剩一句)。"""
    from diagnosis.findings import Stage
    from diagnosis.recommender import load_evidence_registry, recommend
    from engine.models import PromptIntent
    from report.i18n import MESSAGES
    from report.narrative import action_card_lines

    registry = load_evidence_registry()
    struct = next(r for r in recommend(registry, stage=Stage.RETRIEVAL, intent=PromptIntent.CATEGORY_DISCOVERY)
                  if r.evidence_id == "EVIDENCE_STRUCT_V1")
    robots = recommend(registry, stage=Stage.ACCESS, intent=PromptIntent.CATEGORY_DISCOVERY,
                       access_checks=frozenset({"robots_txt"}))[0]
    for lang in ("zh", "en"):
        t = MESSAGES[lang]
        card = "\n".join(action_card_lines(struct, lang))
        for piece in (struct.plain[lang], struct.verify[lang], t["card_disclaimer"], struct.sources[lang][0]):
            assert piece in card, (lang, piece)
        fix = "\n".join(action_card_lines(robots, lang))
        assert robots.plain[lang] in fix and robots.sources[lang][0] in fix and t["card_disclaimer"] not in fix


def test_other_name_official_sites_show_their_evidence_in_both_languages(monkeypatch):
    """名字不同的官网(第二轮,用户 10-28 定):A4 双向声明自动算、B3 只提示待勾选;百科只记说明。中英两版都写得出依据。"""
    from datetime import UTC, datetime

    from engine.models import BrandDomain, BrandDomainList, DomainEvidence, DomainStatus, DomainTier

    app = _sync_app(monkeypatch, [])
    job = finished_job()
    src = "https://aurora-crm.com/"
    job.adopt_domain_list(BrandDomainList(
        primary="aurora-crm.com", discovered_at=datetime(2026, 10, 29, tzinfo=UTC), public_suffix_list="test",
        domains=[
            BrandDomain(domain="aurora-group.com", tier=DomainTier.A4, status=DomainStatus.CONFIRMED,
                        bidirectional=True,
                        evidence=[DomainEvidence(kind="jsonld_other_name", source=src, detail="sameAs"),
                                  DomainEvidence(kind="back_link")]),
            BrandDomain(domain="aurora-shop.net", tier=DomainTier.B3, status=DomainStatus.UNCONFIRMED,
                        evidence=[DomainEvidence(kind="jsonld_other_name", source=src, detail="sameAs"),
                                  DomainEvidence(kind="other_name_no_back", source="https://aurora-shop.net/")]),
            BrandDomain(domain="aurora-outlet.org", tier=DomainTier.B3, status=DomainStatus.UNCONFIRMED,
                        evidence=[DomainEvidence(kind="jsonld_other_name", source=src, detail="sameAs"),
                                  DomainEvidence(kind="other_name_unreachable")]),
        ],
        notes=[DomainEvidence(kind="schema_other_name", source=src, detail="wikipedia.org")],
    ))
    app.state.ctx.registry.add(job)
    client = TestClient(app)
    zh = user_view_of(client.get(f"/jobs/{job.job_id}/report?lang=zh").text)
    for piece in ("aurora-group.com", "网址名和主站不同", "双向声明", "aurora-shop.net", "没有指回主站",
                  "aurora-outlet.org", "首页没打开", "两边互相承认", "百科、企业名录"):
        assert piece in zh, piece
    assert not any(token in zh for token in USER_VIEW_FORBIDDEN)
    en = user_view_of(client.get(f"/jobs/{job.job_id}/report?lang=en").text)
    for piece in ("different site name", "does not point back", "could not be opened", "both declare each other",
                  "encyclopedia or company directory"):
        assert piece in en, piece
    assert not any(token in en for token in USER_VIEW_FORBIDDEN_EN)


def test_confirm_page_says_page_checking_comes_on_top_of_the_estimate(client_and_job):
    """预估原来只算提问(第二轮审核 B14):提问前的准备算进去;提问后核对网页的时长开跑前不知道,写明上限、不在数里。"""
    from engine.page_check import BUDGET_S

    client, job, _ = client_and_job
    job.state = JobState.DRAFT
    zh = visible_text(client.get(f"/jobs/{job.job_id}/confirm?lang=zh").text)
    assert f"最多再要 {BUDGET_S // 60} 分钟" in zh and "包含提问前的准备" in zh
    en = visible_text(client.get(f"/jobs/{job.job_id}/confirm?lang=en").text)
    assert f"up to {BUDGET_S // 60} more minutes" in en


def test_step_two_cell_says_how_many_answers_did_not_search(client_and_job):
    """分母是回答次数,里面有 AI 没搜、凭记忆答的(原来写「30 次搜索里」不对):有就在同一格补一句,讲清这几次官网与
    别人的文章都影响不了(任务列表第四节,用户 2026-11-17 定稿)。夹具 s2 在 30 次里搜了 25 次。"""
    client, job, _ = client_and_job
    zh = user_view_of(client.get(f"/jobs/{job.job_id}/report?lang=zh").text)
    assert ("本次 30 次回答里，0 次（0%）AI 搜到了你的官网；其中 5 次 AI 没搜、凭记忆回答："
            "这几次你的官网和别人写你的文章都影响不了，只看 AI 记忆里有没有你") in zh
    assert zh.count("凭记忆回答") == 1  # 只在有没搜的那一格(s1 不公开搜索结果,写的是看不到)
    en = user_view_of(client.get(f"/jobs/{job.job_id}/report?lang=en").text)
    assert ("In 0 of 30 answers this time (0%), the AI's search turned up your site; in 5 of them the AI did not "
            "search and answered from memory") in en.replace("&#39;", "'")


def test_step_two_cell_adds_nothing_when_every_answer_searched():
    from diagnosis.generative_retrieval import diagnose_generative_retrieval
    from diagnosis.messages import render_msg
    from report.summary import _cell

    finding = diagnose_generative_retrieval(make_metric(6, 30), [2], None, None, rate(30, 30))
    text = render_msg(_cell(finding, "genret.presence").text, "zh", "plain")
    assert text == "本次 30 次回答里，6 次（20%）AI 搜到了你的官网"


def test_wrap_up_says_all_models_when_every_one_can_describe_you():
    """末尾那段话:说得准的型号全都能介绍你时写"都能",不写"5 个型号里 5 个";只测了一个型号时不数数。"""
    from report.narrative import wrap_up_text
    from report.summary import WrapUp

    def wrap(ok: int, total: int) -> WrapUp:
        return WrapUp(n_apis=1, n_models=total, n_prompts=1, prompted_ok=ok, prompted_total=total, prompted_unsure=0,
                      unprompted=None, best_unprompted=None, best_own_citation=None, best_third_citation=None,
                      access=None)

    assert "用户直接问起你时，5 个型号都能介绍你。" in wrap_up_text(wrap(5, 5), "zh", 3, None)
    assert "all 5 models can describe you." in wrap_up_text(wrap(5, 5), "en", 3, None)
    assert "用户直接问起你时，5 个型号里 3 个能介绍你。" in wrap_up_text(wrap(3, 5), "zh", 3, None)
    assert "3 of 5 models can describe you." in wrap_up_text(wrap(3, 5), "en", 3, None)
    assert "用户直接问起你时，这个型号能介绍你。" in wrap_up_text(wrap(1, 1), "zh", 3, None)
    assert "the model can describe you." in wrap_up_text(wrap(1, 1), "en", 3, None)
