#!/bin/bash
# Only run in a disposable QEMU guest with no network adapter.
set -euo pipefail
cd "$(dirname "$0")"
grep -qw web_fetch_isolated_lab=1 /proc/cmdline
grep -qx QEMU /sys/class/dmi/id/sys_vendor
test "$EUID" = 0
test "$(ls /sys/class/net)" = lo
test -x /opt/chrome/chrome
test -x /opt/chromedriver
# WebRTC needs a route. The virtual cable ends inside this guest.
ip link add lab0 type veth peer lab1
ip link set lab0 up
ip link set lab1 up
ip addr add 192.0.2.1/24 dev lab0
ip addr add 192.0.2.2/32 dev lo
ip route add default via 192.0.2.3 dev lab0
mkdir -p /tmp/browser-home
chown 1000 /tmp/browser-home
tcpdump -i any -n -l -Z root -s 256 'port 53 or port 5353 or portrange 8710-8715 or port 8702' \
    >/run/observer.log 2>/run/observer.stats &
observer=$!
trap 'kill -2 "$observer" 2>/dev/null || true' EXIT
for i in {1..100}; do grep -q 'listening on' /run/observer.stats && break; sleep .05; done
grep -q 'listening on' /run/observer.stats
setpriv --reuid=1000 --regid=1000 --clear-groups env HOME=/tmp/browser-home python3 -u check.py
kill -2 "$observer"
wait "$observer"
trap - EXIT
grep -q '^0 packets dropped by kernel' /run/observer.stats
grep -q 'dns-control.test' /run/observer.log
grep -q '8710: UDP' /run/observer.log
if grep -E 'dns-(restricted|nested)\.test|\.871[23][ :]' /run/observer.log; then
    echo "Unexpected network traffic"
    exit 1
fi
echo 'PASS capture controls, no observed protected DNS, preconnect or WebRTC traffic'
