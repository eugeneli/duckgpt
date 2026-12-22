"""Start the patched llama-server for a script, and stop it afterwards."""
import json, os, subprocess, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIZE = os.environ.get("DUCK", "26b")  # which model: 26b or 12b. Its files go in the folder of that name
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), SIZE)
DUCK = os.path.join(ROOT, "ducks", SIZE)
SETTINGS = json.load(open(os.path.join(DUCK, "settings.json")))
MODEL = os.path.join(ROOT, "models", SETTINGS["model"]["file"])
BIN = os.path.join(ROOT, "llama.cpp/build/bin")
PORT = 8971


class Server:
    def __init__(self, slots=8, args=(), env=None):
        cmd = [f"{BIN}/llama-server", "-m", MODEL, "-ngl", "99", "-c", str(1536 * slots), "-np", str(slots),
               "--host", "127.0.0.1", "--port", str(PORT), "--reasoning", "off", *args]
        self.process = subprocess.Popen(cmd, env={**os.environ, **(env or {})},
                                        stdout=subprocess.DEVNULL, stderr=open("server.log", "w"))

    def __enter__(self):
        for _ in range(240):
            if self.process.poll() is not None:
                raise SystemExit("The model didn't start, see server.log. Is the pond still open?")
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=2)
                return self
            except OSError:
                time.sleep(0.5)
        self.process.terminate()
        raise SystemExit("The model took too long to start, see server.log")

    def __exit__(self, *_):
        self.process.terminate()
        self.process.wait()

    def post(self, path, body):
        request = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", json.dumps(body).encode(),
                                         {"Content-Type": "application/json"})
        return json.load(urllib.request.urlopen(request, timeout=300))

    def chat(self, question, system=None, **options):
        messages = [{"role": "system", "content": system}] if system else []
        messages.append({"role": "user", "content": question})
        return self.post("/v1/chat/completions", {"messages": messages, **options})["choices"][0]["message"]["content"]
