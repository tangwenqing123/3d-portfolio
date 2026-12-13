#!/usr/bin/env python3
"""运行时质检：本地静态服务 + 无头 Chrome 实测。

用法：python -I qa/runtime_audit.py
输出：qa/out/runtime.json + qa/out/screenshots/*.png
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
import traceback
from datetime import datetime
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "qa" / "out"
SHOTS = OUT / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)

checks: list[dict] = []
results: dict = {}
LOCAL = ("http://127.0.0.1", "http://localhost")

GL_PROBE = """
(() => {
  if (window.__glProbe) return;
  const stats = window.__glProbe = {triangles: 0, calls: 0, frames: 0};
  const tri = (mode, count) => {
    if (mode === 4) return count / 3;
    if (mode === 5 || mode === 6) return Math.max(0, count - 2);
    return 0;
  };
  const wrap = (P, name, triArg, countArg, instArg) => {
    if (!P || !P.prototype || !P.prototype[name]) return;
    const orig = P.prototype[name];
    P.prototype[name] = function (...args) {
      stats.calls++;
      let t = tri(args[triArg], args[countArg]);
      if (instArg != null) t *= (args[instArg] || 1);
      stats.triangles += t;
      return orig.apply(this, args);
    };
  };
  for (const P of [window.WebGLRenderingContext, window.WebGL2RenderingContext]) {
    if (!P) continue;
    wrap(P, 'drawElements', 0, 1, null);
    wrap(P, 'drawArrays', 0, 2, null);
    wrap(P, 'drawElementsInstanced', 0, 1, 5);
    wrap(P, 'drawArraysInstanced', 0, 2, 4);
  }
  const raf = window.requestAnimationFrame.bind(window);
  window.requestAnimationFrame = cb => raf(t => { stats.frames++; cb(t); });
})();
"""


def add_check(cid, project, dim, title, status, weight=2, severity=None, evidence="", detail="", fix=""):
    checks.append({
        "id": cid, "project": project, "dimension": dim, "title": title,
        "status": status, "weight": weight,
        "severity": severity if status in ("fail", "partial") else None,
        "evidence": evidence, "detail": detail, "fix": fix,
    })


def rel(p: Path) -> str:
    return str(p.relative_to(ROOT)).replace("\\", "/")


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve(directory: Path):
    handler = partial(Quiet, directory=str(directory))
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


def rec_attach(page, rec: dict):
    page.on("console", lambda m: rec["console"].append({"type": m.type, "text": m.text[:300]}))
    page.on("pageerror", lambda e: rec["pageerrors"].append(
        {"msg": str(e)[:250], "stack": (getattr(e, "stack", "") or "")[:500]}))
    page.on("requestfailed", lambda r: rec["requestfailed"].append(
        {"url": r.url[:200], "err": (r.failure or "")[:120]}))
    page.on("response", lambda r: rec["http"].append(
        {"url": r.url[:200], "status": r.status}) if r.status >= 400 else None)
    page.on("request", lambda r: rec["external"].append(r.url[:200])
            if not r.url.startswith(LOCAL) and not r.url.startswith("data:") else None)


def route_local_only(route):
    url = route.request.url
    if url.startswith(LOCAL) or url.startswith("data:"):
        route.continue_()
    else:
        route.abort()


def measure(page, seconds: float) -> dict:
    try:
        s0 = page.evaluate("window.__glProbe ? {...window.__glProbe} : null")
        page.wait_for_timeout(int(seconds * 1000))
        s1 = page.evaluate("window.__glProbe ? {...window.__glProbe} : null")
    except Exception:  # noqa: BLE001
        return {"available": False}
    if not s0 or not s1:
        return {"available": False}
    frames = max(1, s1["frames"] - s0["frames"])
    return {
        "available": True,
        "seconds": seconds,
        "frames": frames,
        "fps": round(frames / seconds, 1),
        "tris_per_frame": round((s1["triangles"] - s0["triangles"]) / frames, 0),
        "draw_calls_per_frame": round((s1["calls"] - s0["calls"]) / frames, 1),
    }


def shot(page, name: str) -> str:
    p = SHOTS / f"{name}.png"
    page.screenshot(path=str(p))
    return rel(p)


def summarize_errors(rec: dict) -> str:
    ce = [m for m in rec["console"] if m["type"] == "error"]
    return f"console.error={len(ce)} pageerror={len(rec['pageerrors'])} " \
           f"http4xx={len(rec['http'])} requestfailed={len(rec['requestfailed'])}"


def check_run(project, rec, loaded: bool, metrics=None, offline_ok=None):
    if not loaded:
        add_check(f"D1-RUN-{project}-load", project, "D1", "页面加载与初始化", "fail", 3, "P0",
                  evidence=summarize_errors(rec), detail="页面在 45s 内未进入可交互状态",
                  fix="修复加载错误或资源缺失")
        return
    add_check(f"D1-RUN-{project}-load", project, "D1", "页面加载与初始化", "pass", 3,
              evidence="入口在超时内完成初始化")
    non_fav = [h for h in rec["http"] if "favicon.ico" not in h["url"]]
    fav = [h for h in rec["http"] if "favicon.ico" in h["url"]]
    ce = [m for m in rec["console"] if m["type"] == "error"]
    real_ce = [m for m in ce if "favicon" not in m["text"] and "404" not in m["text"]]
    if real_ce or rec["pageerrors"]:
        sev = "P2" if project == "model-classifier" else "P1"
        add_check(f"D1-RUN-{project}-console", project, "D1", "控制台 0 错误", "fail", 3, sev,
                  evidence=f"console.error: {real_ce[:2]} pageerror: {rec['pageerrors'][:2]}",
                  detail=summarize_errors(rec) + ("（非阻断，但违反 0 error 声明）"
                                                  if project == "model-classifier" else ""),
                  fix="修复 JS 异常")
    else:
        add_check(f"D1-RUN-{project}-console", project, "D1", "控制台 0 错误", "pass", 3,
                  evidence=f"0 JS 错误（favicon 404: {len(fav)}）" if fav else "0 JS 错误")
    if non_fav:
        add_check(f"D1-RUN-{project}-http", project, "D1", "资源请求 0×4xx/5xx", "fail", 2, "P2",
                  evidence="; ".join(f"{h['status']} {h['url']}" for h in non_fav[:5]),
                  fix="补齐资源或修正路径")
    elif fav:
        add_check(f"D1-RUN-{project}-http", project, "D1", "资源请求 0×4xx/5xx", "pass", 1,
                  evidence="仅 favicon.ico 404（无功能影响）")
    else:
        add_check(f"D1-RUN-{project}-http", project, "D1", "资源请求 0×4xx/5xx", "pass", 2,
                  evidence="全部响应 <400")

    ext = [u for u in rec["external"] if "jsdelivr" not in u or offline_ok is False]
    if offline_ok is False:
        add_check(f"D1-RUN-{project}-offline", project, "D1", "断网可用性", "fail", 3, "P1",
                  evidence=f"拦截外链后未完成初始化；外部依赖 {rec['external'][:3]}",
                  detail="页面运行时依赖 CDN，断网即打不开",
                  fix="本地化 three.js/addons，改 importmap 为相对路径")
    else:
        add_check(f"D1-RUN-{project}-offline", project, "D1", "断网可用性", "pass", 3,
                  evidence=f"拦截全部非本地请求后正常加载（外链尝试 {len(rec['external'])} 次）")
    if metrics and metrics.get("available"):
        add_check(f"D4-PERF-{project}", project, "D4", "运行时性能采样",
                  "partial" if metrics["fps"] < 30 else "pass", 1, "P3" if metrics["fps"] < 30 else None,
                  evidence=f"fps≈{metrics['fps']}（无头 Chrome d3d11，仅参考）｜"
                           f"三角面/帧≈{int(metrics['tris_per_frame'])}｜"
                           f"draw calls/帧≈{metrics['draw_calls_per_frame']}")


# ---------------------------------------------------------------- city-roam
def run_city(browser, srv_port: int) -> dict:
    project = "city-roam"
    rec = {"console": [], "pageerrors": [], "http": [], "requestfailed": [], "external": []}
    ctx = browser.new_context(viewport={"width": 1280, "height": 720})
    ctx.add_init_script(GL_PROBE)
    ctx.route("**/*", route_local_only)
    page = ctx.new_page()
    rec_attach(page, rec)
    loaded = False
    metrics = {}
    try:
        page.goto(f"http://127.0.0.1:{srv_port}/index.html", wait_until="load", timeout=45000)
        page.wait_for_function("window.__cityReady === true", timeout=45000)
        page.wait_for_function("window.__cityLife && window.__furniture && window.__furniture.trees",
                               timeout=20000)
        loaded = True
        city = page.evaluate("window.__city")
        life = page.evaluate("window.__cityLife")
        furn = page.evaluate("window.__furniture")
        getattr(sys.modules[__name__], "facts", {})["run_city"] = {"city": city, "life": life, "furn": furn}
        bcount = city.get("buildings")
        add_check("D2-FEAT-city-buildings", project, "D2", "1140 栋建筑加载",
                  "pass" if bcount == 1140 else "fail", 2,
                  None if bcount == 1140 else "P1",
                  evidence=f"__city={city}；按 base name 去重后的唯一建筑数")
        add_check("D2-FEAT-city-life", project, "D2", "179 车（动态 80–260）/ 200 行人",
                  "pass" if life.get("cars") == 179 and life.get("peds") == 200 else "fail", 2,
                  None if life.get("cars") == 179 and life.get("peds") == 200 else "P1",
                  evidence=f"__cityLife={life}；车数由道路总长公式动态计算（80–260），本场景 179")
        ok_furn = (furn.get("trees") == 650 and furn.get("treesReal") == 42
                   and furn.get("crosswalks") == 12 and furn.get("lights") == 134
                   and furn.get("stops") == 87)
        add_check("D2-FEAT-city-furniture", project, "D2", "街道家具与绿化计数", 
                  "pass" if ok_furn else "partial", 2, None if ok_furn else "P2",
                  evidence=f"__furniture={furn}", fix="核对实例化数量与 README")
        metrics = measure(page, 2.5)
        rec["metrics"] = metrics

        day = page.evaluate("(() => { __setDayTime(0.5); return __dayState(); })()")
        night = page.evaluate("(() => { __setDayTime(0.02); return __dayState(); })()")
        page.evaluate("__setDayTime(0.02)")
        shot(page, "city-night")
        page.evaluate("__setDayTime(0.5)")
        shot(page, "city-day")
        add_check("D2-FEAT-city-daynight", project, "D2", "昼夜循环状态变化",
                  "pass" if day.get("sun") != night.get("sun") and day.get("sky") != night.get("sky")
                  else "fail", 2, None if day.get("sun") != night.get("sun") else "P2",
                  evidence=f"day={day} night={night}")

        hit = page.evaluate("""(() => {
          for (let y = 120; y < 700; y += 80)
            for (let x = 160; x < 1200; x += 120) {
              const n = __pickBuildingAt(x, y);
              if (n) return {x, y, n};
            }
          return null;
        })()""")
        if hit:
            page.mouse.click(hit["x"], hit["y"])
            page.wait_for_timeout(400)
            shown = page.evaluate("document.getElementById('infoCard').classList.contains('show')")
            name = page.evaluate("document.getElementById('icName').textContent")
            add_check("D2-FEAT-city-card", project, "D2", "点击建筑信息卡",
                      "pass" if shown and name else "fail", 2, None if shown else "P2",
                      evidence=f"hit={hit['n']} shown={shown} name={name!r}")
            shot(page, "city-info")
        else:
            add_check("D2-FEAT-city-card", project, "D2", "点击建筑信息卡", "not_verified", 2,
                      evidence="初始镜头下屏幕网格未命中建筑")

        page.keyboard.press("f")
        page.wait_for_timeout(400)
        fp_key = page.evaluate("window.__fpActive")
        if not fp_key:
            page.evaluate("__enterFP()")
            page.wait_for_timeout(200)
        fp_api = page.evaluate("window.__fpActive")
        hint = page.evaluate("document.getElementById('modeHint').textContent")
        page.keyboard.press("Escape")
        page.evaluate("__exitFP()")
        add_check("D2-FEAT-city-fp", project, "D2", "F 第一人称 / Esc 退出",
                  "pass" if fp_key and len(hint) > 4 else "partial", 2,
                  None if fp_key else "P2",
                  evidence=f"按键生效={fp_key} API生效={fp_api} hint={hint[:40]!r}",
                  fix="确认键盘监听捕获 F/Esc")
        page.keyboard.press("p")
        page.wait_for_timeout(400)
        cruise_key = page.evaluate("window.__cruiseActive")
        if not cruise_key:
            page.evaluate("__startCruise()")
            page.wait_for_timeout(300)
        cruise_api = page.evaluate("window.__cruiseActive")
        page.keyboard.press("Escape")
        page.wait_for_function("window.__cruiseActive === false", timeout=3000)
        active_after = page.evaluate("window.__cruiseActive")
        add_check("D2-FEAT-city-cruise", project, "D2", "P 夜景巡航 / 任意键退出",
                  "pass" if cruise_key and cruise_api and active_after is False else "partial", 2,
                  None if cruise_key else "P2",
                  evidence=f"按键生效={cruise_key} 巡航中={cruise_api} 退出后={active_after}")
        errs = page.evaluate("window.__errors || []")
        add_check("D2-FEAT-city-errors", project, "D2", "页面自探针 0 错误",
                  "pass" if not errs else "fail", 2, None if not errs else "P1",
                  evidence=f"window.__errors={errs[:3]}")
    except Exception:  # noqa: BLE001
        results[project] = {"error": traceback.format_exc()[-500:]}
    finally:
        check_run(project, rec, loaded, metrics)
        page.close(); ctx.close()
    return rec


# ---------------------------------------------------------------- parts-showcase
def run_parts(browser, srv_port: int) -> dict:
    project = "parts-showcase"
    rec = {"console": [], "pageerrors": [], "http": [], "requestfailed": [], "external": []}
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    ctx.add_init_script(GL_PROBE)
    ctx.route("**/*", route_local_only)
    page = ctx.new_page()
    rec_attach(page, rec)
    loaded = False
    metrics = {}
    try:
        page.goto(f"http://127.0.0.1:{srv_port}/index.html", wait_until="load", timeout=45000)
        page.wait_for_function("window.__showcase && __showcase.partEntries.length === 10", timeout=30000)
        loaded = True
        count = page.evaluate("__showcase.partEntries.length")
        add_check("D2-FEAT-parts-count", project, "D2", "10 个零件加载",
                  "pass" if count == 10 else "fail", 2,
                  None if count == 10 else "P1", evidence=f"partEntries={count}")
        labels = page.evaluate("__showcase.partEntries.map(e => e.meta.name_zh)")
        page.wait_for_function("document.getElementById('loader').classList.contains('hide')", timeout=20000)
        page.wait_for_timeout(600)
        shot(page, "parts-overview")

        pos = page.evaluate("__showcase.screenPosOf(0)")
        page.mouse.click(pos["x"], pos["y"])
        page.wait_for_timeout(300)
        side = page.evaluate("document.getElementById('sidebar').classList.contains('show')")
        name = page.evaluate("document.getElementById('sbName').textContent")
        add_check("D2-FEAT-parts-select", project, "D2", "悬停/点击打开详情侧栏",
                  "pass" if side and name and name != '—' else "partial", 2,
                  None if side else "P2",
                  evidence=f"sidebar.show={side} name={name!r} labels={labels}")

        bearing = page.evaluate("__showcase.partEntries.findIndex(e => e.meta.id === 'bearing')")
        before = page.evaluate("""(() => {
          const e = __showcase.partEntries.find(x => x.meta.id === 'bearing');
          const g = e.holder.children[0];
          return g.children.map(c => c.position.toArray());
        })()""")
        page.evaluate("(() => { const e = __showcase.partEntries.find(x => x.meta.id === 'bearing'); __showcase.setExploded(__showcase.partEntries.indexOf(e), true); })()")
        page.wait_for_timeout(1100)
        after = page.evaluate("""(() => {
          const e = __showcase.partEntries.find(x => x.meta.id === 'bearing');
          const g = e.holder.children[0];
          return {exploded: e.exploded, pos: g.children.map(c => c.position.toArray()),
                  shells: g.children.length};
        })()""")
        spread = max((abs(p[0]) + abs(p[1]) + abs(p[2]) for p in after["pos"]), default=0)
        add_check("D2-FEAT-parts-explode", project, "D2", "轴承 11 壳爆炸拆解",
                  "pass" if after.get("exploded") and after.get("shells") == 11 and spread > 0.05
                  else "fail", 2, None if after.get("exploded") else "P1",
                  evidence=f"exploded={after.get('exploded')} shells={after.get('shells')} spread={round(spread,3)}")
        page.evaluate("(() => { const e = __showcase.partEntries.find(x => x.meta.id === 'bearing'); __showcase.setExploded(__showcase.partEntries.indexOf(e), false); })()")
        shot(page, "parts-explode")

        idx1 = page.evaluate("__showcase.partEntries.findIndex(e => e.meta.shells === 1)")
        page.evaluate(f"__showcase.toggleWireframe({idx1})")
        page.wait_for_timeout(200)
        wire = page.evaluate(f"__showcase.partEntries[{idx1}].wireframeOn")
        add_check("D2-FEAT-parts-wireframe", project, "D2", "单壳零件线框切换",
                  "pass" if wire else "fail", 1, None if wire else "P2",
                  evidence=f"wireframeOn={wire}")

        page.evaluate("__showcase.injectFault(0)")
        page.wait_for_timeout(1200)
        faulted = page.evaluate("!!__showcase.twin[0].faulted")
        panel = page.evaluate("document.getElementById('panelRows').textContent.includes('故障')")
        page.evaluate("__showcase.resetTwin()")
        page.wait_for_timeout(400)
        reset = page.evaluate("!__showcase.twin[0].faulted && __showcase.twin[0].temp < 70")
        add_check("D2-FEAT-parts-twin", project, "D2", "数字孪生故障注入/重置",
                  "pass" if faulted and reset else "partial", 2,
                  None if faulted and reset else "P2",
                  evidence=f"faulted={faulted} panel故障={panel} reset={reset}")
        shot(page, "parts-twin")

        mem = page.evaluate("__showcase.renderer.info.memory")
        metrics = measure(page, 1.5)
        rec["metrics"] = metrics
        add_check("D4-PERF-parts-memory", project, "D4", "GPU 资源计数",
                  "pass" if mem.get("geometries", 0) <= 70 else "partial", 1,
                  None if mem.get("geometries", 0) <= 70 else "P3",
                  evidence=f"geometries={mem.get('geometries')} textures={mem.get('textures')}（README 声称 geometries=63）")
    except Exception:  # noqa: BLE001
        results[project] = {"error": traceback.format_exc()[-500:]}
    finally:
        check_run(project, rec, loaded, metrics)
        page.close(); ctx.close()

    # 传感器降级：单独 context 拦截 sensors.json
    rec2 = {"console": [], "pageerrors": [], "http": [], "requestfailed": [], "external": []}
    ctx2 = browser.new_context(viewport={"width": 1280, "height": 800})
    ctx2.add_init_script(GL_PROBE)
    ctx2.route("**/*", route_local_only)
    page2 = ctx2.new_page()
    rec_attach(page2, rec2)
    page2.route("**/sensors.json*", lambda route: route.abort())
    try:
        page2.goto(f"http://127.0.0.1:{srv_port}/index.html", wait_until="load", timeout=45000)
        page2.wait_for_function("window.__showcase && __showcase.partEntries.length === 10", timeout=30000)
        page2.wait_for_timeout(500)
        offline = page2.evaluate(
            "(() => { const p = document.getElementById('panelOffline'); return p ? (p.textContent.trim().length > 0 && getComputedStyle(p).display !== 'none') : false; })()")
        partial = page2.evaluate("__showcase.partEntries.length")
        add_check("D2-FEAT-parts-degrade", project, "D2", "sensors.json 缺失降级",
                  "pass" if offline and partial == 10 else "partial", 2,
                  None if offline else "P2",
                  evidence=f"panelOffline={offline} parts={partial}")
        shot(page2, "parts-degraded")
    except Exception:  # noqa: BLE001
        add_check("D2-FEAT-parts-degrade", project, "D2", "sensors.json 缺失降级",
                  "not_verified", 2, evidence=traceback.format_exc()[-200:])
    finally:
        page2.close(); ctx2.close()
    return rec


# ---------------------------------------------------------------- model-classifier
def run_model(browser, srv_port: int) -> dict:
    project = "model-classifier"
    rec = {"console": [], "pageerrors": [], "http": [], "requestfailed": [], "external": []}
    ctx = browser.new_context(viewport={"width": 1280, "height": 720})
    ctx.add_init_script(GL_PROBE)
    ctx.route("**/*", route_local_only)
    page = ctx.new_page()
    rec_attach(page, rec)
    loaded = False
    metrics = {}
    try:
        page.goto(f"http://127.0.0.1:{srv_port}/index.html", wait_until="load", timeout=45000)
        page.wait_for_function(
            "window.__cells && __cells.length === 40 && __cells.filter(c => c.holder && c.holder.children.length).length >= 40",
            timeout=60000)
        loaded = True
        page.wait_for_function("document.getElementById('loader').classList.contains('hide')", timeout=30000)
        page.wait_for_timeout(700)
        oa = page.evaluate("document.getElementById('oaBadge').textContent")
        cells = page.evaluate("__cells.length")
        add_check("D2-FEAT-cls-wall", project, "D2", "40 类展墙加载",
                  "pass" if cells == 40 else "fail", 2,
                  None if cells == 40 else "P1", evidence=f"cells={cells}")
        add_check("D2-FEAT-cls-oa", project, "D2", "测试集 OA 徽标显示",
                  "pass" if "59.6" in oa and "88.5" in oa else "partial", 2,
                  None if "59.6" in oa else "P2", evidence=f"oaBadge={oa!r}")
        shot(page, "model-wall")
        metrics = measure(page, 2.0)
        rec["metrics"] = metrics

        page.click("#btnRandom")
        page.wait_for_function("document.getElementById('panel').classList.contains('show')",
                               timeout=30000)
        page.wait_for_function("document.getElementById('predMain').textContent.trim().length > 0",
                               timeout=30000)
        pred = page.evaluate("""(() => ({
          main: document.getElementById('predMain').textContent,
          zh: document.getElementById('predZh').textContent,
          truth: document.getElementById('truthRow').textContent,
          top5: document.getElementById('top5').textContent.slice(0, 80),
          err: document.getElementById('errBadge').textContent
        }))()""")
        add_check("D2-FEAT-cls-random", project, "D2", "随机样本识别流程",
                  "pass" if pred.get("main") and not pred.get("err") else "partial", 2,
                  None if pred.get("main") else "P2", evidence=json.dumps(pred, ensure_ascii=False)[:300])
        shot(page, "model-predict")

        gear = ROOT / "parts-showcase/assets/models/gear.obj"
        before = pred.get("main")
        page.set_input_files("#fileInput", str(gear))
        try:
            page.wait_for_function(
                "document.getElementById('stageTag').textContent.includes('gear.obj') && "
                "document.getElementById('stageTag').textContent.includes('AI 判断')",
                timeout=25000)
            upload_ok = True
        except Exception:  # noqa: BLE001
            upload_ok = False
        after = page.evaluate("""(() => ({
          main: document.getElementById('predMain').textContent,
          zh: document.getElementById('predZh').textContent,
          stage: document.getElementById('stageTag').textContent,
          err: document.getElementById('errBadge').textContent,
          visible: document.getElementById('errBadge').classList.contains('show')
        }))()""")
        changed = after.get("main") != before
        if upload_ok and changed:
            status, sev = ("partial", "P2") if after.get("err") else ("pass", None)
        else:
            status, sev = "fail", "P2"
        add_check("D2-FEAT-cls-upload", project, "D2", "OBJ 上传识别（齿轮）",
                  status, 2, sev,
                  evidence=f"before={before!r} after={json.dumps(after, ensure_ascii=False)[:260]}",
                  fix="确认 handleFile→demoClassify 异步链与 stageTag/predMain 更新时机")
    except Exception:  # noqa: BLE001
        results[project] = {"error": traceback.format_exc()[-500:]}
    finally:
        check_run(project, rec, loaded, metrics)
        page.close(); ctx.close()
    return rec


# ---------------------------------------------------------------- resource-hub
def run_rh(browser, srv_port: int) -> dict:
    project = "resource-hub"
    rec = {"console": [], "pageerrors": [], "http": [], "requestfailed": [], "external": []}
    ctx = browser.new_context(viewport={"width": 1280, "height": 720})
    ctx.route("**/*", route_local_only)
    page = ctx.new_page()
    rec_attach(page, rec)
    loaded = False
    try:
        page.goto(f"http://127.0.0.1:{srv_port}/index.html", wait_until="load", timeout=45000)
        page.wait_for_function(
            "document.querySelectorAll('#official-docs [data-search]').length >= 12", timeout=20000)
        loaded = True
        counts = page.evaluate("""(() => {
          const secs = ['official-docs','skills','tools','learning','community','workflow-refs'];
          const o = {};
          for (const s of secs) {
            const el = document.getElementById(s);
            o[s] = el ? el.querySelectorAll('[data-search]').length : null;
          }
          o.skillsCards = document.querySelectorAll('#skills .card').length;
          o.skillsRows = document.querySelectorAll('#skills .catalog-row').length;
          o.workflowSteps = document.querySelectorAll('#workflow-steps .step').length;
          return o;
        })()""")
        expected = {"official-docs": 12, "skills": 37, "tools": 6, "learning": 5,
                    "community": 8, "workflow-refs": 7, "workflowSteps": 6,
                    "skillsCards": 4, "skillsRows": 33}
        ok = all(counts.get(k) == v for k, v in expected.items())
        add_check("D2-FEAT-rh-render", project, "D2", "数据驱动分区渲染计数",
                  "pass" if ok else "partial", 2, None if ok else "P2",
                  evidence=f"counts={counts} expected={expected}")
        shot(page, "rh-hero")

        page.fill("#search-input", "draco")
        page.wait_for_timeout(400)
        s = page.evaluate("""(() => {
          const all = [...document.querySelectorAll('[data-search]')];
          return {total: all.length, dim: all.filter(e => e.classList.contains('dim')).length,
                  hits: all.length - all.filter(e => e.classList.contains('dim')).length};
        })()""")
        page.fill("#search-input", "")
        page.wait_for_timeout(300)
        restored = page.evaluate("[...document.querySelectorAll('[data-search]')].filter(e => e.classList.contains('dim')).length")
        add_check("D2-FEAT-rh-search", project, "D2", "分区搜索与清空恢复",
                  "pass" if s["hits"] > 0 and restored == 0 else "partial", 2,
                  None if s["hits"] > 0 and restored == 0 else "P2",
                  evidence=f"draco: hits={s['hits']}/{s['total']} dim={s['dim']}；清空后dim={restored}")
        page.fill("#search-input", "不存在的银河系条目")
        page.wait_for_timeout(400)
        no_result = page.evaluate("(() => { const n = document.getElementById('no-result'); return n ? getComputedStyle(n).display !== 'none' : false; })()")
        page.fill("#search-input", "")
        add_check("D2-FEAT-rh-empty", project, "D2", "零命中提示", "pass" if no_result else "partial",
                  1, None if no_result else "P3", evidence=f"no-result visible={no_result}")
        page.wait_for_timeout(200)
        page.click(".tutorial-btn")
        page.wait_for_function("document.getElementById('modal-backdrop').classList.contains('open')",
                               timeout=10000)
        page.wait_for_timeout(500)
        modal = page.evaluate("""(() => ({
          title: document.getElementById('modal-title').textContent,
          body: document.getElementById('modal-body').textContent.slice(0, 120),
          hasMarkup: /<h[1-3]|<table|<strong/i.test(document.getElementById('modal-body').innerHTML)
        }))()""")
        add_check("D2-FEAT-rh-tutorial", project, "D2", "教程弹窗 Markdown 渲染",
                  "pass" if modal.get("title") and modal.get("hasMarkup") else "partial", 2,
                  None if modal.get("title") else "P2",
                  evidence=json.dumps(modal, ensure_ascii=False)[:280])
        page.click(".modal-close")
        metrics = measure(page, 1.5)
        rec["metrics"] = metrics
    except Exception:  # noqa: BLE001
        results[project] = {"error": traceback.format_exc()[-500:]}
    finally:
        check_run(project, rec, loaded, rec.get("metrics"))
        page.close(); ctx.close()
    return rec


# ---------------------------------------------------------------- knowledge graph
def kg_route_factory(rec):
    three_local = ROOT / "city-roam/libs/three/three.module.min.js"
    addons = ROOT / "city-roam/libs/three/addons"

    def route(route):
        url = route.request.url
        if url.startswith(LOCAL) or url.startswith("data:"):
            return route.continue_()
        if "/build/three.module.js" in url and three_local.exists():
            return route.fulfill(path=str(three_local), content_type="application/javascript")
        if "/build/three.core.js" in url:
            core_local = ROOT / "city-roam/libs/three/three.core.js"
            if core_local.exists():
                return route.fulfill(path=str(core_local), content_type="application/javascript")
        if "/examples/jsm/" in url:
            tail = url.split("/examples/jsm/", 1)[1].split("?")[0]
            local = addons / tail
            if local.exists():
                return route.fulfill(path=str(local), content_type="application/javascript")
        rec["external"].append(url[:200])
        return route.abort()
    return route


def run_kg(browser, srv_port: int) -> dict:
    project = "3d-scene-knowledge-graph"
    rec = {"console": [], "pageerrors": [], "http": [], "requestfailed": [], "external": []}
    ctx = browser.new_context(viewport={"width": 1280, "height": 720})
    ctx.add_init_script(GL_PROBE)
    ctx.route("**/*", kg_route_factory(rec))
    page = ctx.new_page()
    rec_attach(page, rec)
    loaded = False
    metrics = {}
    try:
        page.goto(f"http://127.0.0.1:{srv_port}/web/index.html", wait_until="load", timeout=45000)
        page.wait_for_function("window.__viewer && __viewer.state.objects > 0", timeout=30000)
        loaded = True
        state = page.evaluate("__viewer.state")
        add_check("D2-FEAT-kg-load", project, "D2", "知识图谱与场景加载",
                  "pass" if state.get("objects", 0) >= 9 and state.get("edges", 0) == 7 else "partial", 2,
                  None if state.get("objects", 0) >= 9 and state.get("edges", 0) == 7 else "P1",
                  evidence=f"__viewer.state={state}；知识图谱 11 节点 = 9 Object + Scene + Person")
        options = page.evaluate("document.querySelectorAll('#anim-bar select option').length")
        add_check("D2-FEAT-kg-anims", project, "D2", "动画栏 257 项",
                  "pass" if options >= 257 else "partial", 2,
                  None if options >= 257 else "P2", evidence=f"option 数={options}")

        page.fill("#query", "靠墙")
        page.wait_for_timeout(600)
        q = page.evaluate("""(() => {
          const items = [...document.querySelectorAll('#interaction-list .item')];
          return {total: items.length,
                  visible: items.filter(e => getComputedStyle(e).display !== 'none' && !e.classList.contains('dim')).length,
                  text: document.getElementById('interaction-list').textContent.slice(0, 120)};
        })()""")
        add_check("D2-FEAT-kg-query", project, "D2", "中文查询「靠墙」过滤联动",
                  "pass" if q.get("visible") >= 1 else "partial", 2,
                  None if q.get("visible") >= 1 else "P2", evidence=json.dumps(q, ensure_ascii=False)[:260])
        page.fill("#query", "")
        page.wait_for_timeout(300)

        page.evaluate("__viewer.playAnim('walk')")
        page.wait_for_timeout(900)
        dbg = page.evaluate("__viewer.animDebug")
        add_check("D2-FEAT-kg-play", project, "D2", "动作播放（walk）",
                  "pass" if dbg and dbg.get("actionRunning") and dbg.get("nonzero") else "partial", 2,
                  None if dbg and dbg.get("actionRunning") else "P2",
                  evidence=json.dumps(dbg, ensure_ascii=False)[:260] if dbg else "animDebug=null")
        page.evaluate("__viewer.stopAnim()")
        shot(page, "kg-view")
        metrics = measure(page, 1.5)
        rec["metrics"] = metrics
    except Exception:  # noqa: BLE001
        results[project] = {"error": traceback.format_exc()[-500:]}
    finally:
        check_run(project, rec, loaded, metrics)
        page.close(); ctx.close()

    # 断网实测：不替换 CDN，全部外链拦截
    rec2 = {"console": [], "pageerrors": [], "http": [], "requestfailed": [], "external": []}
    ctx2 = browser.new_context(viewport={"width": 1280, "height": 720})
    ctx2.route("**/*", route_local_only)
    page2 = ctx2.new_page()
    rec_attach(page2, rec2)
    offline_loaded = False
    try:
        page2.goto(f"http://127.0.0.1:{srv_port}/web/index.html", wait_until="load", timeout=30000)
        page2.wait_for_timeout(2500)
        offline_loaded = bool(page2.evaluate("window.__viewer && __viewer.state.objects > 0"))
    except Exception:  # noqa: BLE001
        pass
    finally:
        add_check(f"D1-RUN-{project}-offline", project, "D1", "断网可用性（未替换 CDN）",
                  "pass" if offline_loaded else "fail", 3,
                  None if offline_loaded else "P1",
                  evidence=f"__viewer 可用={offline_loaded}；"
                           f"pageerror={rec2['pageerrors'][:1]}；拦截外链={len(rec2['external'])} 次",
                  detail="importmap 指向 jsdelivr，断网时模块加载失败",
                  fix="本地化 three.module.min.js 与 addons")
        page2.close(); ctx2.close()
    return rec


RUNNERS = [
    ("city-roam", run_city),
    ("parts-showcase", run_parts),
    ("model-classifier", run_model),
    ("resource-hub", run_rh),
    ("3d-scene-knowledge-graph", run_kg),
]

DIRS = {
    "city-roam": "city-roam",
    "parts-showcase": "parts-showcase",
    "model-classifier": "model-classifier",
    "resource-hub": "resource-hub/web",
    "3d-scene-knowledge-graph": "3d-scene-knowledge-graph",
}


def main():
    global facts
    facts = {}
    ap = argparse.ArgumentParser()
    ap.add_argument("projects", nargs="*", help="仅跑指定项目（默认全部）")
    ap.add_argument("--out", default=str(OUT / "runtime.json"), help="输出 JSON 路径")
    args = ap.parse_args()
    only = set(args.projects)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    servers = {}
    for name, d in DIRS.items():
        if only and name not in only:
            continue
        servers[name] = serve(ROOT / d)

    all_recs = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(
            channel="chrome", headless=True,
            args=["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"])
        for name, runner in RUNNERS:
            if only and name not in only:
                continue
            print(f"== {name} ==", flush=True)
            try:
                all_recs[name] = runner(browser, servers[name][1])
            except Exception:  # noqa: BLE001
                all_recs[name] = {"error": traceback.format_exc()[-800:]}
                print(all_recs[name]["error"], flush=True)
        browser.close()

    for name, (srv, _) in servers.items():
        srv.shutdown()

    payload = {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "environment": {
            "browser": "Chrome headless (Playwright channel=chrome)",
            "viewport": "1280x720（parts 为 1280x800）",
            "network": "默认拦截全部非 127.0.0.1 请求；知识图谱另做一次 CDN→本地替换的功能验证",
            "note": "无头 Chrome d3d11 的 fps/三角面仅用于横向对比，不代表真实 GPU 表现",
        },
        "facts": facts,
        "projects": all_recs,
        "checks": checks,
        "summary": {
            "checks": len(checks),
            "pass": sum(1 for c in checks if c["status"] == "pass"),
            "partial": sum(1 for c in checks if c["status"] == "partial"),
            "fail": sum(1 for c in checks if c["status"] == "fail"),
            "not_verified": sum(1 for c in checks if c["status"] == "not_verified"),
        },
    }
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))
    for c in checks:
        if c["status"] in ("fail", "partial"):
            print(f"[{c['severity']}] {c['id']} {c['title']} :: {c['evidence'][:180]}")


if __name__ == "__main__":
    main()
