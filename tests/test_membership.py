import json
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOME = ROOT / "index.html"
MEMBERSHIP = ROOT / "membership.html"
APPLY = ROOT / "apply.html"
THANK_YOU = ROOT / "apply-thank-you.html"
VERCEL = ROOT / "vercel.json"
AVAILABILITY_CONFIG = ROOT / "assets" / "membership-config.js"
FACILITATOR_PHOTO = ROOT / "assets" / "david-owoyemi.jpg"
ROBOTS = ROOT / "robots.txt"
SITEMAP = ROOT / "sitemap.xml"
ANALYTICS = ROOT / "assets" / "analytics.js"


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
        self.assertIn("/guide", [item.get("href") for item in self.home.links if item.get("class") == "nav-free-guide"])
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
        self.assertIn("educational material and membership support", self.membership_text)

    def test_application_is_visibly_named_for_the_membership(self):
        self.assertIn("2027 Membership application", self.apply_text)
        self.assertIn("Membership application", self.apply_text)
        self.assertIn("Back to Membership Overview", self.apply_text)
        hrefs = [item.get("href") for item in self.apply.links]
        self.assertIn("/membership", hrefs)
        self.assertEqual(self.apply.title, "Apply | OandO Buyer Membership — Founding Class of 2027")
        self.assertNotIn("OandO Lab", self.apply_text)
        self.assertIn("summary_large_image", APPLY.read_text(encoding="utf-8"))
        self.assertIn("/assets/operator-workshop.jpg", APPLY.read_text(encoding="utf-8"))

    def test_application_routes_to_persistent_thank_you_page(self):
        html = APPLY.read_text(encoding="utf-8")
        thank_you, thank_you_text = parse(THANK_YOU)
        self.assertIn("window.location.assign('/apply/thank-you')", html)
        self.assertIn("Application submitted", thank_you_text)
        self.assertIn("Schedule your 30-minute membership conversation", thank_you_text)
        self.assertIn('id="copy-scheduling-link"', THANK_YOU.read_text(encoding="utf-8"))
        hrefs = [item.get("href") for item in thank_you.links]
        self.assertIn("https://calendar.app.google/xSq2QupS3bH6f2ah8", hrefs)

    def test_membership_offers_a_soft_guide_path(self):
        self.assertIn("Not ready to apply?", self.membership_text)
        self.assertIn("Get the free guide: How to Buy a U.S. Business", self.membership_text)
        self.assertIn("/guide", [item.get("href") for item in self.membership.links])
        self.assertNotIn("OandO Lab", self.membership_text)

    def test_updated_payment_and_refund_faqs_are_consistent(self):
        for phrase in [
            "$10,000 upfront",
            "$12,000 total",
            "$5,000 non-refundable deposit",
            "seven monthly payments of $1,000",
            "All tuition payments are non-refundable",
            "U.S. buyers only",
            "not affiliated with the SBA or any lender",
        ]:
            self.assertIn(phrase, self.membership_text)
        self.assertNotIn("first 30 days", self.membership_text)
        self.assertNotIn("$1,000/month", self.membership_text)

    def test_contact_and_icons_are_present_on_every_page(self):
        pages = ["index.html", "membership.html", "apply.html", "apply-thank-you.html", "guide.html"]
        for filename in pages:
            html = (ROOT / filename).read_text(encoding="utf-8")
            self.assertIn('href="mailto:advisory@oando.cc"', html)
            self.assertIn('href="/favicon.ico"', html)
            self.assertIn('href="/assets/favicon.svg"', html)
            self.assertIn('href="/assets/apple-touch-icon.png"', html)
        for asset in [ROOT / "favicon.ico", ROOT / "assets" / "favicon.svg", ROOT / "assets" / "apple-touch-icon.png"]:
            self.assertTrue(asset.exists())
            self.assertGreater(asset.stat().st_size, 100)

    def test_availability_badges_wait_for_real_inputs(self):
        config = AVAILABILITY_CONFIG.read_text(encoding="utf-8")
        self.assertIn("applicationDeadline: null", config)
        self.assertIn("seatsRemaining: null", config)
        self.assertIn("Number.isInteger(config.seatsRemaining)", config)
        self.assertIn("data-availability-badge hidden", MEMBERSHIP.read_text(encoding="utf-8"))
        self.assertIn("data-availability-badge hidden", APPLY.read_text(encoding="utf-8"))

    def test_testimonial_slot_is_removed(self):
        html = MEMBERSHIP.read_text(encoding="utf-8")
        self.assertNotIn('id="testimonials"', html)
        self.assertNotIn("data-testimonial-card", html)

    def test_robots_and_sitemap_cover_public_routes(self):
        robots = ROBOTS.read_text(encoding="utf-8")
        sitemap = SITEMAP.read_text(encoding="utf-8")
        self.assertIn("Sitemap: https://www.oando.cc/sitemap.xml", robots)
        for route in ["/", "/membership", "/apply", "/guide"]:
            self.assertIn(f"<loc>https://www.oando.cc{route}</loc>", sitemap)
        self.assertNotIn("/beyondafrica", sitemap)
        self.assertNotIn("/apply/thank-you", sitemap)

    def test_vercel_web_analytics_is_installed_on_every_page(self):
        for filename in ["index.html", "membership.html", "apply.html", "apply-thank-you.html", "guide.html"]:
            html = (ROOT / filename).read_text(encoding="utf-8")
            self.assertIn('/_vercel/insights/script.js', html)
            self.assertIn('/assets/analytics.js', html)

    def test_conversion_events_are_wired(self):
        analytics = ANALYTICS.read_text(encoding="utf-8")
        apply_html = APPLY.read_text(encoding="utf-8")
        guide_html = (ROOT / "guide.html").read_text(encoding="utf-8")
        for event_name in ["calendar_click", "membership_cta_click"]:
            self.assertIn(event_name, analytics)
        self.assertIn("apply_submit", apply_html)
        self.assertIn("guide_submit", guide_html)
        self.assertIn("primary_interest: payload.primary_interest", guide_html)

    def test_beyondafrica_is_removed(self):
        self.assertFalse((ROOT / "beyondafrica.html").exists())
        config = json.loads(VERCEL.read_text(encoding="utf-8"))
        self.assertFalse(any(item.get("src") == "/beyondafrica/?$" for item in config["routes"]))

    def test_home_nav_restores_start_here(self):
        nav_links = [(item.get("href"), item.get("class")) for item in self.home.links]
        self.assertIn(("#start", "nav-start-here"), nav_links)

    def test_vercel_has_a_membership_route_and_legacy_fellowship_fallback(self):
        config = json.loads(VERCEL.read_text(encoding="utf-8"))
        membership = next(item for item in config["routes"] if item.get("src") == "/membership/?$")
        legacy = next(item for item in config["routes"] if item.get("src") == "/fellowship/?$")
        self.assertEqual(membership["dest"], "/membership.html")
        self.assertEqual(legacy["status"], 308)
        self.assertEqual(legacy["headers"]["Location"], "/membership")

    def test_public_page_routes_accept_get_and_head_requests(self):
        config = json.loads(VERCEL.read_text(encoding="utf-8"))
        for source in ["/", "/membership/?$", "/guide/?$", "/apply/?$", "/apply/thank-you/?$", "/fellowship/?$"]:
            route = next(item for item in config["routes"] if item.get("src") == source)
            self.assertIn("GET", route["methods"])
            self.assertIn("HEAD", route["methods"])


if __name__ == "__main__":
    unittest.main()
