"""Check the static site's local links, fragment references, and required files."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1] / "public"

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []
        self.images = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if "id" in values:
            assert values["id"] not in self.ids, f"Duplicate ID: {values['id']}"
            self.ids.add(values["id"])
        for key in ("href", "src"):
            if key in values:
                self.links.append(values[key])
        if tag == "img":
            self.images.append(values)
            assert values.get("alt"), "Image missing descriptive alt text"
            assert values.get("width") and values.get("height"), "Image has no dimensions"

page = Page()
page.feed((ROOT / "index.html").read_text(encoding="utf-8"))
for link in page.links:
    result = urlsplit(link)
    if result.scheme or result.netloc:
        assert result.scheme == "https", f"Non-HTTPS external URL: {link}"
        continue
    if result.path:
        target = ROOT / result.path.lstrip("/")
        if target.is_dir():
            target /= "index.html"
        assert target.is_file(), f"Missing resource: {link}"
    elif result.fragment:
        assert result.fragment in page.ids, f"Missing fragment: {link}"
for name in ("_headers", "robots.txt", "sitemap.xml"):
    assert (ROOT / name).is_file(), f"Missing {name}"
print(f"OK: {len(page.links)} links, {len(page.images)} images and required site metadata.")
