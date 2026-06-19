#!/usr/bin/env python3
"""
Integrated Server — Serves frontend + provides analysis API.

Usage:
    python server.py
    # Opens http://localhost:8080 in your browser
"""

import http.server
import json
import os
import sys
import importlib
import webbrowser
from pathlib import Path
from urllib.parse import urlparse
import threading

BASE_DIR = Path(__file__).parent
FRONTEND_DIR = BASE_DIR / "frontend"
PORT = 8080

# Import run.py analysis functions
sys.path.insert(0, str(BASE_DIR))


class EvidenceHandler(http.server.SimpleHTTPRequestHandler):
    """Custom handler: serves frontend + JSON API."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(FRONTEND_DIR), **kwargs)

    def do_POST(self):
        parsed = urlparse(self.path)

        if parsed.path == '/api/analyze':
            self._handle_analyze()
        else:
            self.send_error(404, "Not found")

    def do_GET(self):
        parsed = urlparse(self.path)

        if parsed.path == '/api/health':
            self._json_response({"status": "ok", "message": "EvidenceAI server running"})
        else:
            # Serve static frontend files
            super().do_GET()

    def _handle_analyze(self):
        """Run analysis on submitted claims via run.py logic."""
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length)
            data = json.loads(body)

            claims = data.get('claims', [])
            history = data.get('history', {})

            if not claims:
                self._json_response({"error": "No claims provided"}, status=400)
                return

            # Import analysis functions from run.py
            try:
                import run as run_module
                importlib.reload(run_module)  # Ensure latest code
            except ImportError:
                self._json_response({"error": "run.py not found"}, status=500)
                return

            results = []
            for claim in claims:
                user_claim = claim.get('user_claim', '')
                claim_object = claim.get('claim_object', '').lower().strip()
                image_paths_str = claim.get('image_paths', '')
                image_paths = run_module.get_image_paths(image_paths_str)
                user_hist = history.get(claim.get('user_id', ''), None)

                # Run rule-based analysis
                analysis = run_module.analyze_rule_based(
                    claim_object, user_claim, image_paths,
                    user_hist, []
                )

                # Validate
                analysis = run_module.validate_and_normalize(analysis, claim_object)

                # Build output row
                image_ids = [run_module.get_image_id(p) for p in image_paths]
                result = {
                    'user_id': claim.get('user_id', ''),
                    'image_paths': image_paths_str,
                    'user_claim': user_claim,
                    'claim_object': claim_object,
                    'evidence_standard_met': run_module.format_bool(analysis['evidence_standard_met']),
                    'evidence_standard_met_reason': analysis['evidence_standard_met_reason'],
                    'risk_flags': analysis['risk_flags'],
                    'issue_type': analysis['issue_type'],
                    'object_part': analysis['object_part'],
                    'claim_status': analysis['claim_status'],
                    'claim_status_justification': analysis['claim_status_justification'],
                    'supporting_image_ids': analysis.get('supporting_image_ids', 'none'),
                    'valid_image': run_module.format_bool(analysis['valid_image']),
                    'severity': analysis['severity']
                }
                results.append(result)

            self._json_response({"results": results, "count": len(results)})

        except json.JSONDecodeError:
            self._json_response({"error": "Invalid JSON"}, status=400)
        except Exception as e:
            self._json_response({"error": str(e)}, status=500)

    def _json_response(self, data, status=200):
        """Send a JSON response."""
        body = json.dumps(data).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        """Handle CORS preflight."""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def log_message(self, format, *args):
        """Cleaner logging."""
        msg = format % args
        if '/api/' in msg or '200' not in msg:
            print(f"  {msg}")


def main():
    print("=" * 55)
    print("  EvidenceAI - Integrated Server")
    print("=" * 55)
    print(f"  Frontend:  {FRONTEND_DIR}")
    print(f"  Server:    http://localhost:{PORT}")
    print(f"  API:       http://localhost:{PORT}/api/analyze")
    print("-" * 55)
    print("  Press Ctrl+C to stop\n")

    server = http.server.HTTPServer(('', PORT), EvidenceHandler)

    # Open browser after short delay
    def open_browser():
        import time
        time.sleep(1)
        webbrowser.open(f'http://localhost:{PORT}')

    threading.Thread(target=open_browser, daemon=True).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Server stopped.")
        server.server_close()


if __name__ == '__main__':
    main()
