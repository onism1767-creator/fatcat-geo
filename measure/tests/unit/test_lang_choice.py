"""界面语言怎么定(产品文档 D49,取代 D16 的「默认英文」):地址里写明的最先;没有就用上次选的;
再没有,第一次打开看浏览器最想要的语言,中文给中文,其余给英文。选过一次就记住,统一入口用同一个 cookie 名。"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from report.app import create_app
from report.web import LANG_COOKIE, browser_lang
from tests.unit.test_report_page import REGISTRY, DummyAdapter


def _client() -> TestClient:
    app = create_app(call_stats=lambda brand=None: [], adapters={"s1": DummyAdapter()}, dsn="postgresql://unused",
                     evidence=REGISTRY, job_runner=lambda **kw: None, calibration=None)
    return TestClient(app)


def _lang_shown(client: TestClient, path: str = "/", **headers: str) -> str:
    html = client.get(path, headers=headers).text
    return "zh" if '<html lang="zh"' in html else "en" if '<html lang="en"' in html else html[:200]


@pytest.mark.parametrize(("header", "expected"), [
    ("zh-CN,zh;q=0.9,en;q=0.8", "zh"), ("zh-TW", "zh"), ("en;q=0.1, zh-CN", "zh"),
    ("en-US,en;q=0.9,zh-CN;q=0.8", "en"), ("zh;q=0.5, en;q=0.9", "en"), ("fr-FR,fr;q=0.9", "en"),
    ("zh;q=oops", "zh"), ("", "en"), (None, "en"),
])
def test_browser_language_reads_the_most_wanted_one(header: str | None, expected: str) -> None:
    assert browser_lang(header) == expected


def test_first_visit_follows_the_browser_language() -> None:
    assert _lang_shown(_client(), **{"accept-language": "zh-CN,zh;q=0.9,en;q=0.8"}) == "zh"
    assert _lang_shown(_client(), **{"accept-language": "en-US,en;q=0.9"}) == "en"
    assert _lang_shown(_client()) == "en"


def test_a_choice_in_the_address_wins_and_is_remembered() -> None:
    client = _client()
    chosen = client.get("/?lang=en", headers={"accept-language": "zh-CN"})
    assert '<html lang="en"' in chosen.text and f"{LANG_COOKIE}=en" in chosen.headers["set-cookie"]
    assert _lang_shown(client, **{"accept-language": "zh-CN"}) == "en"  # 记住了,不再看浏览器
    assert _lang_shown(client, "/?lang=zh") == "zh"
    assert _lang_shown(client, **{"accept-language": "en-US"}) == "zh"
    assert "set-cookie" not in client.get("/?lang=zh").headers  # 已经记着同一种,不重复写


def test_the_entry_page_choice_is_honoured_here() -> None:
    """统一入口记下的 cookie 浏览器也会带到这边来(同一个主机名,端口不同)。"""
    client = _client()
    client.cookies.set(LANG_COOKIE, "zh")
    assert _lang_shown(client, **{"accept-language": "en-US"}) == "zh"
    client.cookies.set(LANG_COOKIE, "nonsense")
    assert _lang_shown(client, **{"accept-language": "zh-CN"}) == "en"  # 认不出的值算英文
