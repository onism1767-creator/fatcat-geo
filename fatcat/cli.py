"""命令行入口:`python -m fatcat <命令>`。"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from fatcat import models
from fatcat.modules import ModuleError, load_modules
from fatcat.report import Sources, build, build_comparison, render, stamp_now
from fatcat.sources import butter, toast, weblite


def _models_sync() -> int:
    module = load_modules()["toast"]
    catalog = models.build_catalog(models.read_toast(module), module.commit())
    models.save_catalog(catalog)
    print(models.render_catalog(catalog))
    print(f"\n已写入 {models.CATALOG_FILE}")
    return 0


def _models_show() -> int:
    print(models.render_catalog(models.load_catalog()))
    return 0


def _models_check(strict: bool = False) -> int:
    modules = load_modules()
    stored = models.load_catalog()
    fresh = models.build_catalog(models.read_toast(modules["toast"]), modules["toast"].commit())
    diffs = models.catalog_drift(stored, fresh)
    id_map, skipped = models.load_id_map(), {}
    # 不在统一流程里的两张表:读得到就核,读不到(比如旧采样工具没有装它自己的环境)就照实说没核,不让整项检查停下
    for name, read, compare in (("potato", models.read_potato, models._compare_potato),
                                ("butter", models.read_butter, models._compare_butter)):
        if name not in modules:  # 这份安装里根本没有这个项目(发布的仓库不带旧采样工具):不核,也不提它
            continue
        try:
            diffs += compare(stored, read(modules[name]), id_map)
        except (ModuleError, KeyError) as exc:
            skipped[name] = str(exc)
    print(models.render_diffs(diffs, skipped, present=set(modules)))
    return 1 if (diffs if strict else models.in_flow(diffs)) else 0


def _evidence_check() -> int:
    from fatcat import evidence

    modules = load_modules()
    state = evidence.read(modules["toast"], modules["butter"])
    found = evidence.problems(state)
    print(evidence.render(state, found))
    return 1 if found else 0


def _sources() -> int:
    """现在手头有哪些结果能拿来出报告。"""
    modules = load_modules()
    print("Toast 库里的任务:")
    try:
        for job in toast.list_jobs(modules["toast"]):
            print(f"  {job['job_id']}  {job['state']}  {job['brand']}  {job['website']}  "
                  f"报告 {job['report_versions']} 版")
    except ModuleError as exc:
        print(f"  读不到:{exc}")
    print("Butter 的运行(新的在前,最多 12 个):")
    for run in butter.find_runs(modules["butter"].path / "out")[:12]:
        print(f"  {run['host']}  {run['run_id']}  改动 {run['change_items']} 条  {run['dir']}")
    return 0


def _report(args: argparse.Namespace) -> int:
    modules = load_modules()
    sources = Sources()
    if args.toast_job:
        sources.toast = toast.load_view(modules["toast"], args.toast_job)
    if args.butter_run:
        sources.butter = butter.load_run(Path(args.butter_run))
        workspace = Path(args.butter_workspace) if args.butter_workspace else modules["butter"].path / "workspace"
        sources.batches = butter.batches_for(workspace, sources.butter["run"].get("run_id") or "")
    if args.weblite:
        sources.weblite = weblite.load_bundle(Path(args.weblite))
    if args.compare:
        sources.compare = _load_compare(Path(args.compare))
    report = build(sources, args.lang, generated_at=stamp_now(),
                   allow_mixed=args.allow_mixed)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(report), encoding="utf-8")
    print(f"报告已写入 {out.resolve()}")
    for chapter in report.chapters:
        print(f"  {chapter.no:>2}. {chapter.title}  ({len(chapter.blocks)} 块)")
    return 0


def _load_compare(path: Path) -> dict:
    """改进工具 compare-toast 存下的对比结果。"""
    import json

    try:
        return dict(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError) as exc:
        raise ModuleError(f"读不了改前改后的对比结果 {path}:{exc}") from exc


def _compare_report(args: argparse.Namespace) -> int:
    """单独的改前改后对比报告:改之前一页、改之后一页,左右并排。只读存下来的对比结果,不问 AI、不花钱。"""
    report = build_comparison(_load_compare(Path(args.compare)), args.lang, generated_at=stamp_now(),
                              brand=args.brand)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(report), encoding="utf-8")
    print(f"对比报告已写入 {out.resolve()}")
    return 0


def _window_hints(stop_script: str) -> list[str]:
    """免安装包的黑色窗口里先说的几句,中英各一行。.bat 里写中文在别人的电脑上会乱码,所以由这里打印。"""
    return [
        "Your browser will open in a moment. Keep this window open while you use FatCat GEO.",
        "浏览器马上会自己打开。使用期间不要关闭这个窗口。",
        "Closing this window stops the entry page only. A measurement that is already running keeps going.",
        "关掉这个窗口只会停掉入口页，已经在跑的测量会继续。",
        f"To stop everything, run {stop_script}.",
        f"要全部停掉，请运行 {stop_script}。",
        "",
    ]


def _serve(args: argparse.Namespace) -> int:
    import uvicorn

    from fatcat.hub.app import create_app
    from fatcat.hub.backend import Backend
    from fatcat.keys import KeyStore
    from fatcat.models import load_catalog
    from fatcat.modules import ROOT

    runs = (Path(args.runs) if args.runs else ROOT / "runs").resolve()
    # 各家 key 的变量名以统一型号清单为准;测量工具的进程号和启动日志记在 runs/.tools 里(不进仓库)
    names = {row["id"]: row["key_env"] for row in load_catalog()["providers"]}
    keys = KeyStore(names, Path(args.env_file).resolve()) if args.env_file else KeyStore(names)
    app = create_app(runs, Backend(load_modules(), state_dir=runs / ".tools", keys=keys))
    url = f"http://127.0.0.1:{args.port}/"
    if args.stop_script:
        for line in _window_hints(args.stop_script):
            print(line)
    print(f"FatCat GEO: {url}  (this computer only; Ctrl+C or close this window to stop)")
    print(f"FatCat GEO 统一入口:{url}  (只有这台电脑能打开;按 Ctrl+C 或关掉这个窗口结束)")
    if args.open:  # 等网页起来再开浏览器
        import threading
        import webbrowser

        threading.Timer(1.5, webbrowser.open, args=(url,)).start()
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="warning")
    return 0


def _stop(args: argparse.Namespace) -> int:
    """停掉从入口启动的测量工具,再停自带的数据库。正在测量时都不停:停了那一单就断了。"""
    from fatcat.hub.backend import Backend
    from fatcat.hub.tools import bundled_database
    from fatcat.modules import ROOT

    runs = (Path(args.runs) if args.runs else ROOT / "runs").resolve()
    modules = load_modules()
    hub = Backend(modules, state_dir=runs / ".tools")
    database = bundled_database(modules["toast"])
    tool = hub.tool_status()
    for _ in range(8):  # 测量工具刚应答的头半秒,入口可能还没来得及记下它的进程号:等一等再认,不急着说「不是这里启动的」
        if tool["state"] != "running" or tool["ours"]:
            break
        time.sleep(0.5)
        tool = hub.tool_status()
    if tool["state"] == "running":
        if not tool["ours"]:
            print("The measurement tool is running but was not started from here, so it is left alone.")
            print("测量工具开着,但不是从这里启动的,这里不去关它。")
            return 1
        try:
            hub.tool_stop([], force=True)  # 草稿丢不丢由用户自己定:这是他明说要停的
            print("Measurement tool stopped. / 测量工具停了。")
        except ModuleError as exc:
            print("The measurement tool was NOT stopped. A running measurement is never interrupted; the reason is below.")
            print(f"测量工具没有停:{exc}")
            return 1
    else:
        print("The measurement tool was not running. / 测量工具本来就没有开着。")
    if database is not None:
        print(database.stop(runs / ".tools"))
    return 0


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):  # Windows 控制台默认不是 UTF-8,中文会乱
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="fatcat", description="FatCat GEO 统一入口")
    commands = parser.add_subparsers(dest="command", required=True)

    model_parser = commands.add_parser("models", help="统一型号清单")
    model_parser.add_argument(
        "action", choices=["sync", "show", "check"],
        help="sync:从 Toast 读出清单并存下;show:打印清单;check:核对统一清单和测量工具的声明,对不上退出码为 1"
             "(Potato、Butter 自己的型号表不在统一流程里,只列出来)",
    )
    model_parser.add_argument("--strict", action="store_true", help="check 时,不在统一流程里的那两张表对不上也算(退出码 1)")
    evidence_parser = commands.add_parser("evidence", help="证据表")
    evidence_parser.add_argument("action", choices=["check"], help="check:核对改进工具自带的那份复制件和测量工具的原件")
    commands.add_parser("sources", help="列出现在能拿来出报告的结果")
    report_parser = commands.add_parser("report", help="把几步的结果拼成一份长报告(一个 HTML 文件)")
    # 对外用前一个写法;后一个是内部代号的老写法,留着不让旧命令失效
    report_parser.add_argument("--measure-job", "--toast-job", dest="toast_job", metavar="ID", help="测量与诊断那一单的单号")
    report_parser.add_argument("--improve-run", "--butter-run", dest="butter_run", metavar="DIR", help="读网站那一次运行的文件夹")
    report_parser.add_argument("--improve-workspace", "--butter-workspace", dest="butter_workspace", metavar="DIR",
                               help="改进工具的工作区;不给就用它自己文件夹下的 workspace")
    report_parser.add_argument("--weblite", help="Quick Check 的证据包 zip")
    report_parser.add_argument("--compare", metavar="JSON", help="改前改后的对比结果(改进工具 compare-toast 存下的),进第 9 章")
    report_parser.add_argument("--lang", choices=["en", "zh"], default="en", help="报告语言,默认英文")
    report_parser.add_argument("--out", required=True, help="写到哪个 HTML 文件")
    report_parser.add_argument("--allow-mixed", action="store_true",
                               help="几份结果不是同一个网站也照样拼(只为看样子;报告开头会标明)")
    compare_parser = commands.add_parser("compare-report", help="单独的改前改后对比报告(一个 HTML 文件)")
    compare_parser.add_argument("--compare", required=True, metavar="JSON",
                                help="改前改后的对比结果(改进工具 compare-toast 存下的)")
    compare_parser.add_argument("--brand", help="品牌名,写进标题")
    compare_parser.add_argument("--lang", choices=["en", "zh"], default="en", help="报告语言,默认英文")
    compare_parser.add_argument("--out", required=True, help="写到哪个 HTML 文件")
    serve_parser = commands.add_parser("serve", help="打开统一入口的本机网页")
    serve_parser.add_argument("--port", type=int, default=8500)
    serve_parser.add_argument("--runs", help="项目存放的文件夹;不给就用本项目下的 runs")
    serve_parser.add_argument("--env-file", help="放 key 的 .env 文件;不给就用本项目文件夹下的 .env")
    serve_parser.add_argument("--open", action="store_true", help="启动后自动打开浏览器")
    serve_parser.add_argument("--stop-script", help="免安装包的启动脚本用:窗口里用中英两种语言提示怎么用、用哪个文件全部停掉")
    stop_parser = commands.add_parser("stop", help="停掉从入口启动的测量工具和自带的数据库(正在测量时不停)")
    stop_parser.add_argument("--runs", help="项目存放的文件夹;要和 serve 用的是同一个")
    args = parser.parse_args(argv)
    try:
        if args.command == "serve":
            return _serve(args)
        if args.command == "stop":
            return _stop(args)
        if args.command == "models":
            if args.action == "check":
                return _models_check(args.strict)
            return {"sync": _models_sync, "show": _models_show}[args.action]()
        if args.command == "evidence":
            return _evidence_check()
        if args.command == "sources":
            return _sources()
        if args.command == "compare-report":
            return _compare_report(args)
        return _report(args)
    except ModuleError as exc:
        print(f"出错:{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
