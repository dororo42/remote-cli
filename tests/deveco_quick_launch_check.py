"""Guard the DevEco quick-launch tile end to end, without needing a browser.

The tile is only useful when all three sides agree: the agent must discover a
program that really runs on Linux, the relay must label it, and the phone page
must draw it and name it. A change on one side alone leaves a dead button.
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

# The Linux native agent has no x64 binary: the tile must start devecocli,
# not the stub that only prints "no package for your platform".
assert '"deveco": "devecocli"' in agent, "agent must map deveco to the runnable devecocli program"
assert 'tool == "deveco"' in agent, "agent must give deveco its own argv (no conversation flags)"
assert '"deveco") if find_tool(t)' in agent, "agent must advertise deveco when its program is found"
assert '"deveco", "shell")' in agent, "start_terminal must accept deveco"
assert '"deveco": "DevEco"' in agent, "agent must label deveco"

# The relay keeps its own tool tables for session ids and display names.
assert '"deveco"' in relay.split("SESSION_TOOLS = (")[1].split(")")[0], "relay must accept deveco session ids"
assert '"deveco": "DevEco"' in relay, "relay must label deveco"

# The phone page draws term tiles from Object.keys(TOOLS) filtered by device.tools,
# and names a tile from TOOLS (app) or APPS. Both need the entry.
assert "deveco: 'DevEco'" in app, "web must name deveco for the launch tile"
assert "deveco: svg(" in app, "web must have a deveco icon"
assert "deveco: 'DevEco'" in begin, "begin must name deveco as an app"
assert "deveco: 'DevEco'" in terminal, "terminal page must label deveco sessions"

# The LAN login proxy must stay scoped to Huawei hosts and relay CONNECT
# tunnels (the callback is decided by the source IP, not by a rewritten Host).
proxy = text("tools/deveco_login_proxy.py")
assert "ALLOWED_HOSTS" in proxy and "devecostudio.huawei.com" in proxy, "LAN login proxy must be scoped to Huawei hosts"
assert "do_CONNECT" in proxy and "_relay" in proxy, "LAN login proxy must tunnel HTTPS to keep the callback on this host"

print("DevEco quick launch guards passed: agent, relay, phone page and LAN login proxy agree")
