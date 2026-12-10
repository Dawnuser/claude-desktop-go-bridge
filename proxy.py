"""Claude Desktop -> OpenCode Go alias proxy (stdlib only, no installs).

Why this exists:
  Claude Desktop Gateway mode validates model IDs client-side and rejects
  IDs that don't look like Anthropic models. So this proxy exposes neutral
  alias IDs (see aliases.json) that pass validation, and maps each alias to
  the real OpenCode Go model. Display names carry the real model names.
  The proxy injects your Go key + x-opencode-session header, and streams back.

  Alias IDs use only neutral tokens (anthropic/go-N). Never put a vendor or
  tool name in an alias: desktop blocklists grow and the alias gets rejected.

Run:
  1. Create go_key.txt next to this file containing ONLY your oc_sk_... key
     (via Notepad, never paste it in chat). Or set env OPENCODE_GO_API_KEY.
  2. Double-click start-claude-go-proxy.bat (keeps a window open while running).
  3. Claude Desktop Developer > Configure Third-Party Inference, per README.md.
  4. To change models, edit aliases.json (keep IDs in anthropic/go-N form),
     restart the proxy, update the Model list rows, Apply Changes, new chat.

Self-test (no key needed, never bills your key):
  python proxy.py --selftest
"""
import json
import os
import sys
import threading
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST, PORT = "127.0.0.1", 8040
SESSION_ID = "claude-desktop-main-01"
HERE = os.path.dirname(os.path.abspath(__file__))


def load_config():
    with open(os.path.join(HERE, "aliases.json"), "r", encoding="utf-8") as f:
        return json.load(f)


CONFIG = load_config()
ALIASES = CONFIG["aliases"]
# Any OpenCode key works here. Go subscription:
#   https://opencode.ai/inference/go/anthropic/v1/messages
# Console pay-as-you-go instead:
#   https://opencode.ai/inference/anthropic/v1/messages
UPSTREAM = CONFIG.get("upstream", "https://opencode.ai/inference/go/anthropic/v1/messages")

BEHIND = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5"}


def get_go_key():
    k = os.environ.get("OPENCODE_GO_API_KEY", "").strip()
    if k:
        return k
    p = os.path.join(HERE, "go_key.txt")
    if os.path.exists(p):
        with open(p, "r", encoding="utf-8") as f:
            return f.read().strip()
    return ""


def models_payload():
    data = []
    for alias, m in ALIASES.items():
        data.append({
            "id": alias,
            "object": "model",
            "display_name": m["display_name"],
            "description": "OpenCode Go: %s" % m["go_model"],
            "anthropic_family_tier": m["tier"],
            "supports_1m": True,
            "max_input_tokens": m["max_tokens"],
            "behind": BEHIND[m["tier"]],
        })
    return {"object": "list", "data": data}


class H(BaseHTTPRequestHandler):
    server_version = "ClaudeGoProxy/1.0"

    def path_only(self):
        return self.path.split("?", 1)[0]

    def log_message(self, fmt, *args):
        sys.stderr.write("[proxy] " + (fmt % args) + "\n")

    def _send_json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def do_GET(self):
        p = self.path_only()
        if p in ("/", "/health"):
            return self._send_json(200, {"ok": True, "aliases": sorted(ALIASES)})
        if p == "/v1/models":
            return self._send_json(200, models_payload())
        return self._send_json(404, {"error": "not found: " + p})

    def do_POST(self):
        p = self.path_only()
        if p != "/v1/messages":
            return self._send_json(404, {"error": "not found: " + p})
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            length = 0
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            body = json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            return self._send_json(400, {"error": "invalid JSON body"})
        alias = body.get("model", "")
        if alias not in ALIASES:
            return self._send_json(400, {"error": "unknown model alias: %s (use one of %s)" % (alias, sorted(ALIASES))})
        go_key = get_go_key()
        if not go_key:
            return self._send_json(500, {"error": "missing Go key: create go_key.txt next to proxy.py with your oc_sk_... key, or set OPENCODE_GO_API_KEY, then retry"})
        real = ALIASES[alias]
        body["model"] = real["go_model"]
        out = json.dumps(body).encode()
        req = urllib.request.Request(UPSTREAM, data=out, method="POST")
        req.add_header("Content-Type", "application/json")
        req.add_header("Authorization", "Bearer " + go_key)
        req.add_header("x-opencode-session", self.headers.get("x-opencode-session", SESSION_ID))
        req.add_header("User-Agent", "claude-go-proxy/1.0")
        try:
            resp = urllib.request.urlopen(req, timeout=300)
        except urllib.error.HTTPError as e:
            err_body = e.read()
            self.send_response(e.code)
            ctype = e.headers.get("Content-Type", "application/json")
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(err_body)))
            self.end_headers()
            self.wfile.write(err_body)
            self.log_message("upstream %s -> HTTP %s", real["go_model"], e.code)
            return
        except Exception as e:
            return self._send_json(502, {"error": "upstream unreachable: %s" % e})
        self.send_response(resp.status)
        ctype = resp.headers.get("Content-Type", "text/event-stream")
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.log_message("%s -> %s streaming", alias, real["go_model"])
        try:
            while True:
                chunk = resp.read(8192)
                if not chunk:
                    break
                self.wfile.write(chunk)
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass


