"""The Pond: serves the chat page and passes chats to a local llama-server. Conversations are never stored:
the browser tab holds the history and sends it with each message."""
import argparse, http.client, json, os, socket, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("--port", type=int, default=8787)
ap.add_argument("--llama-port", type=int, default=8972)
ap.add_argument("--settings", required=True, help="ducks/26b/settings.json or ducks/12b/settings.json")
ap.add_argument("--ducks", type=int, default=5, help="replies generated at once")
ap.add_argument("--ctx", type=int, default=8192, help="context per chat")
ap.add_argument("--lan", action="store_true", help="let other devices on this network connect")
ap.add_argument("--public", metavar="ADDRESS", help="also accept visitors at this public IP or domain (implies --lan)")
A = ap.parse_args()
A.lan = A.lan or bool(A.public)
CFG = json.load(open(A.settings))
MAX_NEW = CFG["max_tokens"]
slots, lock, waiting = threading.BoundedSemaphore(A.ducks), threading.Lock(), 0


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))  # no traffic is sent; this only picks the local interface
        return s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()


HOSTS = {f"localhost:{A.port}", f"127.0.0.1:{A.port}"}
if A.lan and lan_ip():
    HOSTS |= {f"{lan_ip()}:{A.port}", f"{socket.gethostname().lower()}:{A.port}"}


def llama(method, path, body=None, timeout=300):
    c = http.client.HTTPConnection("127.0.0.1", A.llama_port, timeout=timeout)
    c.request(method, path, json.dumps(body) if body is not None else None, {"Content-Type": "application/json"})
    return c, c.getresponse()


def count(text):
    c, r = llama("POST", "/tokenize", {"content": text})
    try:
        return len(json.load(r)["tokens"]) + 8
    finally:
        c.close()


def check(d):
    ms = d.get("messages") if isinstance(d, dict) else None
    if not isinstance(ms, list) or not 1 <= len(ms) <= 400 or len(ms) % 2 == 0:
        raise ValueError("bad messages")
    out = []
    for i, m in enumerate(ms):
        role = "assistant" if i % 2 else "user"
        if not isinstance(m, dict) or m.get("role") != role or not isinstance(m.get("content"), str):
            raise ValueError("bad messages")
        out.append({"role": role, "content": m["content"][:12000]})
    return out


def fit(ms):
    """Drop the oldest exchanges only when a chat outgrows the context window."""
    room, sizes, dropped = A.ctx - MAX_NEW - 64, [count(m["content"]) for m in ms], 0
    while sum(sizes) > room and len(ms) > 1:
        ms, sizes, dropped = ms[2:], sizes[2:], dropped + 2
    if sum(sizes) > room:
        raise ValueError("too long")
    return ms, dropped


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):  # no request logs
        pass

    def reply(self, code, body, kind="application/json"):
        b = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        for k, v in {"Content-Type": kind, "Content-Length": len(b), "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
                     "Content-Security-Policy": "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"}.items():
            self.send_header(k, str(v))
        self.end_headers()
        self.wfile.write(b)

    def ok_host(self):
        host = self.headers.get("Host", "").lower()
        # the router may map any outside port here, so the public address matches with or without one
        if host in HOSTS or (A.public and host.rsplit(":", 1)[0] == A.public.lower()):
            return True
        self.close_connection = True
        self.reply(403, {"error": "unknown host"})
        return False

    def do_GET(self):
        if not self.ok_host():
            return
        if self.path.split("?")[0] == "/":
            return self.reply(200, open(os.path.join(HERE, "index.html"), "rb").read(), "text/html; charset=utf-8")
        if self.path == "/api/status":
            try:
                c, r = llama("GET", "/health", timeout=3)
                ready = r.status == 200
                c.close()
            except OSError:
                ready = False
            return self.reply(200, {"ready": ready})
        self.reply(404, {"error": "not found"})

    def event(self, d):
        b = b"data: " + json.dumps(d).encode() + b"\n\n"
        self.wfile.write(b"%x\r\n%s\r\n" % (len(b), b))
        self.wfile.flush()

    def do_POST(self):
        global waiting
        if not self.ok_host():
            return
        self.close_connection = True
        n = int(self.headers.get("Content-Length") or 0)
        # a JSON content type means other websites can't post here without a CORS preflight, which is never granted
        if self.path != "/api/chat" or self.headers.get("Content-Type") != "application/json" or not 0 < n < 2_000_000:
            return self.reply(400, {"error": "bad request"})
        try:
            ms, dropped = fit(check(json.loads(self.rfile.read(n))))
        except ValueError as e:
            return self.reply(400, {"error": "too long" if str(e) == "too long" else "bad request"})
        except OSError:
            return self.reply(503, {"error": "asleep"})
        self.send_response(200)
        for k, v in {"Content-Type": "text/event-stream", "Cache-Control": "no-store", "Transfer-Encoding": "chunked", "Connection": "close"}.items():
            self.send_header(k, v)
        self.end_headers()
        got, up = False, None
        try:
            if dropped:
                self.event({"forgot": dropped})
            got = slots.acquire(blocking=False)
            if not got:
                with lock:
                    waiting += 1
                try:
                    while not got:
                        self.event({"wait": waiting})  # also notices when the tab has gone away
                        got = slots.acquire(timeout=1.5)
                finally:
                    with lock:
                        waiting -= 1
            up, r = llama("POST", "/v1/chat/completions", {"messages": ms, "stream": True, "max_tokens": MAX_NEW, **CFG["sampling"]})
            if r.status != 200:
                raise OSError("llama-server error")
            for line in r:
                if not line.startswith(b"data: ") or line.startswith(b"data: [DONE]"):
                    continue
                ch = (json.loads(line[6:]).get("choices") or [{}])[0]
                t = (ch.get("delta") or {}).get("content")
                if t:
                    self.event({"t": t})
                if ch.get("finish_reason"):
                    self.event({"done": ch["finish_reason"]})
            self.wfile.write(b"0\r\n\r\n")
        except (BrokenPipeError, ConnectionResetError):
            pass  # tab closed or Stop pressed; closing the upstream connection stops generation
        except (OSError, http.client.HTTPException, ValueError):
            try:
                self.event({"error": "asleep"})
                self.wfile.write(b"0\r\n\r\n")
            except OSError:
                pass
        finally:
            if up:
                up.close()
            if got:
                slots.release()


if __name__ == "__main__":
    ThreadingHTTPServer.daemon_threads = True
    srv = ThreadingHTTPServer(("0.0.0.0" if A.lan else "127.0.0.1", A.port), H)
    print(f"🦆 The pond is open: http://localhost:{A.port}", flush=True)
    if A.lan and lan_ip():
        print(f"   On your network:  http://{lan_ip()}:{A.port}", flush=True)
    if A.public:
        print(f"   On the internet:  http://{A.public}  (if your router forwards port 80 to {A.port})", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
