# Can a preview run inline scripts without sending traffic?

A fixed counter runs in a sandboxed `srcdoc`. The test observes the guest
network independently of the browser. It never accepts a file or a URL
from a user. This directory is a test fixture, separate from the viewer.

```text
http://127.0.0.1:8700           simulated app
└─ http://preview.localhost:8701   wrapper, allow-scripts allow-same-origin
   └─ about:srcdoc                 opaque origin, allow-scripts
      └─ about:srcdoc              extra frame in the nested test
```

[check.py](check.py) serves the exact policies and controls Chrome through
WebDriver. The app allows only its fixed script and wrapper. The wrapper
limits `frame-ancestors` to the app. In the protected cases it sends
`Connection-Allowlist: ()` and a CSP that allows inline scripts, inline
styles and data images. It denies network connections, URL frames, form
actions and base URLs.

## Results

Chrome for Testing 159.0.8154.112, headless Linux x86-64, 31 December 2026.
The browser reported PID and network namespaces and seccomp-BPF active.

| Case | What the guest observed |
| --- | --- |
| Sandbox, no outbound restrictions | Fetch, image, DNS prefetch, preconnect, STUN and a frame navigation followed by an HTTP redirect |
| Sandbox and CSP | DNS prefetch, preconnect and STUN still reached the guest listeners or packet capture |
| Both headers | Counter and fragment link worked. No traffic observed from the probes |
| Both headers, nested document | Same result |
| Report-only or missing allowlist | The fixed preflight sent STUN inside the guest. The wrapper never signalled ready |

The [preflight](gate.html) runs before the app sends the fixture. It
requires a `ReportingObserver` record of type `connection-allowlist`
with `connection = webrtc`, `disposition = enforce` and an empty allowlist.
[wrapper.html](wrapper.html) checks the source window and origin. Both
test pages know the exact fixture in advance so the wrapper can reject
any other input. The tests also check that the inner document cannot
read its ancestors, cookies or local storage, or navigate the top window.

## Repeat in a disposable guest

1. Prepare an x86-64 Linux guest with Bash, Python 3.12, iproute2,
   tcpdump, util-linux, fonts, Chrome for Testing at `/opt/chrome/chrome`
   and matching `/opt/chromedriver` with their libraries. Copy this
   directory into the guest. Provide a non-root user and group 1000.
2. Boot a fresh QEMU guest with `-nic none` and the guest kernel argument
   `web_fetch_isolated_lab=1`. Use no host shares, data or credentials.
   Only loopback should exist and be up. Set the guest resolver to
   `nameserver 127.0.0.1`. The run used kernel 6.8 and QEMU 8.2.
3. In this directory inside the guest, run `bash run.sh` as root.
   It creates a virtual link, starts packet capture and drops privileges
   for Chrome and WebDriver. Leave the browser sandbox enabled.
   Require exit code 0, both control observations and the final capture
   check. Discard the guest afterwards.

This is evidence for one build and these probes. It does not certify a
browser family, arbitrary pages or the eventual production wrapper.
Repeat the tests against the actual immutable wrapper and headers before
enabling preview. Keep preview disabled where enforcement is uncertain.
Frame sandboxing provides no hard CPU limit.
