from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import csv
import json
import threading
from urllib.parse import urlparse
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT.parent / "oando-private-data"
CSV_PATH = DATA_DIR / "membership-2027-applications.csv"
FIELDS = [
    "submitted_at", "name", "email", "phone", "location", "background",
    "track", "cohort", "stage", "capital_readiness", "funding_sources",
    "business_interests", "time_commitment", "target_timing", "intent",
    "tuition_acknowledgement", "contact_consent", "terms_accepted",
    "terms_version", "referrer", "started_at",
]
REQUIRED = [
    "name", "email", "location", "background", "stage", "capital_readiness",
    "time_commitment", "intent",
]
MAX_BODY_BYTES = 20_000
WRITE_LOCK = threading.Lock()


def safe_csv_value(value):
    text = str(value).strip()
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if urlparse(self.path).path != "/apply":
            self.send_json(404, {"ok": False, "error": "Not found"})
            return

        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > MAX_BODY_BYTES:
            self.send_json(413, {"ok": False, "error": "Request is empty or too large"})
            return
        if "application/json" not in (self.headers.get("Content-Type") or "").lower():
            self.send_json(415, {"ok": False, "error": "Content-Type must be application/json"})
            return

        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception:
            self.send_json(400, {"ok": False, "error": "Invalid JSON"})
            return

        row = {}
        for field in FIELDS:
            value = payload.get(field, "")
            if isinstance(value, list):
                value = "; ".join(str(item).strip() for item in value[:20])
            row[field] = safe_csv_value(value)
        row["submitted_at"] = datetime.now(timezone.utc).isoformat()

        if any(not row[field] for field in REQUIRED):
            self.send_json(400, {"ok": False, "error": "Missing required fields"})
            return
        if row["contact_consent"] != "yes" or row["terms_accepted"] != "yes":
            self.send_json(400, {"ok": False, "error": "Consent and terms acceptance are required"})
            return
        if row["cohort"] != "OandO Buyer Membership — Founding Class of 2027" or row["terms_version"] != "2027-membership-v1":
            self.send_json(400, {"ok": False, "error": "Invalid membership application"})
            return

        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with WRITE_LOCK:
            write_header = not CSV_PATH.exists() or CSV_PATH.stat().st_size == 0
            with CSV_PATH.open("a", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=FIELDS)
                if write_header:
                    writer.writeheader()
                writer.writerow(row)

        self.send_json(200, {"ok": True})


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8008), Handler)
    print("Serving Owners & Operators locally on port 8008", flush=True)
    server.serve_forever()
