"""下载结果文件(S8.4,产品文档 15.2「输出文件」):报告页一个按钮,从库里打包
prompts.csv / responses.jsonl / citations.csv /
brand-domains.json / summary.md;只读已存判定行;没完成的任务不给下;外来文字在数据文件里原样(不是网页,不转义)。"""

import csv
import io
import json
import zipfile
from datetime import UTC, datetime

from engine.models import BrandDomainList, BrandSpec, Target
from engine.observe import ObserveContext, observe, persist_observations
from engine.page_check import PageIndex
from report.jobs import DiagnosisJob
from tests.unit.test_report_page import finished_job
from tests.unit.test_response_page import ANSWER, _client, _run


def _prepared(storage):
    job = finished_job()
    job.domain_list = BrandDomainList(primary="aurora-crm.com", discovered_at=datetime(2026, 10, 14, tzinfo=UTC),
                                      public_suffix_list="t")
    prompt = job.prompts[0]
    storage.insert_prompt(prompt)
    runs = [_run(prompt.prompt_id, run_id="b1", index=1),
            _run(prompt.prompt_id, run_id="b2", index=2, text="别家更好。")]
    for run in runs:
        storage.insert_surface_run(run)
    context = ObserveContext(competitors=[], pages=PageIndex())
    persist_observations(storage, [observe(run, job.brand, context) for run in runs])
    return job


def test_bundle_has_the_five_files_built_from_the_database(storage):
    job = _prepared(storage)
    client = _client(job)
    resp = client.get(f"/jobs/{job.job_id}/download?lang=zh")
    assert resp.status_code == 200 and resp.headers["content-type"] == "application/zip"
    assert resp.headers["content-disposition"].startswith(f'attachment; filename="geo-{job.job_id}.zip"')
    archive = zipfile.ZipFile(io.BytesIO(resp.content))
    assert set(archive.namelist()) == {"prompts.csv", "responses.jsonl", "citations.csv", "brand-domains.json",
                                       "summary.md"}

    prompts = list(csv.reader(io.StringIO(archive.read("prompts.csv").decode("utf-8-sig"))))
    assert prompts[0] == ["no", "prompt_id", "intent", "origin", "locale", "text"]
    assert prompts[1][0] == "1" and prompts[1][2] == "category_discovery" and "CRM" in prompts[1][5]

    records = [json.loads(line) for line in archive.read("responses.jsonl").decode("utf-8").splitlines()]
    by_id = {r["run_id"]: r for r in records}
    assert set(by_id) == {"b1", "b2"} and by_id["b1"]["ai"] == "S1 · m1" and by_id["b1"]["prompt_no"] == 1
    assert by_id["b1"]["answer_text"] == ANSWER and "raw_payload" not in by_id["b1"]  # 原文照放,不含平台原始返回
    assert by_id["b1"]["judgements"]["mentioned"] is True
    assert by_id["b1"]["judgements"]["excerpt"] == "极光CRM 适合中小团队 <script>alert(1)</script>"  # 数据文件不转义
    assert by_id["b1"]["judgements"]["cited_brand_domains"] == ["aurora-crm.com"]
    assert by_id["b2"]["judgements"]["mentioned"] is False and by_id["b2"]["judgements"]["excerpt"] is None
    assert by_id["b1"]["judgements"]["detectors"]["brand_mention_rules"] == 3
    assert by_id["b1"]["timestamp"] == "2026-10-14T03:04:00+00:00"  # 原始数据一律 UTC(带时区,不改)

    cites = list(csv.reader(io.StringIO(archive.read("citations.csv").decode("utf-8-sig"))))
    assert cites[0][:6] == ["run_id", "prompt_no", "run_index", "ai", "position", "url"]
    own = [row for row in cites[1:] if row[5] == "https://www.aurora-crm.com/pricing" and row[0] == "b1"]
    assert own and own[0][8] == "OWN_SITE"
    third = [row for row in cites[1:] if row[5] == "https://review.test/best-crm" and row[0] == "b1"]
    assert third and third[0][8] == "NOT_OBSERVABLE" and third[0][10] == "NOT_ATTEMPTED"

    domains = json.loads(archive.read("brand-domains.json").decode("utf-8"))
    assert domains["brand"]["name"] == "极光CRM" and domains["list"]["primary"] == "aurora-crm.com"

    summary = archive.read("summary.md").decode("utf-8")
    assert summary.startswith("# 极光CRM AI 可见度报告") and "## 这次是怎么测的" in summary
    assert "我们向 2 个型号问了 1 道题，每题问 3 次" in summary and "S1 · m1" in summary
    # 和网页一样:当地时间 + 时区
    assert "测试从 2026-08-24 09:00 UTC+8 开始，到 2026-08-24 09:30 UTC+8 结束。" in summary
    assert "这次用的是低档：每道题问 3 次，“提到你”按你的名字和别名精确匹配（整词）" in summary  # S9.1
    assert "## AI 回答里写你的名字，最常见的几种写法" in summary and "- auroracrms · 3 · 还没登记" in summary  # S9.2b
    assert "## 提前停的型号" in summary and "s2 的 m2 提前停了：失败太多。" in summary  # S10.2
    assert "## 各 AI 一句话" in summary and "## 建议先做" in summary and "## 文件说明" in summary
    assert "竞品提及对比（AI 回答里提到谁更多）：你 12/30 · 竞品甲 20/30（比你多）" in summary
    assert "提到你的 18 句话里：正面 1（6%）、中性 9（50%）、负面 8（44%）" in summary

    en = _client(job).get(f"/jobs/{job.job_id}/download?lang=en")
    assert "## How this was measured" in zipfile.ZipFile(io.BytesIO(en.content)).read("summary.md").decode("utf-8")


