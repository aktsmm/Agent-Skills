// What the video says. Edit this file for each release, then run `npm run review` and `npm run render`.
// The sample below is a fictional product; replace every value. The renderer refuses to run when
// text does not fit, so `npm run review` is the check.
//
// brand        the product shown in the badge, outro and monogram icon
//   name       one short word or two (the icon uses its first letter)
//   platforms  1 to 3 labels shown as pills in the outro
//   url        the call to action, about 20 characters or fewer
//   footer     one short line under the URL, or '' to omit
// hero         the title scene (bars 0-2)
//   release    the pill above the headline, such as 'Version 1.9'
//   kicker     optional; empty uses the campaign default from creative.js
//   headline / highlight   "Meet" + "Sample App." (the highlight is accented)
//   subline    one short line under the headline
// pillars      the core capabilities (bars 2-8): exactly 3 items
//   icon       one emoji; title about 14 characters; detail about 24 characters
// spotlights   exactly 2 scenes (bars 8-13, 13-17), each with exactly 3 items
//   key        a short glyph or word in the key cap (about 4 characters or fewer)
//   title      about 16 characters; detail about 28 characters
// whatsNew     3 to 6 tiles (bars 17-21)
//   title      one line, about 22 characters or fewer
//   blurb      one sentence, two lines at most (about 44 characters)
//   accent     blue | violet | pink | orange | green | cyan | red
//   visual     one of:
//     { type: 'compare', from: 'PNG', to: 'WebP', ratio: 0.42 }    two bars; the second shrinks to ratio (0-1) of the first
//     { type: 'toggle', from: 'H.264', to: 'H.265', caption: 'HEVC' }   a switch that flips from -> to
//     { type: 'emoji', emoji: ['😎', '🎉', '👀'] }                  three emoji; the middle one is selected and rotates
//     { type: 'slider', from: 100, to: 50, unit: '%', size: [1920, 1080] }   a slider; size (optional) shows scaled dimensions
//     { type: 'keys', keys: ['⌃', '⌥', '⌘', '1'] }                  key caps pressed in order (up to 5)
//     { type: 'stat', value: '60 fps', caption: 'GPU pipeline' }    one big number or word
//     { type: 'list' }                                              a menu of rows with thumbnails
//     { type: 'panel', tags: ['demo', 'bug', 'ui'] }                a grid with a details pane
// Only claim what the changelog says; a number in a visual (ratio, stat, slider) needs a source.
window.HYPE_CONTENT = {
  brand: {
    name: 'Sample App',
    platforms: ['macOS', 'Windows'],
    url: 'example.com',
    footer: 'Free and open source',
  },
  hero: {
    release: 'Version 1.0',
    kicker: '',
    headline: 'Meet',
    highlight: 'Sample App.',
    subline: 'macOS + Windows',
  },
  pillars: {
    kicker: 'One app',
    title: 'Capture. Create. Share.',
    items: [
      { icon: '📸', title: 'Screenshot', detail: 'Grab any region fast.' },
      { icon: '🎬', title: 'Video', detail: 'Mic and system audio.' },
      { icon: '🌀', title: 'GIF', detail: 'Record, trim, loop.' },
    ],
    note: 'Everything you need to show your work.',
  },
  spotlights: [
    {
      kicker: 'From first take',
      title: 'Keep the good parts.',
      items: [
        { key: 'Z', title: 'Zoom in', detail: 'Focus the moment.' },
        { key: 'X', title: 'Cut it', detail: 'Skip the extra.' },
        { key: 'R', title: 'Change speed', detail: 'Set your pace.' },
      ],
      footnote: 'Export an MP4 and keep an editable project.',
    },
    {
      kicker: 'Make it yours',
      title: 'Polish in one pass.',
      items: [
        { key: '→', title: 'Arrows', detail: 'Point at what matters.' },
        { key: '1·2', title: 'Numbered steps', detail: 'Walk through a flow.' },
        { key: '■', title: 'Redact', detail: 'Blur what to hide.' },
      ],
      footnote: 'Backgrounds, padding, and rounded corners.',
    },
  ],
  whatsNew: {
    pill: 'Version 1.0',
    heading: 'And so much more.',
    platforms: 'macOS + Windows',
    tiles: [
      {
        title: 'WebP screenshots',
        blurb: 'Smaller files with adjustable quality.',
        accent: 'cyan',
        visual: { type: 'toggle', from: 'PNG', to: 'WebP', caption: 'Your choice' },
      },
      {
        title: 'H.265 video',
        blurb: 'Pick the codec that fits your recording.',
        accent: 'red',
        visual: { type: 'toggle', from: 'H.264', to: 'H.265', caption: 'HEVC' },
      },
      {
        title: 'Emoji stickers',
        blurb: 'Drag, resize, and rotate stickers.',
        accent: 'orange',
        visual: { type: 'emoji', emoji: ['😎', '🎉', '👀'] },
      },
      {
        title: 'Scale your exports',
        blurb: 'Click the resolution, pick 10–100%.',
        accent: 'green',
        visual: { type: 'slider', from: 100, to: 50, unit: '%', size: [1920, 1080] },
      },
      {
        title: 'Thumbnail previews',
        blurb: 'Recent captures show up right in the menu.',
        accent: 'pink',
        visual: { type: 'list' },
      },
      {
        title: 'Your clips, organized',
        blurb: 'Preview, tag, and share in one place.',
        accent: 'blue',
        visual: { type: 'panel', tags: ['demo', 'bug', 'ui'] },
      },
    ],
  },
};
