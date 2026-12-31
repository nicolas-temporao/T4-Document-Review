"""Local, read-only asset server. Review files never leave the browser."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from src.reconciler import reconcile_t4

ROOT = Path(__file__).resolve().parents[1] / "review"
ASSETS = {"/": ("index.html", "text/html; charset=utf-8"), "/app.js": ("app.js", "text/javascript; charset=utf-8"),
          "/style.css": ("style.css", "text/css"),
          "/geist.woff2": ("geist.woff2", "font/woff2"),
          "/OFL-Geist.txt": ("OFL-Geist.txt", "text/plain")}


def sample():
    """Exercise the same decision engine as the cloud pipeline, without an API call."""
    fields = {
        "box_14_employment_income": ("48,250.00", "48250.00", True),
        "box_16_cpp_contributions": ("2610.55", "2618.55", True),
        "box_18_ei_premiums": ("791.30", "791.30", True),
        "box_22_income_tax_deducted": ("7140.50", "7140.50", False),
        "box_24_ei_insurable_earnings": ("48250 00", "48250.00", True),
        "box_26_cpp_qpp_pensionable_earnings": ("48250.00", "48250.00", True),
    }
    rules = {key: row[0] for key, row in fields.items()}
    visual = {
        key: {"value": value, "confidence": "high", "label_visible": visible,
              "evidence": "Box and value visible" if visible else ""}
        for key, (_, value, visible) in fields.items()
    }
    _, decisions = reconcile_t4(rules, {"status": "ok", "fields": visual})
    return {
        "decisions": {key: decisions[key] for key in fields},
        "example": {key: decisions[key]["rule_value"] for key in fields},
    }


class ReviewHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/example.json":
            body = json.dumps(sample()).encode()
            content_type = "application/json; charset=utf-8"
        elif self.path in ASSETS:
            filename, content_type = ASSETS[self.path]
            body = (ROOT / filename).read_bytes()
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 8174), ReviewHandler) as server:
        print("T4 review workspace: http://127.0.0.1:8174/", flush=True)
        server.serve_forever()
