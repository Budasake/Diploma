import http.server, os, sys, urllib.parse, base64
OUT = sys.argv[1]
class H(http.server.SimpleHTTPRequestHandler):
    def do_POST(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        name = os.path.basename(q["name"][0])
        assert name.endswith((".png", ".svg"))
        data = self.rfile.read(int(self.headers["Content-Length"]))
        if name.endswith(".png"):
            data = base64.b64decode(data.split(b",", 1)[1])
        open(os.path.join(OUT, name), "wb").write(data)
        self.send_response(204); self.end_headers()
http.server.ThreadingHTTPServer(("127.0.0.1", 8765), H).serve_forever()
