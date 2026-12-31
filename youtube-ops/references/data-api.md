# YouTube Data API operations

## Before the batch

Use a connection already approved for the channel and operation. If setup is requested, verify the project, enabled API, consent audience and [OAuth flow](https://developers.google.com/youtube/v3/guides/authentication) for the actual client. Use minimal scopes. Keep credentials and refresh state in private storage outside deliverables and version control. Do not initiate wider consent because a browser or caption step failed.

Read the project's remaining limits and the [official method costs](https://developers.google.com/youtube/v3/determine_quota_cost) on the day of the run. Budget uploads and search separately from general units. Include pagination, retries, thumbnails, caption readback, playlist changes and final verification. Reserve reads before starting writes. If capacity is insufficient, identify the safe subset or defer. Do not rotate projects or accounts to evade limits.

## Release by ID

- Match the authenticated channel and local media revision. Check existing uploads and pending records before [starting a transfer](https://developers.google.com/youtube/v3/docs/videos/insert). Inspect restrictions for the actual API project. Request only approved fields and stage privately. A private upload is not a scheduled release.
- Keep the session for a [resumable upload](https://developers.google.com/youtube/v3/guides/using_resumable_upload_protocol) private. Query the server's accepted offset after a break. Never start a second insert while the first may have succeeded. Capture the returned video ID immediately.
- For [updates](https://developers.google.com/youtube/v3/docs/videos/update), read the affected parts first. Preserve all applicable writable properties in each included part. Omitted fields can be cleared. Avoid sending status in a title-only edit. Check live visibility, schedule and caption state after every metadata pass.
- Schedule only a verified, never-public private upload. Convert the exact approved local time and named zone to a future RFC 3339 instant. Resolve ambiguous local times before saving. Verify [status.publishAt](https://developers.google.com/youtube/v3/docs/videos#status.publishAt) and privacy after reload. A past instant risks immediate publication.
- Read back `videos.list(part="status,contentDetails,processingDetails")` as the owner. Check the specific ID, privacy, schedule, nonzero duration against the local cut, successful processing and absence of failure or rejection. Recheck after the last mutation. If the approved workflow requires API proof, Studio evidence alone leaves that check pending unless an explicit exception defers it.
- Diagnose authorization, missing privileges, validation, quota and transient failures separately. On exhaustion pause affected writes. After reset or reauthentication compare prior and intended values on the same IDs before attempting only missing steps. Use [Studio](upload-workflow.md) for separately authorized visual checks.

## Timed captions

Check the [insert method](https://developers.google.com/youtube/v3/docs/captions/insert) and [download permissions](https://developers.google.com/youtube/v3/docs/captions/download). Upload-only credentials may be insufficient. Check the actual `youtube.force-ssl` or applicable partner authorization before writing. Do not request auto-sync for a timed SRT.

Inspect **all** [caption tracks](https://developers.google.com/youtube/v3/docs/captions) for the video. This check takes the list items, expected language and name, and any saved ID. It does not write.

```python
def check_caption(items, video_id, lang, name, track_id=None):
    matches = []
    for item in items:
        s = item["snippet"]
        if (s["videoId"], s["language"], s["name"]) != (video_id, lang, name):
            continue
        kind = str(s.get("trackKind", "")).casefold()
        if kind == "asr":
            continue
        if kind != "standard":
            raise ValueError("Inspect unexpected caption type")
        matches.append(item)
    if not matches and not track_id:
        return "NO_MATCH"
    if len(matches) != 1 or (track_id and matches[0]["id"] != track_id):
        raise ValueError("Reconcile missing, changed or ambiguous track")
    s = matches[0]["snippet"]
    if s["status"] == "failed":
        raise ValueError("Inspect caption failure before retry")
    return "SERVING" if s["status"] == "serving" and s["isDraft"] is False else "PENDING"
```

- `NO_MATCH` permits consideration of an approved first insert only after checking transfer history. Never treat a partial response as an empty list. If the ID changed or a different manual track exists, reconcile before replacing anything.
- Save the resulting ID. Hold on failure, ambiguity or `PENDING`. For `SERVING`, retrieve that exact manual track and compare every cue's text, line breaks and start/end times with the approved SRT. Report count, mismatches and maximum offset. If unavailable, record the missing proof. Burned-in text or automatic captions cannot establish this.
- Verify the viewer's language selector and replay the first, last and densest cues. Check visibility, order and [links](series.md) again after a switch.
