"""Serves the page for browsers on this computer: python3 unity/tools/serve.py [folder] [port].
What the test player (?tour=name) sends back is written to unity/build/tour/<name>."""
import http.server, os, re, sys
root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '../build/web'); port = int(sys.argv[2]) if len(sys.argv) > 2 else 5179; out = os.path.join(os.path.dirname(__file__), '../build/tour')

class Page(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a): super().__init__(*a, directory=root)
    def end_headers(s): s.send_header('Cache-Control', 'no-cache'); super().end_headers()
    def log_message(s, *a): pass
    def do_POST(s):
        m = re.fullmatch(r'/tour/([\w-]+)/([\w.-]+\.(?:txt|png))', s.path); n = int(s.headers.get('Content-Length', 0))
        if not m or n > 20_000_000: s.send_error(404); return
        data = s.rfile.read(n); d = os.path.join(out, m[1]); os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, m[2]), 'ab' if m[2].endswith('txt') else 'wb') as f: f.write(data)
        s.send_response(204); s.end_headers()

http.server.ThreadingHTTPServer(('127.0.0.1', port), Page).serve_forever()
