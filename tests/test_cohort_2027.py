import re
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOME = ROOT / "index.html"
APPLY = ROOT / "apply.html"
API = ROOT / "api" / "apply.js"


class Collector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.inputs = []
        self.selects = []
        self.textareas = []
        self.images = []
        self.ids = []
        self.text = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if values.get("id"):
            self.ids.append(values["id"])
        if tag == "a":
            self.links.append(values)
        elif tag == "input":
            self.inputs.append(values)
        elif tag == "select":
            self.selects.append(values)
        elif tag == "textarea":
            self.textareas.append(values)
        elif tag == "img":
            self.images.append(values)

    def handle_data(self, data):
        self.text.append(data)


class Cohort2027ConversionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = HOME.read_text(encoding="utf-8")
        cls.apply = APPLY.read_text(encoding="utf-8")
        cls.api = API.read_text(encoding="utf-8")
        cls.home_parser = Collector()
        cls.home_parser.feed(cls.home)
        cls.apply_parser = Collector()
        cls.apply_parser.feed(cls.apply)
        cls.home_text = " ".join(cls.home_parser.text)
        cls.apply_text = " ".join(cls.apply_parser.text)

    def test_homepage_is_positioned_for_the_2027_cohort(self):
        text = " ".join(self.home_text.lower().split())
        for phrase in [
            "2027 Cohort",
            "Buy a cash-flowing business in 2027",
            "January 13, 2027",
            "12 months",
            "15 paid seats",
            "$10,000",
            "5–8 hours a week",
            "signed LOI by March 31",
        ]:
            self.assertIn(phrase.lower(), text)

    def test_homepage_has_repeated_application_calls_to_action(self):
        apply_links = [
            link for link in self.home_parser.links
            if link.get("href") in {"/apply", "/apply.html"}
        ]
        self.assertGreaterEqual(len(apply_links), 4)
        self.assertIn("Apply for the 2027 Cohort", self.home_text)

    def test_premium_visual_system_uses_local_people_photos_and_icons(self):
        self.assertGreaterEqual(len(self.home_parser.images), 3)
        for image in self.home_parser.images:
            self.assertTrue(image.get("src", "").startswith("/assets/"))
            self.assertTrue(image.get("alt", "").strip())
        self.assertGreaterEqual(self.home.count("<use href=\"#icon-"), 9)
        for filename in [
            "cohort-working-session.jpg",
            "deal-review-team.jpg",
            "operator-workshop.jpg",
        ]:
            self.assertTrue((ROOT / "assets" / filename).is_file())

    def test_homepage_qualifies_the_offer_without_guarantees(self):
        text = " ".join(self.home_text.lower().split())
        for phrase in [
            "You lead your acquisition",
            "No acquisition is guaranteed",
            "not acting as your broker",
            "Fit call",
            "30-minute",
            "two members-only sessions",
        ]:
            self.assertIn(phrase.lower(), text)

    def test_application_is_cohort_specific_and_has_no_duplicate_ids(self):
        self.assertEqual(len(self.apply_parser.ids), len(set(self.apply_parser.ids)))
        for phrase in [
            "2027 Cohort application",
            "$10,000 upfront",
            "$12,000 payment plan",
            "5–8 hours a week",
            "Application submitted",
        ]:
            self.assertIn(phrase, self.apply_text)

    def test_application_collects_readiness_and_required_consents(self):
        controls = self.apply_parser.inputs + self.apply_parser.selects + self.apply_parser.textareas
        names = {control.get("name") for control in controls}
        for name in [
            "name",
            "email",
            "phone",
            "location",
            "stage",
            "capital_readiness",
            "time_commitment",
            "intent",
            "tuition_acknowledgement",
            "contact_consent",
            "terms_accepted",
        ]:
            self.assertIn(name, names)
        required = {
            control.get("name") for control in controls if "required" in control
        }
        for name in ["name", "email", "location", "stage", "capital_readiness", "time_commitment", "intent", "tuition_acknowledgement", "contact_consent", "terms_accepted"]:
            self.assertIn(name, required)

    def test_application_serializes_checkbox_groups_and_tracks_source(self):
        self.assertIn("Array.isArray(body[key])", self.apply)
        self.assertIn("body.referrer", self.apply)
        self.assertIn("body.cohort = '2027 Cohort'", self.apply)
        self.assertIn("body.terms_version = '2027-cohort-v1'", self.apply)

    def test_api_rejects_bad_payloads_and_checks_apps_script_result(self):
        for phrase in [
            "Content-Type",
            "Missing required fields",
            "contact_consent",
            "terms_accepted",
            "tuition_acknowledgement",
            "response.ok",
        ]:
            self.assertIn(phrase, self.api)
        self.assertRegex(self.api, r",\s*400\)")
        self.assertNotIn("'Access-Control-Allow-Origin': '*'", self.api)


if __name__ == "__main__":
    unittest.main()
