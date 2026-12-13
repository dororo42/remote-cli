#!/bin/sh
# Host a DevEco Code login on this Linux computer and expose its callback to
# a Windows browser through plain TCP port mapping.
#
# How it works
# ------------
# devecocli listens for the callback on 127.0.0.1:<random port> and checks the
# Host header is 127.0.0.1:<port> or localhost:<port>. The Huawei page sends
# the callback from the *browser* as http://127.0.0.1:<port>/callback. A TCP
# tunnel preserves both the path and the Host header, so we can forward that
# request from the Windows browser to the CLI here without an HTTP proxy.
#
#    Windows browser --(netsh portproxy)--> Linux:PORT --(socat)--> 127.0.0.1:PORT (devecocli)
#
# Usage on this computer
# ----------------------
#   sh tools/deveco_login_lan.sh
#
# It prints the login URL and the exact Windows commands to run (as admin).
# Keep this script running until the Huawei page has been authorised.

set -eu
IP="${LAN_IP:-192.168.2.144}"
PORT="${1:-}"          # optional: reuse a port from an already running login

if [ -z "$PORT" ]; then
  BIN="$$"
  export PATH="/tmp/deveco-bin:$PATH"    # xdg-open shim captures the login URL
  URL_FILE="/tmp/deveco-url.txt"
  rm -f "$URL_FILE"
  mkdir -p /tmp/deveco-bin
  if [ ! -x /tmp/deveco-bin/xdg-open ]; then
    printf '#!/bin/sh\nprintf "%%s\\n" "$*" > /tmp/deveco-url.txt\n' > /tmp/deveco-bin/xdg-open
    chmod +x /tmp/deveco-bin/xdg-open
  fi
  # The CLI's axios reads ALL_PROXY and rejects socks5:// with ERR_BAD_OPTION.
  # Huawei is directly reachable here, so log in with the proxy vars unset.
  printf '\n' | env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY -u http_proxy -u https_proxy -u all_proxy \
    DEVECO_CLI_DEBUG=1 devecocli auth login > "/tmp/deveco-login.log" 2>&1 &
  echo "Waiting for the CLI to print its login URL..."
  for i in $(seq 1 40); do
    URL=$(cat /tmp/deveco-url.txt 2>/dev/null || true)
    [ -n "$URL" ] && break
    sleep 0.5
  done
  PORT=$(printf '%s' "$URL" | sed -n 's/.*[?&]port=\([0-9]*\).*/\1/p')
  [ -n "$PORT" ] || { echo "No login URL/port found; see /tmp/deveco-login.log"; exit 1; }
else
  URL="https://cn.devecostudio.huawei.com/console/DevEcoIDE/apply?port=$PORT&appid=1009"
  echo "Using port $PORT from an already running login; open its own URL from the CLI log for the code."
fi

echo
echo "Login URL: $URL"
echo "Callback port: $PORT"
echo "Linux IP: $IP"
echo
echo "--- Run once on the Windows machine (Administrator PowerShell) ---"
echo "netsh interface portproxy add v4tov4 listenaddress=127.0.0.1 listenport=$PORT connectaddress=$IP connectport=$PORT"
echo "netsh advfirewall firewall add rule name=DevEcoCallback dir=in action=allow protocol=TCP localport=$PORT"
echo
echo "--- Then open the login URL in the Windows browser ---"
echo "The callback http://127.0.0.1:$PORT/callback is mapped here and delivered to devecocli."
echo
echo "--- Cleanup on Windows after login ---"
echo "netsh interface portproxy delete v4tov4 listenaddress=127.0.0.1 listenport=$PORT"
echo "netsh advfirewall firewall delete rule name=DevEcoCallback"
echo

# Forward the mapped port to the CLI's loopback listener. socat is a raw TCP
# relay: the Host header and query string reach devecocli unchanged.
exec socat "TCP-LISTEN:$PORT,bind=$IP,fork,reuseaddr" "TCP:127.0.0.1:$PORT"
