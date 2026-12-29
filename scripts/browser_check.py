"""Exercise the static website in Chromium at desktop and mobile widths."""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1] / "public"
SIZES = [(1440, 1000), (768, 1024), (390, 844), (320, 800)]


def check():
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=ROOT)) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                for width, height in SIZES:
                    page = browser.new_page(viewport={"width": width, "height": height})
                    try:
                        errors = []
                        page.on("pageerror", lambda error: errors.append(str(error)))
                        response = page.goto(f"http://127.0.0.1:{server.server_port}/", wait_until="networkidle")
                        assert response and response.ok
                        page.evaluate("Promise.all([...document.images].map(image => image.decode()))")
                        assert page.locator("h1").count() == 1
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"Overflow at {width}px"
                        assert not errors, errors
                        assert page.get_by_role("link", name="Get started").is_visible()
                        print(f"OK: {width} × {height}")
                    finally:
                        page.close()
                browser.close()
        finally:
            server.shutdown()
            worker.join()


if __name__ == "__main__":
    check()
