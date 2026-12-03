# Post drafting

Write the post in the reply; never publish it.

- Limit: 280 weighted characters. A link counts 23, a bare domain such as `example.com` also counts 23, emoji count 2, Japanese and other full-width characters count 2, basic Latin counts 1. Check with `node <skill-dir>/scripts/count_post.mjs "<text>"` (exit 1 when over). The script is conservative (it treats any dotted word as a link, so it can over-count but not under-count); the X composer's own count is final.
- Give the finished text as one complete copy-ready block. No placeholders.
- Line 1 says what the product is or what just shipped. Then two to four of the hyped features, a few words each, in the same order as the video. End with the product URL.
- Mention the platforms, and free or open source only when the changelog or product page says so and there is room.
- One or two emoji at most, no more than two hashtags.
- The video attaches separately, so the post carries no video URL.
- Offer one alternative with a different angle (feature list versus one-line pitch).
- Add alt text for the video (one sentence: what the 45 seconds show) and note that a silent cut needs the feature names on screen to carry the message without sound.
