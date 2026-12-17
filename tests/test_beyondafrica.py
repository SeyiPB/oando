import json
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "beyondafrica.html"
VERCEL = ROOT / "vercel.json"



class Collector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.iframes = []
        self.meta = []
        self.links = []
        self.forms = []
        self.text = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "iframe":
            self.iframes.append(values)
        elif tag == "form":
            self.forms.append(values)
        elif tag == "meta":
            self.meta.append(values)
        elif tag == "link":
            self.links.append(values)

    def handle_data(self, data):
        self.text.append(data)


class BeyondAfricaLandingPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = PAGE.read_text(encoding="utf-8")
        cls.parser = Collector()
        cls.parser.feed(cls.html)
        cls.visible_text = " ".join(cls.parser.text)

    def test_guide_form_uses_the_first_party_download_flow(self):
        self.assertEqual(self.parser.iframes, [])
        self.assertEqual(len(self.parser.forms), 1)
        self.assertEqual(self.parser.forms[0]["id"], "guide-access-form")
        self.assertIn('value="beyondafrica-page"', self.html)
        self.assertIn("fetch('/guide-access'", self.html)

    def test_successful_submission_redirects_to_backend_download_url(self):
        self.assertIn("window.location.assign(result.redirect_url)", self.html)
        self.assertIn("Success. Your download is starting", self.html)

    def test_page_is_tailored_to_beyondafrica_audience(self):
        for phrase in [
            "BeyondAfrica 2026",
            "African founders, professionals, operators, and investors",
            "Founders",
            "Professionals",
            "Investors",
            "Students",
            "Greater Austin, Texas",
        ]:
            self.assertIn(phrase, self.visible_text)

    def test_metadata_targets_public_route(self):
        canonical = [item for item in self.parser.links if item.get("rel") == "canonical"]
        self.assertEqual(canonical[0]["href"], "https://www.oando.cc/beyondafrica")
        meta_description = [item for item in self.parser.meta if item.get("name") == "description"]
        self.assertIn("BeyondAfrica", meta_description[0]["content"])
        og_url = [item for item in self.parser.meta if item.get("property") == "og:url"]
        self.assertEqual(og_url[0]["content"], "https://www.oando.cc/beyondafrica")

    def test_vercel_route_preserves_existing_apply_api_route(self):
        config = json.loads(VERCEL.read_text(encoding="utf-8"))
        routes = config["routes"]
        self.assertEqual(routes[0]["src"], "/apply")
        self.assertEqual(routes[0]["dest"], "/api/apply")
        beyondafrica = next(route for route in routes if route.get("src") == "/beyondafrica/?$")
        self.assertEqual(beyondafrica["dest"], "/beyondafrica.html")

    def test_no_custom_form_reimplements_google_field_ids(self):
        self.assertNotIn("entry.", self.html)
        self.assertNotIn("formResponse", self.html)


if __name__ == "__main__":
    unittest.main()
