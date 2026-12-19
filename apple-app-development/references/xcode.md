# Xcode runbook

## Select the route

Run from the verified project root on the Mac. Inspect manifests, lockfiles and repository scripts before executing project code. Prefer the project's tested command. Set shell variables below from actual discovery. Use a Bash array for the container, such as `container=(-workspace "$workspace")` or `container=(-project "$project")`. Do not combine both.

```bash
xcodebuild "${container[@]}" -list
xcodebuild "${container[@]}" -scheme "$scheme" -showdestinations
xcrun simctl list devices available
```

An SDK compiles an app. A runtime boots a simulated OS. An eligible destination also requires a compatible target, scheme and OS. Check each layer independently. When there are several booted devices, match the recorded UDID to the project, runtime and device type. If none is suitable, create a dedicated device from installed compatible IDs with `xcrun simctl create "$name" "$type" "$runtime"` and record its returned UDID locally.

## Build, run and inspect

Use a dedicated build directory outside tracked source. Check each exit status before continuing. Capture logs locally and use pipefail if filtering. Run only test actions configured by the scheme. A missing Test action is a coverage gap. Check the shared scheme and its test targets.

```bash
# iOS example. Boot only if currently shut down.
xcrun simctl bootstatus "$udid" -b
dest="platform=iOS Simulator,id=$udid"
args=("${container[@]}" -scheme "$scheme" -configuration Debug -destination "$dest" -derivedDataPath "$derived")
xcodebuild "${args[@]}" build
xcodebuild "${args[@]}" test
```

For a watch app choose the actual watchOS Simulator destination. Check pairing for a companion app. For macOS use a listed Mac destination and exercise native UI with the active user's GUI or a UI test. Do not use simctl to launch a Mac app.

For a simulator app derive the product path and bundle ID from the target's build settings. Verify they point to the new simulator build. After UI tests, relaunch without fixture arguments for the normal screen.

```bash
xcrun simctl install "$udid" "$app"
xcrun simctl launch "$udid" "$bundle"
xcrun simctl io "$udid" screenshot "$shot"
```

Inspect the captured screen after readiness. A launch PID alone proves little. Exercise the core action and verify persisted state after relaunch. Test cancel and recovery on isolated data. If a tap fails, inspect the accessibility hierarchy and hit region before extending timeouts.

When a WKWebView dialog should close in one tap, open it from a fresh screen. Tap Back or Close once and assert dismissal and the expected destination before any retry. If only a picker or keyboard closes, inspect initial focus and repeat from the same fresh state after the fix.

## When the runtime or device is unavailable

Try the relevant platform SDK and a compatible destination. For an independent watch target with a device SDK but no eligible scheme destination, this compile-only fallback can isolate source errors. Use the actual project, target, and isolated build folder. Substitute iphoneos for iPhone. Do not persist the signing override.

```bash
xcodebuild -project "$project" -target "$target" -configuration Release \
  -sdk watchos SYMROOT="$products" CODE_SIGNING_ALLOWED=NO build
```

Do not install unsigned device products. Check device pairing, trust, Developer Mode, team and profile only when needed. Zero identities in the SSH keychain search does not establish the account state in Xcode. Leave authentication and trust decisions to the user. Verify background behavior, wrist lowering, battery, hardware routes and interruptions on representative hardware.

## Audio and permissions

Confirm host input, Simulator input routing and the app's permission separately. Inspect Device > Sound > Sound Input or the simulator's settings inspector for the installed version. See [Apple's simulated environment guide](https://developer.apple.com/documentation/xcode/configuring-the-environment-of-a-simulated-device). A default input is insufficient proof of microphone access. On denial, verify the app's explanation and recovery without overriding privacy settings.

Use identical known samples through the production processing path for comparisons. Include silence, a short onset and immediate stop. Flush pending asynchronous results before closing output. Verify counts, timing and decoded content. Distinguish replayed fixtures from input through the mic, and a playback state from human listening. For authorized live checks, specify duration, stop, retention and deletion before capture.