def test_summary_names_the_judges_and_where_they_fall_short(storage):
    """BR6:结果文件和报告页说一样的话。"""
    job = finished_job()
    job.domain_list = BrandDomainList(primary="aurora-crm.com", discovered_at=datetime(2026, 10, 14, tzinfo=UTC),
                                      public_suffix_list="t")
    client = _client(job)

    def summary() -> str:
        resp = client.get(f"/jobs/{job.job_id}/download?lang=zh")
        return zipfile.ZipFile(io.BytesIO(resp.content)).read("summary.md").decode("utf-8")

    job.sampling = job.sampling.model_copy(update={
        "judge_targets": [Target(surface="s1", model="m1"), Target(surface="s2", model="m2")], "n_own_vendor": 2})
    text = summary()
    reminder = "进行结论判断的时候测量和判断使用了同一家 AI，结论可能存在偏差。"
    assert "AI 裁判是 S1 · m1、s2 · m2。" in text
    assert text.count(reminder) == 1 and text.index(reminder) < text.index("## 各 AI 一句话")  # 结果前,只一次
    job.sampling = job.sampling.model_copy(update={"judge_targets": [], "n_own_vendor": 0, "no_judge": ["S9"]})
    text = summary()
    assert "S9 无法进行 AI 判断，这次测量没有 AI 裁判" in text and "AI 裁判是" not in text and reminder not in text


def test_summary_keeps_the_two_spots_the_improve_tool_reads_by_machine(storage):
    """汇总文件里有两处是改进工具机器读的,改措辞、改标点时不能动(2026-11-28 改文案时动过一次,当场改回):
    一,带灯的行按半角分号拆成一格一格(butter/sources.py 的 parse_toast_summary);
    二,测量方法版本按"方法版本 0.4.x / Method version 0.4.x"取(butter/measure/toast.py 的 _METHOD)。"""
    import re

    job = finished_job()
    job.domain_list = BrandDomainList(primary="aurora-crm.com", discovered_at=datetime(2026, 10, 14, tzinfo=UTC),
                                      public_suffix_list="t")
    lights = ("🟢", "🟡", "🔴", "⚪")
    for lang in ("zh", "en"):
        resp = _client(job).get(f"/jobs/{job.job_id}/download?lang={lang}")
        summary = zipfile.ZipFile(io.BytesIO(resp.content)).read("summary.md").decode("utf-8")
        version = re.search(r"(?:方法版本|Method version)\s*([0-9][0-9.]*)", summary)
        assert version is not None and version.group(1) == job.sampling.method_version, lang
        rows = [line for line in summary.splitlines()
                if line.startswith("- ") and sum(line.count(mark) for mark in lights) >= 2]
        assert rows, lang  # 夹具里每个型号至少两步有灯
        for row in rows:
            cells = [cell for cell in row.split(";") if any(mark in cell for mark in lights)]
            assert len(cells) == sum(row.count(mark) for mark in lights), (lang, row)  # 一格一个灯
            assert "；" not in row, (lang, row)


def test_bundle_is_only_for_finished_jobs(storage):
    draft = DiagnosisJob(brand=BrandSpec(name="X", domains=["x.com"]), website="https://x.com", category="c",
                         locale="zh-CN", candidates=[], competitors_suggested=[])
    client = _client(draft)
    resp = client.get(f"/jobs/{draft.job_id}/download", follow_redirects=False)
    assert resp.status_code == 303 and resp.headers["location"].startswith(f"/jobs/{draft.job_id}")  # 回任务页
    assert client.get("/jobs/unknown/download").status_code == 404


def test_csv_cells_that_look_like_formulas_are_neutralised():
    """审核发现(2026-10-14):题目 / 回答 / 链接是外来文字,以 = + - @ 开头会被表格软件当公式执行(CSV 注入)。"""
    from report.export import _csv

    rows = [["=HYPERLINK(\"x\")", "+1", "-1", "@a", "\tb", "ok", 5, ""]]
    text = _csv(["a", "b", "c", "d", "e", "f", "g", "h"], rows).decode("utf-8-sig")
    parsed = list(csv.reader(io.StringIO(text)))
    assert parsed[1] == ["'=HYPERLINK(\"x\")", "'+1", "'-1", "'@a", "'\tb", "ok", "5", ""]


def test_download_filename_escapes_the_brand_name():
    from report.export import content_disposition

    job = finished_job()
    job.brand = BrandSpec(name="A/B CRM", domains=["ab.test"])
    header = content_disposition(job)
    assert header.startswith(f'attachment; filename="geo-{job.job_id}.zip"; filename*=UTF-8\'\'geo-A%2FB%20CRM-')
