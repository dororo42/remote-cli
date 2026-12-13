"""LAN HTTP proxy so a phone/another computer can finish DevEco Code login.

DevEco CLI starts a callback server on 127.0.0.1:<random port> and opens
`https://cn.devecostudio.huawei.com/console/DevEcoIDE/apply?port=...`.
Huawei sends the temp token back to the *client's* 127.0.0.1 on that port.
When the browser is on another LAN device, that callback lands on the wrong
machine. Routing that device's browser through this proxy makes the request
come from this computer, so Huawei's callback reaches the CLI here.

Usage:
    python3 tools/deveco_login_proxy.py [--port 8899] [--listen 0.0.0.0]

Then on the other device set the browser's HTTP proxy to
`http://192.168.2.144:8899` (this computer's LAN IP), and on this computer run
`devecocli auth login`. The proxy carries only the login pages; credentials
are entered on Huawei's own site, never here.
"""

import argparse
import http.server
import socket
import socketserver
import ssl
import threading
import urllib.parse
import urllib.request

# The Huawei login host is fixed by the CLI; keep the proxy scoped to it and
# the CLI's own callback URL so it cannot become an open relay.
ALLOWED_HOSTS = ("devecostudio.huawei.com", "huawei.com")
BASE = "tools/deveco_login_proxy.py"


class ThreadingProxy(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class ProxyHandler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        print("[proxy] " + (fmt % args), flush=True)

    def do_CONNECT(self):
        # HTTPS goes through a TLS tunnel; we cannot rewrite it and do not
        # need to (Huawei's callback is decided by the source IP of this
        # tunnel, which is this computer). Relay bytes in both directions.
        host, _, port = self.path.partition(":")
        if not self._allowed(host):
            self.send_error(403, "host not allowed")
            return
        try:
            upstream = socket.create_connection((host, int(port or 443)), timeout=20)
        except OSError as exc:
            self.send_error(502, str(exc))
            return
        self.send_response(200, "Connection Established")
        self.end_headers()
        self._relay(self.connection, upstream)

    def do_GET(self):
        self._forward()

    def do_POST(self):
        self._forward()

    def _allowed(self, host):
        host = host.lower().rstrip(".")
        return any(host == h or host.endswith("." + h) for h in ALLOWED_HOSTS) or host in ("127.0.0.1", "localhost")

    def _relay(self, client, upstream):
        def pump(src, dst):
            try:
                while True:
                    data = src.recv(65536)
                    if not data:
                        break
                    dst.sendall(data)
            except OSError:
                pass
            finally:
                try:
                    dst.shutdown(socket.SHUT_WR)
                except OSError:
                    pass

        threads = [threading.Thread(target=pump, args=(client, upstream), daemon=True),
                   threading.Thread(target=pump, args=(upstream, client), daemon=True)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

    def _forward(self):
        target = urllib.parse.urlsplit(self.path)
        if target.scheme not in ("http", "https") or not self._allowed(target.hostname or ""):
            self.send_error(403, "host not allowed")
            return
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else None
        headers = {key: value for key, value in self.headers.items()
                   if key.lower() not in ("proxy-connection", "connection", "host")}
        request = urllib.request.Request(self.path, data=body, headers=headers, method=self.command)
        context = ssl.create_default_context() if target.scheme == "https" else None
        try:
            with urllib.request.urlopen(request, timeout=30, context=context) as response:
                payload = response.read()
                self.send_response(response.status)
                for key, value in response.headers.items():
                    if key.lower() not in ("transfer-encoding", "connection"):
                        self.send_header(key, value)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
        except Exception as exc:  # the browser should see a normal proxy error
            self.send_error(502, str(exc))


def main():
    parser = argparse.ArgumentParser(description="LAN proxy for DevEco Code login callback")
    parser.add_argument("--port", type=int, default=8899, help="proxy port on this computer")
    parser.add_argument("--listen", default="0.0.0.0", help="bind address (default all LAN interfaces)")
    args = parser.parse_args()
    print(f"DevEco login proxy on http://{args.listen}:{args.port}; "
          "point the other device's HTTP proxy here, then run `devecocli auth login`.", flush=True)
    with ThreadingProxy((args.listen, args.port), ProxyHandler) as server:
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
