import json
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "guide.html"
VERCEL = ROOT / "vercel.json"
FORM_URL = "https://docs.google.com/forms/d/e/1FAIpQLSfpG0LCZ3akEzleIUrN8ADQ3CidkGfBx0oAV-GQDVPinCKzrw/viewform?embedded=true"
DOWNLOAD_URL = "https://drive.google.com/file/d/1CnOFxUTh_9zGO1TGg8utoyul6pcU-n8H/view?usp=sharing"


class Collector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.iframes = []
        self.meta = []
        self.links = []
        self.text = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "iframe":
            self.iframes.append(values)
        elif tag == "meta":
            self.meta.append(values)
        elif tag == "link":
            self.links.append(values)

    def handle_data(self, data):
        self.text.append(data)


class EvergreenGuideLandingPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = PAGE.read_text(encoding="utf-8")
        cls.parser = Collector()
        cls.parser.feed(cls.html)
        cls.visible_text = " ".join(cls.parser.text)

    def test_reuses_the_existing_google_form(self):
        self.assertEqual(len(self.parser.iframes), 1)
        frame = self.parser.iframes[0]
        self.assertEqual(frame["src"], FORM_URL)
        self.assertEqual(frame["id"], "acquisition-form")
        self.assertTrue(frame.get("title"))

    def test_download_redirect_opens_the_existing_ebook(self):
        self.assertIn(DOWNLOAD_URL, self.html)
        self.assertIn("window.location.assign(DOWNLOAD_URL)", self.html)
        self.assertIn("initialFormLoadComplete = false", self.html)

    def test_page_is_evergreen_and_contains_no_event_details(self):
        self.assertNotIn("BeyondAfrica", self.visible_text)
        self.assertNotIn("November 7, 2026", self.visible_text)
        self.assertNotIn("Greater Austin", self.visible_text)
        self.assertIn("Free business acquisition guide", self.visible_text)
        self.assertIn("How to Buy a U.S. Business", self.visible_text)

    def test_metadata_targets_the_guide_route(self):
        canonical = [item for item in self.parser.links if item.get("rel") == "canonical"]
        self.assertEqual(canonical[0]["href"], "https://www.oando.cc/guide")
        meta_description = [item for item in self.parser.meta if item.get("name") == "description"]
        self.assertIn("buying an existing U.S. business", meta_description[0]["content"])
        self.assertNotIn("BeyondAfrica", meta_description[0]["content"])
        og_url = [item for item in self.parser.meta if item.get("property") == "og:url"]
        self.assertEqual(og_url[0]["content"], "https://www.oando.cc/guide")

    def test_vercel_has_an_extensionless_guide_route(self):
        config = json.loads(VERCEL.read_text(encoding="utf-8"))
        route = next(item for item in config["routes"] if item.get("src") == "/guide/?$")
        self.assertEqual(route["dest"], "/guide.html")


if __name__ == "__main__":
    unittest.main()
