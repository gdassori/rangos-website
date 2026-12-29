"""Exercise the real site in desktop and touch-enabled mobile viewports."""
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

PUBLIC = Path(__file__).resolve().parents[1] / "public"
PROFILES = [(320, 800), (375, 812), (390, 844), (414, 896),
            (768, 1024), (1024, 768), (1440, 900)]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


def check(browser, base, engine, profiles, folder):
    for width, height in profiles:
        context = browser.new_context(
            viewport={"width": width, "height": height},
            device_scale_factor=1,
            is_mobile=width <= 414,
            has_touch=width <= 768,
            reduced_motion="reduce",
        )
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("response", lambda res: errors.append(f"{res.status}: {res.url}")
                if res.status >= 400 and not res.url.endswith("/favicon.ico") else None)
        try:
            response = page.goto(base, wait_until="networkidle")
            assert response and response.ok
            assert page.title().startswith("Rang OS")
            assert page.locator("h1").count() == 1

            page.keyboard.press("Tab")
            assert page.locator(":focus").inner_text() == "Skip to content"
            page.keyboard.press("Enter")
            assert page.evaluate("location.hash") == "#main"

            for label, target in [("Architecture", "#architecture"), ("Desktop", "#desktop")]:
                page.get_by_role("link", name=label, exact=True).click()
                assert page.evaluate("location.hash") == target

            # Reveal lazy-loaded captures and wait until they decode.
            for image in page.locator("img").all():
                image.scroll_into_view_if_needed()
                assert image.evaluate("async el => { await el.decode(); return el.naturalWidth > 0; }")
                assert image.get_attribute("alt")

            for link in page.locator(".nav nav a, .footer nav a, a.button").all():
                height_px = link.bounding_box()["height"]
                assert height_px >= 44, (link.inner_text(), height_px)

            metrics = page.evaluate("""() => ({
                viewport: document.documentElement.clientWidth,
                document: document.documentElement.scrollWidth,
                outside: [...document.querySelectorAll('a, h1, h2, h3, img, pre')]
                  .filter(el => {
                    const r = el.getBoundingClientRect();
                    return r.left < -1 || r.right > innerWidth + 1;
                  })
                  .map(el => (el.textContent.trim() || el.getAttribute('src')).slice(0, 80))
            })""")
            assert metrics["document"] <= metrics["viewport"], metrics
            assert not metrics["outside"], metrics
            assert not errors, errors
            page.evaluate("window.scrollTo(0, 0)")
            if folder:
                page.screenshot(path=str(folder / f"{engine}-{width}x{height}.png"), full_page=True)
            with page.expect_navigation() as image_navigation:
                page.get_by_role("link", name="Open full-size launcher screenshot").click()
            full_image = image_navigation.value
            assert full_image and full_image.ok and page.url.endswith("/assets/launcher.png")
            print(f"PASS {engine} {width}x{height}: layout, touch targets, keyboard, assets, navigation, image zoom")
        finally:
            context.close()


def main():
    target = os.environ.get("SCREENSHOTS")
    folder = Path(target) if target else None
    if folder:
        folder.mkdir(parents=True, exist_ok=True)

    with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(PUBLIC))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}"
        try:
            with sync_playwright() as playwright:
                engines = [
                    ("chromium", playwright.chromium, PROFILES),
                    ("webkit", playwright.webkit, [(390, 844), (768, 1024), (1440, 900)]),
                ]
                for name, engine, profiles in engines:
                    browser = engine.launch()
                    try:
                        check(browser, url, name, profiles, folder)
                    finally:
                        browser.close()
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
