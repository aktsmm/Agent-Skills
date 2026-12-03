// Counts an X (Twitter) post the way the composer does, to stay within 280.
//   node count_post.mjs "post text"      node count_post.mjs --file post.txt      (or pipe via stdin)
// Weights: links = 23; each emoji sequence (flags and keycaps included) = 2; code points in
// U+0000-10FF, U+2000-200D, U+2010-201F, U+2032-2037 = 1; everything else (CJK, full-width) = 2.
// Text is normalized to NFC first. Conservative on purpose: besides http(s) URLs, any dotted word
// ending in 2+ letters (example.com, notes.txt, v1.final) is counted as a link, so the result can
// over-count but not under-count. Confirm the final count in the X composer before posting.
import { readFileSync } from 'node:fs';

const LIMIT = 280;
const LINK_WEIGHT = 23;
const LINK = /https?:\/\/\S+|\b(?:[\p{L}\p{N}-]+\.)+\p{L}{2,}\b(?:\/\S*)?/giu;
const EMOJI = /\p{Extended_Pictographic}|\p{Regional_Indicator}|\u20E3/u;

const weightOf = (cp) => ((cp <= 0x10ff) || (cp >= 0x2000 && cp <= 0x200d) || (cp >= 0x2010 && cp <= 0x201f) || (cp >= 0x2032 && cp <= 0x2037) ? 1 : 2);

function count(raw) {
  const text = raw.normalize('NFC');
  const links = [...text.matchAll(LINK)].length;
  const rest = text.replace(LINK, '');
  let total = links * LINK_WEIGHT;
  for (const { segment } of new Intl.Segmenter('en', { granularity: 'grapheme' }).segment(rest)) {
    if (EMOJI.test(segment)) total += 2;
    else for (const ch of segment) total += weightOf(ch.codePointAt(0));
  }
  return { total, links };
}

const argv = process.argv.slice(2);
const fileIndex = argv.indexOf('--file');
const text = fileIndex >= 0 ? readFileSync(argv[fileIndex + 1], 'utf8') : argv.length ? argv.join(' ') : readFileSync(0, 'utf8');
const { total, links } = count(text.replace(/\r\n/g, '\n').replace(/\n$/, ''));
console.log(`${total}/${LIMIT} (links counted: ${links}) ${total <= LIMIT ? 'OK' : `OVER by ${total - LIMIT}`}`);
process.exit(total <= LIMIT ? 0 : 1);
