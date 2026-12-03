# Creative brief options

Ask all five choices in one form. Each choice offers `おまかせ (recommended)` first; if the user picks it, or says to decide for them, use the recommended value. Skip any choice the request already states. Recommend the campaign angle from the features chosen in the changelog step, not from a fixed default.

| Setting | Question | Values (recommended first) |
| --- | --- | --- |
| `campaign` | What should this cut lead with? | `all-in-one` the core toolkit; `new-release` the newest shipped features; `creator` capture, make, share; `developer` record, explain, ship |
| `hypeLevel` | How energetic should it feel? | `upbeat` balanced; `polished` calmer, more refined; `full-send` bigger drums, fills, lift |
| `motionIntensity` | How bold is the movement? | `punchy` crisp; `subtle` softer travel and flashes; `high-impact` faster feel, larger hits |
| `musicStyle` | Which synthesized soundtrack? | `electronic` bright, beat-driven; `cinematic` pads and half-time drums; `funk` syncopated bass; `lofi` soft drums and vinyl texture; `silent` no audio |
| `visualTheme` | Which palette? | `neon` blue-violet; `sunset` orange, coral, pink; `ice` cyan, blue, violet |

## Applying the answers

- Start every new cut by resetting `src/creative.js` to the template defaults (`all-in-one`, `upbeat`, `punchy`, `electronic`, `neon`), then set only the chosen values. A project left from an earlier campaign holds that campaign's values, not defaults.
- `campaign` sets the title kicker when `hero.kicker` is empty; it does not change the scenes.
- All music is generated locally in Node, so there is nothing to license. `silent` removes any old WAV and the renderer then produces no audio stream.
- Keep 16:9, 1920x1080 and 45 seconds unless the user asks otherwise. Tempo and length are fixed: changing them means editing `BPM` and `BARS` in both `scripts/audio.mjs` and `src/player.js`.
