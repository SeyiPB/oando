import json
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOME = ROOT / "index.html"
FELLOWSHIP = ROOT / "fellowship.html"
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


class FellowshipSiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home, cls.home_text = parse(HOME)
        cls.fellowship, cls.fellowship_text = parse(FELLOWSHIP) if FELLOWSHIP.exists() else (PageParser(), "")
        cls.apply, cls.apply_text = parse(APPLY)

    def test_homepage_introduces_oando_and_routes_both_offers(self):
        self.assertIn("Owners & Operators", self.home.title)
        self.assertIn("OandO helps aspiring buyers", self.home_text)
        self.assertIn("Free guide", self.home_text)
        self.assertIn("2027 Founding Fellowship", self.home_text)
        hrefs = [item.get("href") for item in self.home.links]
        self.assertIn("/guide", hrefs)
        self.assertIn("/fellowship", hrefs)
        self.assertNotIn("Apply for the 2027 Cohort", self.home_text)

    def test_homepage_is_concise(self):
        words = self.home_text.split()
        self.assertLessEqual(len(words), 550)

    def test_fellowship_page_contains_source_backed_program_facts(self):
        for phrase in [
            "2027 Founding Fellowship",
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
            "New Majority Capital's bETA program",
            "42-year-old Connecticut landscaping business",
        ]:
            self.assertIn(phrase, self.fellowship_text)
        self.assertNotIn("Peter Lang", self.fellowship_text)
        self.assertNotIn("Buy Growth", self.fellowship_text)

    def test_fellowship_page_uses_the_supplied_facilitator_photo(self):
        self.assertTrue(FACILITATOR_PHOTO.exists())
        photos = [item for item in self.fellowship.images if item.get("src") == "/assets/david-owoyemi.jpg"]
        self.assertEqual(len(photos), 1)
        self.assertIn("David Owoyemi", photos[0].get("alt", ""))

    def test_fellowship_page_repeats_application_ctas_and_disclaimer(self):
        apply_links = [item for item in self.fellowship.links if item.get("href") == "/apply"]
        self.assertGreaterEqual(len(apply_links), 4)
        self.assertIn("No acquisition is guaranteed", self.fellowship_text)
        self.assertIn("educational program", self.fellowship_text)

    def test_application_is_visibly_named_for_the_fellowship(self):
        self.assertIn("2027 Fellowship application", self.apply_text)
        self.assertIn("Fellowship application", self.apply_text)
        self.assertIn("Back to Fellowship Overview", self.apply_text)
        hrefs = [item.get("href") for item in self.apply.links]
        self.assertIn("/fellowship", hrefs)

    def test_vercel_has_a_fellowship_route(self):
        config = json.loads(VERCEL.read_text(encoding="utf-8"))
        route = next(item for item in config["routes"] if item.get("src") == "/fellowship/?$")
        self.assertEqual(route["dest"], "/fellowship.html")


if __name__ == "__main__":
    unittest.main()
