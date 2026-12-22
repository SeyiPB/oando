import json
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "guide.html"
VERCEL = ROOT / "vercel.json"
API = ROOT / "api" / "guide-access.js"
GSCRIPT = ROOT / "google-apps-script" / "Code.gs"
DOWNLOAD_URL = "https://drive.google.com/uc?export=download&id=1CnOFxUTh_9zGO1TGg8utoyul6pcU-n8H"


class Collector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.iframes = []
        self.meta = []
        self.links = []
        self.forms = []
        self.inputs = []
        self.text = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "iframe":
            self.iframes.append(values)
        elif tag == "form":
            self.forms.append(values)
        elif tag in {"input", "select", "textarea"}:
            self.inputs.append(values)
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

    def test_uses_a_first_party_guide_access_form(self):
        self.assertEqual(self.parser.iframes, [])
        self.assertEqual(len(self.parser.forms), 1)
        self.assertEqual(self.parser.forms[0]["id"], "guide-access-form")
        names = {item.get("name") for item in self.parser.inputs}
        for required in {"name", "email", "role", "acquisition_stage", "primary_interest", "contact_consent", "started_at", "website"}:
            self.assertIn(required, names)
        self.assertIn("fetch('/guide-access'", self.html)

    def test_download_opens_without_losing_the_membership_handoff(self):
        self.assertIn("window.open('about:blank', 'oando-guide-download')", self.html)
        self.assertIn("downloadWindow.opener = null", self.html)
        self.assertIn("return;", self.html)
        self.assertIn("guide-confirmation", self.html)
        self.assertIn("Apply for the 2027 Membership", self.html)
        self.assertIn("primary_interest === 'Joining the OandO Buyer Membership'", self.html)
        api = API.read_text(encoding="utf-8")
        self.assertIn(DOWNLOAD_URL, api)
        self.assertIn("submission_type: 'guide_access'", api)
        self.assertIn("redirect: 'manual'", api)
        self.assertIn("redirectStatuses.has(response.status)", api)

    def test_apps_script_routes_guide_leads_to_their_own_sheet(self):
        script = GSCRIPT.read_text(encoding="utf-8")
        self.assertIn("guide_leads", script)
        self.assertIn("submission_type", script)
        self.assertIn("LockService.getScriptLock()", script)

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

    def test_membership_links_use_the_sales_page_and_show_2027_context(self):
        self.assertNotIn('href="/apply.html">Membership', self.html)
        self.assertNotIn('href="/apply.html">Explore membership', self.html)
        self.assertIn('href="/membership">Membership', self.html)
        self.assertIn('href="/membership">Explore membership', self.html)
        self.assertIn("Founding Class of 2027", self.visible_text)
        self.assertIn("Wednesday, January 13, 2027", self.visible_text)
        self.assertIn("Capped at 15 founding members", self.visible_text)

    def test_guide_uses_local_fallback_image(self):
        self.assertNotIn("images.pexels.com", self.html)
        self.assertIn("https://www.oando.cc/assets/cohort-working-session.jpg", self.html)

    def test_vercel_has_an_extensionless_guide_route(self):
        config = json.loads(VERCEL.read_text(encoding="utf-8"))
        route = next(item for item in config["routes"] if item.get("src") == "/guide/?$")
        self.assertEqual(route["dest"], "/guide.html")
        post_route = next(item for item in config["routes"] if item.get("src") == "/guide-access")
        self.assertEqual(post_route["methods"], ["POST"])
        self.assertEqual(post_route["dest"], "/api/guide-access")


if __name__ == "__main__":
    unittest.main()
