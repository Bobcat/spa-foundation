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
capture() {
    tcpdump -i any -n -l -Z root -s 256 'port 53 or port 5353 or portrange 8710-8716 or port 8702' \
        >"/run/$1.log" 2>"/run/$1.stats" &
    observer=$!
    trap 'kill -2 "$observer" 2>/dev/null || true' EXIT
    for i in {1..100}; do grep -q 'listening on' "/run/$1.stats" && break; sleep .05; done
    grep -q 'listening on' "/run/$1.stats"
    setpriv --reuid=1000 --regid=1000 --clear-groups env HOME=/tmp/browser-home python3 -u check.py "$1"
    kill -2 "$observer"
    wait "$observer"
    trap - EXIT
    grep -q '^0 packets dropped by kernel' "/run/$1.stats"
}
# Start with a clean guest. Late multicast packets from the controls cannot overlap.
capture protected
if grep -E '\.5353[ :]|\.8702[ :]|\.871[0-6][ :]|(restricted|nested)\.test' /run/protected.log; then
    echo "Unexpected network traffic"
    exit 1
fi
capture controls
for kind in dns frame navigation refresh connect fetch image; do
    grep -Fq "$kind-control.test" /run/controls.log || { echo "Missing DNS control for $kind"; exit 1; }
done
grep -Fq 'dns-nestedpolicy.test' /run/controls.log
grep -q '8712: UDP' /run/controls.log
grep -q '\.5353[ :]' /run/controls.log
echo 'PASS capture controls, no observed protected DNS, mDNS, preconnect or WebRTC traffic'
