"""Chụp màn hình từng trang giao diện để kiểm tra (dùng Google Chrome có sẵn)."""
import json as _json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8766"
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "/tmp/nt_shots")
OUT.mkdir(parents=True, exist_ok=True)
DARK = "--dark" in sys.argv
ONLY = [a for a in sys.argv[3:] if not a.startswith("--")]

errors = []
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, color_scheme="dark" if DARK else "light")
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.on("console", lambda m: m.type == "error" and "youtube" not in m.text.lower() and errors.append(f"console: {m.text}"))
    sfx = "_dark" if DARK else ""

    def shot(name, hash_, wait=900, action=None):
        if ONLY and not any(name.startswith(o) for o in ONLY):
            return
        shot.n = getattr(shot, "n", 0) + 1
        page.goto(f"{BASE}/?n={shot.n}#{hash_}")
        page.wait_for_timeout(wait)
        if action:
            action()
            page.wait_for_timeout(wait)
        page.screenshot(path=str(OUT / f"{name}{sfx}.png"))
        print("saved", name)

    shot("01_library", "/")
    page.goto(BASE)
    items = page.evaluate("fetch('/api/items').then(r=>r.json())")
    sales = next((i["id"] for i in items if i["status"] == "done"), None)
    slides = next((i["id"] for i in items if i["status"] == "done" and i.get("n_frames")), None)
    if sales:
        shot("02_item", f"/item/{sales}", wait=2500)
        shot("02b_item_scrolled", f"/item/{sales}", wait=1500, action=lambda: page.evaluate("document.querySelector('.notes').scrollTo(0, 900)"))
    if slides:
        shot("03_item_slides", f"/item/{slides}", wait=2500, action=lambda: page.evaluate(
            "document.querySelector('.notes').scrollTo(0, document.querySelectorAll('.doc section')[[...document.querySelectorAll('.doc h2')].findIndex(h=>h.textContent.includes('Slide'))].offsetTop - 20)"))
        shot("04_item_rail_frames", f"/item/{slides}", wait=2500, action=lambda: page.evaluate("document.querySelector('#trList').scrollTo(0, 700)"))
        shot("05_menu", f"/item/{slides}", wait=1500, action=lambda: page.click("#moreBtn"))
    shot("06_add", "/add")

    def scan():
        page.fill("#src", "/tmp/Video demo")
        page.click("#scanBtn")
    shot("07_add_scan", "/add", wait=1500, action=scan)

    def scan_bad():
        page.fill("#src", "https://drive.google.com/drive/folders/1AbCdEfGhIjKlMnOpQrStUvWxYz012345")
        page.click("#scanBtn")
    shot("08_add_drive_private", "/add", wait=4000, action=scan_bad)
    shot("09_record", "/record", action=lambda: page.click(".mode[data-m=inperson]"))

    if not ONLY or any("10".startswith(o) or o.startswith("10") for o in ONLY):
        def patch_status(route):
            resp = route.fetch()
            data = resp.json()
            rec = {"active": True, "elapsed": 1325, "title": "Họp sale tuần 51", "mode": "online", "levels": {"mic": .62, "sys": .38}, "error": "", "log": []}
            if route.request.url.endswith("/api/status"):
                data["recorder"] = rec
            else:
                data = rec
            route.fulfill(response=resp, body=_json.dumps(data), headers={**resp.headers, "content-type": "application/json"})
        page.route("**/api/status", patch_status)
        page.route("**/api/record/status", patch_status)
        page.goto(f"{BASE}/#/record")
        page.wait_for_timeout(1200)
        page.screenshot(path=str(OUT / f"10_record_live{sfx}.png"))
        page.unroute("**/api/status")
        page.unroute("**/api/record/status")
    shot("11_ask", "/ask")

    def do_search():
        page.fill("#sq", "chốt deal")
        page.click("#sBtn")
    shot("12_search", "/search", wait=1200, action=do_search)
    shot("13_storage", "/storage")
    shot("14_storage_bottom", "/storage", action=lambda: page.evaluate("document.querySelector('#main').scrollTo(0, 9999)"))

    def palette():
        page.keyboard.press("Meta+k")
        page.wait_for_timeout(300)
        page.keyboard.type("sales")
    shot("15_palette", "/", action=palette)
    page.set_viewport_size({"width": 900, "height": 900})
    shot("16_narrow_library", "/")
    if sales:
        shot("17_narrow_item", f"/item/{sales}", wait=2000)
    b.close()

print("\n".join(errors) if errors else "Không có lỗi JS")
