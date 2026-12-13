"""Guard the DevEco shortcut end to end, without needing a browser.

devecocli is a one-shot CLI: it prints help and exits, so it must NOT appear
as a "new conversation" tile (which opens a terminal expecting a session).
Instead the computer advertises deveco in its tools and the terminal key strip
offers a DevEco command alias that types `devecocli ` into the current shell.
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
proxy = text("tools/deveco_login_proxy.py")

# The Linux native agent has no x64 binary: the computer must advertise the
# runnable devecocli program under the deveco tool name.
assert '"deveco": "devecocli"' in agent, "agent must map deveco to the runnable devecocli program"
assert '"deveco") if find_tool(t)' in agent, "agent must advertise deveco when its program is found"
assert '"deveco": "DevEco"' in agent, "agent must label deveco"

# deveco must NOT be a conversation tile: app.js TOOLS drives the launch grid
# and begin.js APPS names those tiles. A tile would open a terminal that exits.
tools_map = app.split("const TOOLS = {")[1].split("};")[0]
assert "deveco" not in tools_map, "deveco must not be a launch-grid tool (devecocli is not a session)"
assert "deveco" not in begin.split("const APPS = {")[1].split("};")[0], "deveco must not be an app tile"

# The terminal key strip offers the typed command alias, gated on the tool.
assert "ALIAS_KEYS" in terminal and "devecocli " in terminal, "terminal must offer the DevEco command alias key"
assert "deveco" in terminal.split("ALIAS_KEYS")[1].split("];")[0], "alias key must be tied to the deveco tool"
assert "hasTool" in terminal and "device.tools" in terminal, "alias key must check the computer has deveco"

# relay tables still describe the tool for titles/statistics.
assert '"deveco"' in relay.split("SESSION_TOOLS = (")[1].split(")")[0], "relay must accept deveco session ids"
assert '"deveco": "DevEco"' in relay, "relay must label deveco"

# The LAN login proxy must stay scoped and tunnel HTTPS.
assert "ALLOWED_HOSTS" in proxy and "devecostudio.huawei.com" in proxy, "LAN login proxy must be scoped to Huawei hosts"
assert "do_CONNECT" in proxy and "_relay" in proxy, "LAN login proxy must tunnel HTTPS"

lan = text("tools/deveco_login_lan.sh")
assert "portproxy" in lan and "socat" in lan and "TCP-LISTEN" in lan, \
    "LAN login helper must print the Windows portproxy command and relay TCP on Linux"

print("DevEco guards passed: command alias key, no dead tile, LAN port-map login ready")