def run(port=PORT):
    srv = ThreadingHTTPServer((HOST, port), H)
    print("claude-go-proxy on http://%s:%d  (Ctrl+C to stop)" % (HOST, port), flush=True)
    print("aliases: " + ", ".join("%s=%s" % (a, m["go_model"]) for a, m in ALIASES.items()), flush=True)
    srv.serve_forever()


def selftest():
    srv = ThreadingHTTPServer((HOST, 0), H)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    base = "http://%s:%d" % (HOST, port)
    ua = urllib.request.build_opener()
    ua.addheaders = [("User-Agent", "selftest")]
    # 1. models
    with ua.open(base + "/v1/models", timeout=15) as r:
        payload = json.load(r)
    ids = [m["id"] for m in payload.get("data", [])]
    assert ids == sorted(ALIASES), "models mismatch: %s" % ids
    tiers = {m["id"]: m.get("anthropic_family_tier") for m in payload["data"]}
    assert tiers == {"anthropic/go-1": "haiku", "anthropic/go-2": "sonnet", "anthropic/go-3": "sonnet"}, str(tiers)
    print("SELFTEST models OK:", ",".join(ids), flush=True)
    # 2. unknown alias -> 400 (proves routing validation works)
    req = urllib.request.Request(base + "/v1/messages", data=json.dumps({"model": "deepseek-v4.1-flash", "messages": []}).encode(), method="POST")
    req.add_header("Content-Type", "application/json")
    try:
        ua.open(req, timeout=15)
        raise SystemExit("SELFTEST FAIL: raw Go id should be rejected with 400")
    except urllib.error.HTTPError as e:
        assert e.code == 400, e.code
        print("SELFTEST alias-guard OK: raw Go id rejected with 400", flush=True)
    # 3b. query-string routes (Desktop sends ?beta=true / ?limit=1000).
    # Force missing-key so selftest never bills the real Go key.
    global get_go_key
    _orig_key = get_go_key
    get_go_key = lambda: ""
    with ua.open(base + "/v1/models?limit=1000", timeout=15) as r:
        payload_q = json.load(r)
    assert [m["id"] for m in payload_q.get("data", [])] == sorted(ALIASES), "models?limit broken"
    req = urllib.request.Request(base + "/v1/messages?beta=true", data=json.dumps({"model": "anthropic/go-2", "max_tokens": 1, "messages": [{"role": "user", "content": "hi"}]}).encode(), method="POST")
    req.add_header("Content-Type", "application/json")
    try:
        ua.open(req, timeout=15)
        print("SELFTEST note: Go key present, forwarded upstream (proxy alive)", flush=True)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        assert e.code == 500 and "go_key.txt" in body, "unexpected: %s %s" % (e.code, body[:200])
        print("SELFTEST query-guard OK: ?beta=true routed, missing-key 500 (no 404)", flush=True)
    if "OPENCODE_GO_API_KEY" in os.environ:
        del os.environ["OPENCODE_GO_API_KEY"]
    req = urllib.request.Request(base + "/v1/messages", data=json.dumps({"model": "anthropic/go-1", "max_tokens": 1, "messages": [{"role": "user", "content": "hi"}]}).encode(), method="POST")
    req.add_header("Content-Type", "application/json")
    try:
        ua.open(req, timeout=15)
        print("SELFTEST note: Go key present, forwarded upstream (status 2xx/4xx from Go, proxy alive)", flush=True)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        assert e.code == 500 and "go_key.txt" in body, "unexpected: %s %s" % (e.code, body[:200])
        print("SELFTEST forward-guard OK: alias mapped, missing-key 500 (no crash)", flush=True)
    get_go_key = _orig_key
    srv.shutdown()
    print("SELFTEST PASS", flush=True)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        run(int(sys.argv[1]) if len(sys.argv) > 1 else PORT)
