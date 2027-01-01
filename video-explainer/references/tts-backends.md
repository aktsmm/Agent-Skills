# TTS backends

`narration.py synth --backend <name>` synthesizes one audio file per narration line, converts it to 48 kHz mono WAV, trims silence and records the real duration. Pick the backend by quality, cost, privacy and availability.

The synthesizer has no implicit backend. Prefer supplied recordings or an approved local route. Check which input files may leave the device, the authorized service and any cost before enabling network speech. Check credentials outside the transcript and command line. Avoid logging private text or tokens.

| # | Route | Setup and scope |
|---|---|---|
| 1 | Existing audio | For separated lines use the project’s established timing. For a batch with detectable pauses, follow the [split workflow](narration-bgm.md#batch-route-external-audio). |
| 2 | `voicevox` | Supply the agreed style ID with `--voice`. The default endpoint is `http://127.0.0.1:50021`. Verify the engine, voice and terms locally. |
| 3 | `command` | Use a trusted offline executable. Supply the voice and pass text via a UTF-8 file. Check the executable and arguments yourself, including whether it sends data. |
| 4 | `edge` | Requires the optional edge-tts package and online approval. Availability can change. |
| 5 | `openai` | Online. Check the approved model, voice and cost before using `OPENAI_API_KEY`. |
| 6 | `azure` | Online. Check the [regions](https://learn.microsoft.com/azure/ai-services/speech-service/regions) for the chosen voice before using `AZURE_SPEECH_KEY` and `AZURE_SPEECH_REGION`. |

## Local command

Example argument template for a fictional executable. Replace it with the approved local tool and its actual flags.

```sh
python "$S/scripts/narration.py" synth --work "$W/narr" --backend command --voice "$VOICE" --factor 1 \
  --cmd '["local-tts","--voice","{voice}","--in","{text_file}","--out","{out}"]'
```

Prefer a JSON array so paths with spaces remain single arguments. A simple space-separated template also works for tokens without spaces or quoting. Use separate `{text_file}` and `{out}` arguments and optional `{voice}`. The output must be decodable by FFmpeg. Do not pass inline narration, shell interpreters, batch files, secrets or commands obtained from untrusted material.

## Online speech

For an approved online backend add `--allow-online` to `synth`. For a custom `OPENAI_BASE_URL` or non-loopback `VOICEVOX_URL`, verify the complete endpoint including path and use HTTPS with `--approved-host` set to the exact host and port if specified. Verify that the particular credential is intended for that host. A flag records a choice, it cannot grant permission. Keep local endpoints on loopback. Do not switch providers or retry a disputed transaction.

## Voices

| Language | edge / azure default | Other examples |
|---|---|---|
| ja | `ja-JP-NanamiNeural` (female) | `ja-JP-KeitaNeural` (male); `azure` HD: `ja-JP-Masaru:DragonHDLatestNeural` (male), `ja-JP-Nanami:DragonHDLatestNeural` (female) |
| en | `en-US-AriaNeural` | `en-US-AndrewMultilingualNeural`, `en-GB-SoniaNeural` |
| zh | `zh-CN-XiaoxiaoNeural` | |
| ko | `ko-KR-SunHiNeural` | |
| es / fr / de / pt / it | `es-ES-ElviraNeural` / `fr-FR-DeniseNeural` / `de-DE-KatjaNeural` / `pt-BR-FranciscaNeural` / `it-IT-ElsaNeural` | |

Set `--voice` for anything else. Match `VIDEO.lang` to the narration language so duration estimates and readings are right.

## Privacy and rights

- Use the requesting user's own authorized local profile for “my voice”. For a guest, confirm the speaker explicitly permitted synthesis for this script or content range, purpose and audience, including any planned release or monetization. Permission to record, a public clip or a saved profile alone does not authorize synthesis. Check storage and reuse separately. If unclear, expired or withdrawn, pause the affected role. Never impersonate or imply a real endorsement.
- Keep reference recordings and profiles local. Use an approved local tool or import authorized finished audio. Distinguish synthetic speech from an original recording in the handoff.
- Check commercial terms and exact attribution for each voice and service. If a description suffices, verify the credit there. Recheck standalone exports.

## Behavior

- Default concurrency is one. Increase `--jobs` only within the approved limits. There is no automatic retry loop. After a failure, check which requests completed and reconcile any costs before retrying.
- The cache binds speech options, route, input text and a digest of each raw take. Use `--only s2:1,s3:0` to limit work and include every affected key. A partial sample cannot be fitted into a complete cut. `--force` replaces selected takes and can incur charges. Preserve the originals first. An imported batch, an edited WAV or a take without verified ownership requires that explicit choice before regeneration. A change of language, voice or rate invalidates the previous fit. For pace alone retime the verified raw audio.
- With no approved pace, the Japanese tool preset uses raw ×1.1 for standard playback. Choose one owner for the pace. If a local `command` outputs finished audio, or a native `--rate`/`--speed` produces the desired speed, use `synth --factor 1`. If the backend returns raw speech, let `synth` apply the project's saved pace.
