---
name: apple-app-development
description: "Build, debug and verify Swift and SwiftUI apps on a local or remote Mac with Xcode. Use for macOS, iPhone, Apple Watch, Simulator audio, signing and device testing (Macでアプリ開発、シミュレータで動作確認、実機テスト). Excludes general Mac administration and store marketing."
argument-hint: "App or project, platform, requested behavior, optional Mac workspace and test constraints"
user-invocable: true
license: CC BY-NC-SA 4.0
metadata:
  author: yamapan (https://github.com/aktsmm)
---

# Apple app development

## When to use

- “Macでアプリを作って”, “iPhoneのシミュレータで試して”, “Apple Watchでも動く？”, “Xcodeのビルドを直して”.
- Use for native macOS, iOS and watchOS development on a local or authorized remote Mac. General SSH setup, Mac administration and store marketing are outside scope.

## Decide and prepare

1. Identify the user-visible behavior, platforms and acceptance test. For a plan or question, limit work to inspection and advice. For implementation, follow the project's instructions and existing build, dependency and test conventions. Preserve unrelated edits.
2. On a remote Mac, verify the approved host key and exact workspace with a bounded read-only probe. Distinguish name resolution, reachability, authentication, folder access and GUI access. If session and host differ, compare an authorized host-side probe before changing settings. Never bypass host verification or copy keys. Check both trees for drift before syncing only owned files. Verify the hashes or commit on the build host and return changes to the authoritative tree.
3. Run `bash scripts/probe.sh` from this skill on the build Mac, or stream that script over an already verified SSH connection to `bash -s`. It checks the selected Xcode, SDKs, runtime and boot counts, visible signing identities, device listing and default input. Treat partial or denied results as unknown. If the selected tools are wrong, scope DEVELOPER_DIR to the verified Xcode for this process. Do not accept licenses, unlock keychains, or change system defaults automatically.

## Build and verify

- Use the [Xcode runbook](references/xcode.md) for destination selection, builds, tests, Simulator audio, recovery and device handoff. Preserve the existing workspace, scheme, signing and deployment target. For new work, implement the smallest end-to-end user action and its failure path before adding features.
- For macOS, run native tests and inspect the built app on the intended Mac. An SSH process can build without proving the GUI appeared. For iOS and watchOS, exhaust relevant Simulator and fixture tests before requesting hardware. A missing signing identity only blocks paths that require signing. A device SDK can still support an unsigned build when a Simulator runtime is absent.
- Select a project-specific simulator by verified UDID. Never assume the first booted device belongs to this task. Avoid resetting devices, deleting app data or stopping unrelated sessions. Get authorization before destructive changes, installing new platform components outside scope, account or signing changes, publication, distribution or spending.
- Respect permission prompts and consent. Never grant microphone access by command or start live capture without authorization. If blocked, keep testing with synthetic data. Keep private audio, device identifiers, credentials and personal settings out of commits and shared logs.
- Confirm the actual result with a screen, assertion, decoded output or other direct observation. Test cancellation, interruption or restart where relevant. Distinguish compile, install, launch, interaction, synthetic input and real hardware evidence. Report artifact location, tests and failures, residual uncertainty, and only the user action still required.
