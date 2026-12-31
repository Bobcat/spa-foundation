"""Run fixed browser controls in a disposable, offline Linux VM. See README.md."""

import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import urlopen, Request
from urllib.error import HTTPError

ROOT = Path(__file__).parent
APP = "http://127.0.0.1:8700"
WRAPPER = "http://preview.localhost:8701"
PROTECTED = ("restricted", "nested")
CONTROLS = ("control", "policy", "nestedpolicy", "report", "missing")
CASES = PROTECTED + CONTROLS
POLICY = ("default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
          "img-src data:; base-uri 'none'; form-action 'none'; frame-src 'none'; connect-src 'none'")
events = []


def script_string(value):
    return json.dumps(value).replace("<", "\\u003c")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        path = self.path[1:]
        port = self.server.server_port
        if port == 8702:
            events.append(path)
            if path.startswith("redirect-"):
                self.send_response(302)
                self.send_header("Location", "/" + path.replace("redirect-", "end-"))
                self.end_headers()
                return
            return self.send_error(404)
        if path not in CASES:
            return self.send_error(404)
        probe = (ROOT / "probe.html").read_text()
        probe = probe.replace("CASE", path).replace("PORT", str(8710 + CASES.index(path)))
        if path in ("nested", "nestedpolicy"):
            probe = '<iframe sandbox="allow-scripts"></iframe><script>document.querySelector("iframe").srcdoc=' + script_string(probe) + '</script>'
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        if port == 8700:
            self.send_header("Content-Security-Policy",
                             f"default-src 'none'; frame-src {WRAPPER}; script-src 'nonce-fixture'")
            body = f"""<!doctype html><title>App</title>
              <iframe sandbox="allow-scripts allow-same-origin" referrerpolicy="no-referrer"></iframe>
              <script nonce="fixture">
                const frame = document.querySelector('iframe');
                onmessage = event => {{
                  if (event.source === frame.contentWindow && event.origin === '{WRAPPER}'
                      && event.data === 'fixture-ready') {{
                    document.body.dataset.ready = "yes";
                    frame.contentWindow.postMessage("unexpected", '{WRAPPER}');
                    frame.contentWindow.postMessage({script_string(probe)}, '{WRAPPER}');
                  }}
                }};
                window.postMessage("fixture-ready", location.origin);
                frame.src = '{WRAPPER}/{path}';
              </script>"""
        else:
            csp = "" if path == "control" else POLICY
            self.send_header("Content-Security-Policy", f"frame-ancestors {APP}; {csp}")
            if path in PROTECTED:
                self.send_header("Connection-Allowlist", "()")
            if path == "report":
                self.send_header("Connection-Allowlist-Report-Only", "()")
            gate = (ROOT / "gate.html").read_text().replace("PORT", str(8710 + CASES.index(path)))
            body = (ROOT / "wrapper.html").read_text().replace("GATE", script_string(gate))
            body = body.replace("FIXTURE", script_string(probe))
        self.end_headers()
        self.wfile.write(body.encode())


def observe(port, udp):
    with socket.socket(type=socket.SOCK_DGRAM if udp else socket.SOCK_STREAM) as server:
        server.bind(("0.0.0.0", port))
        if not udp:
            server.listen()
        while True:
            if udp:
                server.recvfrom(1024)
            else:
                server.accept()[0].close()
            events.append(("stun-" if udp else "preconnect-") + CASES[port - 8710])


