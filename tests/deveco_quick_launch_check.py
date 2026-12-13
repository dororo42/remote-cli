"""Guard the DevEco-to-opencode bridge, without needing a browser.

DevEco Code is an OpenCode derivative whose HarmonyOS toolchain is rejected on
Linux. This computer therefore exposes NO deveco tool/tile/alias: opencode and
codex carry a Linux-aware deveco-cli skill instead, and the LAN login helper is
kept for the few auth commands that do work. This guard pins that decision so
a future change cannot silently reintroduce a dead DevEco tile.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def text(path):
    return (ROOT / path).read_text(encoding="utf-8")


agent = text("agent-linux/agent.py")
relay = text("relay/relay.py")
app = text("web/app.js")
begin = text("web/begin.js")
terminal = text("web/terminal/terminal.js")

# No DevEco tool anywhere in the UI chain: no advertised tool, no tile, no
# alias key, no label. HarmonyOS work is handled by opencode + the skill.
assert "deveco" not in agent.lower(), "agent must not advertise a deveco tool"
assert "deveco" not in relay.lower(), "relay must not carry deveco tool tables"
for path, source in (("web/app.js", app), ("web/begin.js", begin),
                     ("web/terminal/terminal.js", terminal)):
    assert "deveco" not in source.lower(), f"{path} must not mention a deveco tool"
for path in ("web/me.js", "web/ui/switch.js", "web/ui/work.js", "web/chat/chat.js",
             "web/team-defaults.js", "web/terminal/bridge.js", "web/terminal/companion.js"):
    assert "deveco" not in text(path).lower(), f"{path} must not have deveco labels"
begin_apps = begin.split("const APPS = {")[1].split("};")[0]
assert "deveco" not in begin_apps, "no DevEco launch tile"

# The bridge lives in the AI tools' skill directories (user config, not repo):
# checked by the shell command in the handoff, not asserted here (outside ROOT).

# The LAN login helper and proxy stay: auth still works on Linux.
proxy = text("tools/deveco_login_proxy.py")
assert "ALLOWED_HOSTS" in proxy and "devecostudio.huawei.com" in proxy, "proxy must be scoped to Huawei"
assert "do_CONNECT" in proxy and "_relay_local" in proxy, "proxy must tunnel HTTPS and relay loopback callbacks"
lan = text("tools/deveco_login_lan.sh")
assert "portproxy" in lan and "socat" in lan and "TCP-LISTEN" in lan, "LAN helper must print Windows mapping and relay TCP"
assert "-u ALL_PROXY" in lan and "-u HTTPS_PROXY" in lan, "login must unset proxy vars: axios rejects socks5 ALL_PROXY with ERR_BAD_OPTION"

print("DevEco bridge guards passed: no dead tool/tile/alias, opencode skill + LAN login kept")
