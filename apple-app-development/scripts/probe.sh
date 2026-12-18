#!/bin/bash
# Inventory only. Avoid names, device IDs, paths, logins and certificate subjects.
set -uo pipefail
export LC_ALL=C
if [ "$#" -ne 0 ]; then echo "Usage: bash probe.sh" >&2; exit 64; fi
if [ "$(uname -s)" != Darwin ]; then echo "Run on the build Mac" >&2; exit 1; fi
sw_vers -productVersion || exit 1
xcodebuild -version || exit 1
if ! xcodebuild -checkFirstLaunchStatus >/dev/null 2>&1; then
    echo "First launch status unresolved. Check Xcode setup." >&2
    exit 2
fi
xcodebuild -showsdks | awk '/-sdk /{print $NF}' | sort -u || echo "SDKs unknown"
xcrun simctl list runtimes available | awk '/^==/{next} NF{print $1,$2; n++} END{if (!n) print "No runtime rows"}' || echo "Runtime status unknown"
xcrun simctl list devices available | awk '
    /^--/{r=$0}
    /\(Booted\)/{n[r]++}
    END{for (r in n) print r,"booted",n[r]}
' || echo "Simulator status unknown"
security find-identity -v -p codesigning 2>/dev/null |
    awk '/valid identities found/{print "Signing identities visible:",$1; ok=1} END{if (!ok) exit 1}' || echo "Signing unknown"
# devicectl can list paired but offline hardware. A count does not prove reachability.
if rows=$(xcrun devicectl list devices --timeout 8 --hide-headers 2>/dev/null); then
    case "$rows" in
        "No devices found."|"No devices found") echo "No hardware listed" ;;
        "") echo "Hardware status unknown" ;;
        *) echo "Device output present. Inspect availability locally." ;;
    esac
else
    echo "Hardware status unknown"
fi
if system_profiler SPAudioDataType -timeout 8 2>/dev/null | grep 'Default Input Device: Yes' >/dev/null; then
    echo "Default audio input listed. Routing and permission untested."
else
    echo "Default audio input unconfirmed"
fi
