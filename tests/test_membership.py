import json
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOME = ROOT / "index.html"
MEMBERSHIP = ROOT / "membership.html"
APPLY = ROOT / "apply.html"
VERCEL = ROOT / "vercel.json"
FACILITATOR_PHOTO = ROOT / "assets" / "david-owoyemi.jpg"


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text = []
        self.links = []
        self.images = []
        self.title = ""
        self._in_title = False
        self._hidden = 0

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "a":
            self.links.append(values)
        elif tag == "img":
            self.images.append(values)
        elif tag == "title":
            self._in_title = True
        elif tag in {"style", "script"}:
            self._hidden += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag in {"style", "script"} and self._hidden:
            self._hidden -= 1

    def handle_data(self, data):
        if not self._hidden:
            self.text.append(data)
        if self._in_title:
            self.title += data


def parse(path):
    parser = PageParser()
    parser.feed(path.read_text(encoding="utf-8"))
    return parser, " ".join(parser.text)


class MembershipSiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home, cls.home_text = parse(HOME)
        cls.membership, cls.membership_text = parse(MEMBERSHIP) if MEMBERSHIP.exists() else (PageParser(), "")
        cls.apply, cls.apply_text = parse(APPLY)

    def test_homepage_introduces_oando_and_routes_both_offers(self):
        self.assertIn("Owners & Operators", self.home.title)
        self.assertIn("OandO helps aspiring buyers", self.home_text)
        self.assertIn("Free guide", self.home_text)
        self.assertIn("OandO Buyer Membership", self.home_text)
        self.assertIn("Founding Class of 2027", self.home_text)
        hrefs = [item.get("href") for item in self.home.links]
        self.assertIn("/guide", hrefs)
        self.assertIn("/membership", hrefs)
        self.assertNotIn("Apply for the 2027 Cohort", self.home_text)

    def test_homepage_is_concise(self):
        words = self.home_text.split()
        self.assertLessEqual(len(words), 550)

    def test_membership_page_contains_source_backed_program_facts(self):
        for phrase in [
            "OandO Buyer Membership",
            "Founding Class of 2027",
            "January 13, 2027",
            "12 months",
            "15 founding members",
            "5–8 hours a week",
            "$10,000",
            "$12,000",
            "Two members-only sessions",
            "Monthly 1:1",
            "Slack or WhatsApp",
            "David Owoyemi",
            "42-year-old Connecticut landscaping business",
        ]:
            self.assertIn(phrase, self.membership_text)
        self.assertNotIn("New Majority Capital's bETA program", self.membership_text)
        self.assertNotIn("Peter Lang", self.membership_text)
        self.assertNotIn("Buy Growth", self.membership_text)

    def test_membership_page_uses_the_supplied_facilitator_photo(self):
        self.assertTrue(FACILITATOR_PHOTO.exists())
        photos = [item for item in self.membership.images if item.get("src") == "/assets/david-owoyemi.jpg"]
        self.assertEqual(len(photos), 1)
        self.assertIn("David Owoyemi", photos[0].get("alt", ""))
        self.assertIn("David Owoyemi · Lead Facilitator", self.membership_text)

    def test_membership_page_shows_confirmed_transaction_experience(self):
        for phrase in [
            "4 closed acquisitions",
            "Nearly $10M across transactions",
            "60+ employees across portfolio companies",
        ]:
            self.assertIn(phrase, self.membership_text)
        self.assertNotIn("Maryland", self.membership_text)

    def test_membership_page_repeats_application_ctas_and_disclaimer(self):
        apply_links = [item for item in self.membership.links if item.get("href") == "/apply"]
        self.assertGreaterEqual(len(apply_links), 4)
        self.assertIn("No acquisition is guaranteed", self.membership_text)
        self.assertIn("educational program", self.membership_text)

    def test_application_is_visibly_named_for_the_membership(self):
        self.assertIn("2027 Membership application", self.apply_text)
        self.assertIn("Membership application", self.apply_text)
        self.assertIn("Back to Membership Overview", self.apply_text)
        hrefs = [item.get("href") for item in self.apply.links]
        self.assertIn("/membership", hrefs)

    def test_vercel_has_a_membership_route_and_legacy_fellowship_fallback(self):
        config = json.loads(VERCEL.read_text(encoding="utf-8"))
        membership = next(item for item in config["routes"] if item.get("src") == "/membership/?$")
        legacy = next(item for item in config["routes"] if item.get("src") == "/fellowship/?$")
        self.assertEqual(membership["dest"], "/membership.html")
        self.assertEqual(legacy["status"], 308)
        self.assertEqual(legacy["headers"]["Location"], "/membership")


if __name__ == "__main__":
    unittest.main()
