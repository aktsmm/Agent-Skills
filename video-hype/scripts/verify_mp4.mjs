// Checks a rendered hype video against the expected spec. Exit 0 = pass, 1 = fail, 2 = could not run (NOT_RUN).
//   node verify_mp4.mjs <video.mp4> [--silent] [--draft]
//   node verify_mp4.mjs --probe-json <ffprobe.json> [--silent] [--draft]   (judge saved ffprobe output)
// Expected: MP4 container, 45.0 s video stream, 1920x1080, H.264, 60 fps (30 with --draft) with the
// matching frame count; AAC audio of about the same length unless --silent.
import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';

const args = process.argv.slice(2);
const flag = (name) => args.includes(`--${name}`);
const value = (name) => { const i = args.indexOf(`--${name}`); return i >= 0 ? args[i + 1] : undefined; };
const input = args.find((a) => !a.startsWith('--') && a !== value('probe-json'));

let probe;
if (value('probe-json')) {
  probe = JSON.parse(readFileSync(value('probe-json'), 'utf8'));
} else if (input) {
  const run = spawnSync('ffprobe', ['-v', 'error', '-show_entries', 'stream=codec_type,codec_name,width,height,r_frame_rate,avg_frame_rate,nb_frames,duration:format=duration,format_name', '-of', 'json', input], { encoding: 'utf8' });
  if (run.error || run.status !== 0) {
    console.log(`NOT_RUN: ffprobe failed (${run.error?.message ?? run.stderr.trim()})`);
    process.exit(2);
  }
  probe = JSON.parse(run.stdout);
} else {
  console.log('usage: verify_mp4.mjs <video.mp4> [--silent] [--draft]');
  process.exit(2);
}

const streams = probe.streams ?? [];
const video = streams.find((s) => s.codec_type === 'video');
const audio = streams.find((s) => s.codec_type === 'audio');
const fps = flag('draft') ? 30 : 60;
const rate = (text) => { const [n, d] = String(text ?? '0/1').split('/').map(Number); return d > 0 ? n / d : 0; };
const videoSeconds = Number(video?.duration ?? probe.format?.duration);
const frames = Number(video?.nb_frames);

const checks = [
  ['mp4 container', String(probe.format?.format_name ?? '').includes('mp4'), `${probe.format?.format_name}`],
  ['video 45.0 s', Math.abs(videoSeconds - 45) <= 0.1, `${videoSeconds}`],
  ['1920x1080', video?.width === 1920 && video?.height === 1080, `${video?.width}x${video?.height}`],
  ['H.264 video', video?.codec_name === 'h264', `${video?.codec_name}`],
  [`${fps} fps`, Math.abs(rate(video?.avg_frame_rate) - fps) < 0.05 && Math.abs(rate(video?.r_frame_rate) - fps) < 0.05, `avg ${video?.avg_frame_rate}, r ${video?.r_frame_rate}`],
  [`${45 * fps} frames`, Number.isFinite(frames) && Math.abs(frames - 45 * fps) <= 2, `${video?.nb_frames}`],
  flag('silent')
    ? ['no audio stream', !audio, audio ? audio.codec_name : 'none']
    : ['AAC audio 45 s', audio?.codec_name === 'aac' && Math.abs(Number(audio.duration ?? probe.format?.duration) - 45) <= 0.3, audio ? `${audio.codec_name} ${audio.duration}` : 'none'],
];

let failed = 0;
for (const [name, ok, found] of checks) {
  if (!ok) failed++;
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${name.padEnd(18)} found: ${found}`);
}
console.log(failed ? `FAILED (${failed})` : 'PASSED');
process.exit(failed ? 1 : 0);