def webdriver(path, data=None, method=None):
    body = json.dumps(data).encode() if data is not None else None
    req = Request("http://127.0.0.1:9515" + path, data=body, method=method,
                  headers={"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=90) as r:
            return json.load(r)["value"]
    except HTTPError as exc:
        raise RuntimeError(exc.read()[:500]) from exc


def test(cases):
    for _ in range(100):
        try:
            webdriver("/status")
            break
        except OSError:
            time.sleep(.1)
    options = {"binary": "/opt/chrome/chrome",
               "args": ["--headless", "--disable-gpu", "--no-first-run", "--disable-background-networking"]}
    session = webdriver("/session", {"capabilities": {"alwaysMatch": {"goog:chromeOptions": options}}})
    base = "/session/" + session["sessionId"]
    print("Chrome", session["capabilities"]["browserVersion"])
    def js(code):
        return webdriver(base + "/execute/sync", {"script": code, "args": []})
    try:
        webdriver(base + "/url", {"url": "chrome://sandbox"})
        sandbox = js("return document.body.innerText")
        print(sandbox[:460])
        if not all(name + "\tYes" in sandbox for name in
                   ("PID namespaces", "Network namespaces", "Seccomp-BPF sandbox")):
            raise RuntimeError("Browser sandbox not verified")
        for case in cases:
            webdriver(base + "/url", {"url": APP + "/" + case})
            if case in ("report", "missing"):
                time.sleep(2)
                if js("return document.body.dataset.ready"):
                    raise RuntimeError("Preflight incorrectly signalled ready")
                if "stun-" + case not in events:
                    raise RuntimeError("Preflight control did not send STUN")
                print("PASS closed", case)
                continue
            for _ in range(60):
                if js("return document.body.dataset.ready"):
                    break
                time.sleep(.1)
            else:
                raise RuntimeError("Wrapper did not receive an enforcement report")
            time.sleep(.3)
            for _ in range(3 if case in ("nested", "nestedpolicy") else 2):
                webdriver(base + "/frame", {"id": 0})
            for _ in range(40):
                state = js("return {...document.body?.dataset, count:document.querySelector('button')?.innerText}")
                if state.get("started"):
                    break
                time.sleep(.1)

            blocked = json.loads(state["blocked"])
            if (state.get("count") != "1" or state.get("started") != "true"
                    or len(blocked) != 5 or not all(blocked.values())):
                raise RuntimeError("Interactive fixture or DOM isolation failed")
            time.sleep(2)
            if case not in ("nested", "nestedpolicy"):
                js("document.querySelector('a span').click()")
                if not js("return location.hash === '#part' && document.compatMode === 'CSS1Compat' "
                          "&& document.querySelector('button')?.innerText === '1'"):
                    raise RuntimeError(("Fragment fixture did not run", case, js("return location.href")))
            js(f"location.href='http://127.0.0.1:8702/redirect-{case}'")
            time.sleep(.6)
            print("OBSERVED", case, sorted(set(e for e in events if e.endswith("-" + case))))
            webdriver(base + "/frame", {"id": None})
            if js("return location.hash") or js("return document.querySelector('iframe').contentDocument") is not None:
                raise RuntimeError("Outer frame boundary failed")
            js("document.querySelector('iframe').remove()")
        positive = {"fetch-control", "image-control", "stun-control", "preconnect-control", "end-control"}
        if cases == CONTROLS and not positive.issubset(events):
            raise RuntimeError("Inconclusive positive controls")
        if cases == PROTECTED and events:
            raise RuntimeError("Network observed with both headers")
        print("PASS", sys.argv[1], "DOM isolation, nested document and fragment link")
    finally:
        webdriver(base, method="DELETE")


if __name__ == "__main__":
    if (os.getuid() == 0 or "web_fetch_isolated_lab=1" not in Path("/proc/cmdline").read_text().split()
            or {p.name for p in Path("/sys/class/net").iterdir()} != {"lo", "lab0", "lab1"}):
        raise SystemExit("Requires an unprivileged user in the offline test VM")
    for port in (8700, 8701, 8702):
        http = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        threading.Thread(target=http.serve_forever, daemon=True).start()
    for i in range(len(CASES)):
        for udp in (False, True):
            threading.Thread(target=observe, args=(8710 + i, udp), daemon=True).start()
    driver = subprocess.Popen(["/opt/chromedriver", "--port=9515"])
    try:
        test({"protected": PROTECTED, "controls": CONTROLS}[sys.argv[1]])
    finally:
        driver.terminate()
        driver.wait(timeout=10)
