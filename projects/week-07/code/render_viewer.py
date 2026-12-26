"""Render screenshots and a turntable GIF from research/outputs/3d/viewer.html.

Uses a local HTTP server (needed for ES modules + GLB fetch) and the system
Microsoft Edge through Playwright in headless mode with software WebGL.

Run from the project root (after code/build_3d.py --copy-small):

    python code/render_viewer.py
"""

from __future__ import annotations

import functools
import http.server
import json
import threading
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
VIEWER_DIR = ROOT / "research" / "outputs" / "3d"
SHOTS = VIEWER_DIR / "screenshots"
FRAMES = ROOT / "artifacts" / "3d" / "turntable_frames"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass


def serve(directory: Path):
    handler = functools.partial(QuietHandler, directory=str(directory))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port


def main():
    SHOTS.mkdir(parents=True, exist_ok=True)
    FRAMES.mkdir(parents=True, exist_ok=True)
    httpd, port = serve(VIEWER_DIR)
    url = f"http://127.0.0.1:{port}/viewer.html"
    flags = [
        "--enable-unsafe-swiftshader",
        "--use-angle=swiftshader",
        "--ignore-gpu-blocklist",
        "--disable-web-security",
    ]
    report = {"screenshots": [], "gif": None}
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=EDGE, headless=True, args=flags)
        # --- still screenshots at 1600 x 900 ---
        page = browser.new_page(viewport={"width": 1600, "height": 900}, device_scale_factor=1)
        logs = []
        page.on("console", lambda m: logs.append(m.text))
        page.on("pageerror", lambda e: logs.append("PAGEERROR " + str(e)))
        page.goto(url, wait_until="load")
        page.wait_for_function("window.ready === true", timeout=90000)
        page.wait_for_timeout(500)

        views = [
            ("01_overview_front", "both", "front"),
            ("02_overview_threequarter", "both", "threequarter"),
            ("03_overview_top", "both", "top"),
            ("04_ming_front", "ming", "front"),
            ("05_qing_front", "qing", "front"),
            ("06_ming_threequarter", "ming", "threequarter"),
            ("07_qing_threequarter", "qing", "threequarter"),
        ]
        for name, mode, view in views:
            page.evaluate(
                "([m, v]) => { window.__viewer.setMode(m); window.__viewer.setView(v); }",
                [mode, view],
            )
            page.wait_for_timeout(350)
            path = SHOTS / f"{name}.png"
            page.screenshot(path=str(path))
            report["screenshots"].append({"file": str(path.relative_to(ROOT)).replace("\\", "/"), "mode": mode, "view": view, "hud": True})
            print("shot", path.name)
        # clean frames without HUD/labels, used in the report plates
        page.add_style_tag(content=".hud, .label { display: none !important; }")
        for name, mode, view in [
            ("clean_overview_front", "both", "front"),
            ("clean_overview_threequarter", "both", "threequarter"),
            ("clean_ming_front", "ming", "front"),
            ("clean_qing_front", "qing", "front"),
            ("clean_ming_threequarter", "ming", "threequarter"),
            ("clean_qing_threequarter", "qing", "threequarter"),
        ]:
            page.evaluate(
                "([m, v]) => { window.__viewer.setMode(m); window.__viewer.setView(v); }",
                [mode, view],
            )
            page.wait_for_timeout(300)
            path = SHOTS / f"{name}.png"
            page.screenshot(path=str(path))
            report["screenshots"].append({"file": str(path.relative_to(ROOT)).replace("\\", "/"), "mode": mode, "view": view, "hud": False})
            print("shot", path.name)

        # close-ups of the plaques (traditional Chinese / Manchu) and the lattice doors
        closeups = [
            ("closeup_ming_plaque", "ming", (-66.0, 28.4, 38.0), (-66.0, 28.1, 28.7)),
            ("closeup_qing_plaque", "qing", (66.0, 23.5, 33.4), (66.0, 23.1, 23.5)),
            ("closeup_ming_doors", "ming", (-66.0, 12.9, 42.0), (-66.0, 12.7, 26.9)),
            ("closeup_qing_doors", "qing", (66.0, 12.0, 35.8), (66.0, 12.0, 21.8)),
        ]
        for name, mode, cam, tgt in closeups:
            page.evaluate(
                """([m, c, t]) => {
                  window.__viewer.setMode(m);
                  const b = window.__viewer.bench;
                  b.camera.position.set(c[0], c[1], c[2]);
                  b.controls.target.set(t[0], t[1], t[2]);
                  b.camera.near = 0.1; b.camera.far = 2500; b.camera.updateProjectionMatrix();
                  b.controls.update();
                }""",
                [mode, cam, tgt],
            )
            page.wait_for_timeout(400)
            path = SHOTS / f"{name}.png"
            page.screenshot(path=str(path))
            report["screenshots"].append({"file": str(path.relative_to(ROOT)).replace("\\", "/"), "mode": mode, "view": "closeup", "hud": False})
            print("shot", path.name)
        page.close()

        # --- turntable frames at 960 x 540, clean (no HUD) ---
        page = browser.new_page(viewport={"width": 960, "height": 540}, device_scale_factor=1)
        page.goto(url, wait_until="load")
        page.wait_for_function("window.ready === true", timeout=90000)
        page.wait_for_timeout(400)
        page.add_style_tag(content=".hud, .label { display: none !important; }")
        page.evaluate("() => { window.__viewer.setMode('both'); window.__viewer.setView('front'); }")
        page.wait_for_timeout(300)
        n_frames = 48
        for i in range(n_frames):
            deg = 360.0 * i / n_frames
            page.evaluate("([a]) => { window.__viewer.setOrbit(278, 17, a); }", [deg])
            page.wait_for_timeout(90)
            frame_path = FRAMES / f"frame_{i:03d}.png"
            page.screenshot(path=str(frame_path))
            if i % 8 == 0:
                print("frame", i)
        page.close()
        browser.close()

    if logs:
        print("console/page messages (first 8):")
        for line in logs[:8]:
            print("  ", line)

    httpd.shutdown()

    # assemble GIF
    files = sorted(FRAMES.glob("frame_*.png"))
    if files:
        imgs = [Image.open(f).convert("RGB").resize((800, 450), Image.LANCZOS) for f in files]
        # adaptive palette per frame, 64 colours to keep the file small
        frames = [im.quantize(colors=64, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for im in imgs]
        gif_path = VIEWER_DIR / "turntable.gif"
        frames[0].save(
            gif_path,
            save_all=True,
            append_images=frames[1:],
            duration=110,
            loop=0,
            optimize=True,
            disposal=2,
        )
        report["gif"] = {
            "file": str(gif_path.relative_to(ROOT)).replace("\\", "/"),
            "frames": len(frames),
            "bytes": gif_path.stat().st_size,
        }
        print("gif", gif_path, gif_path.stat().st_size, "bytes")

    report_path = VIEWER_DIR / "render_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote", report_path)


if __name__ == "__main__":
    main()
