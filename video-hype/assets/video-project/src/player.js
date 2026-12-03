// Timeline engine for the hype video.
//
// Every motion in the piece is a CSS animation whose delay places it on one global timeline.
// Nothing ever plays on its own: all animations are paused and window.__seek(t) sets their
// currentTime, so a frame is a pure function of t. The renderer steps t at 1/fps; the preview
// drives t from the soundtrack's clock.
(() => {
  const BPM = 128;
  const BEAT = 60 / BPM;
  const BAR = BEAT * 4;
  const BARS = 24;
  const DURATION = BARS * BAR;
  const CREATIVE_DEFAULTS = {
    campaign: 'all-in-one',
    hypeLevel: 'upbeat',
    motionIntensity: 'punchy',
    musicStyle: 'electronic',
    visualTheme: 'neon',
  };
  const CREATIVE_OPTIONS = {
    campaign: ['all-in-one', 'new-release', 'creator', 'developer'],
    hypeLevel: ['polished', 'upbeat', 'full-send'],
    motionIntensity: ['subtle', 'punchy', 'high-impact'],
    musicStyle: ['electronic', 'cinematic', 'funk', 'lofi', 'silent'],
    visualTheme: ['neon', 'sunset', 'ice'],
  };
  const creative = { ...CREATIVE_DEFAULTS, ...(window.HYPE_CREATIVE ?? {}) };
  const creativeProblems = [];
  for (const [setting, choices] of Object.entries(CREATIVE_OPTIONS)) {
    if (!choices.includes(creative[setting])) {
      creativeProblems.push(`creative.js: "${setting}" must be one of ${choices.join(', ')}.`);
      creative[setting] = CREATIVE_DEFAULTS[setting];
    }
  }
  const rendering = new URLSearchParams(location.search).has('render');
  const stage = document.getElementById('stage');

  document.documentElement.style.setProperty('--beat', `${BEAT}s`);
  document.documentElement.style.setProperty('--bar', `${BAR}s`);
  document.documentElement.classList.toggle('render', rendering);

  const CAMPAIGN_KICKERS = {
    'all-in-one': 'The complete toolkit',
    'new-release': 'What’s new',
    creator: 'Made for creators',
    developer: 'Built for developers',
  };
  const MOTION = {
    subtle: { speed: 1, distance: '0.25', scene: '1.012', slam: '1.08', drop: '1.06', blur: '2px', camera: '1', flash: '0.1', pop: '0.97', tile: '0.95' },
    punchy: { speed: 1, distance: '1', slam: '2.1', drop: '1.8', blur: '16px', camera: '1.014', flash: '1', pop: '0.4', tile: '0.6' },
    'high-impact': { speed: 0.82, distance: '1.3', slam: '2.6', drop: '2.6', blur: '22px', camera: '1.024', flash: '1.35', pop: '0.25', tile: '0.35' },
    // Legacy punch profiles retain their scene cut scale; the current subdued cut barely moves.
  };
  const THEMES = {
    neon: {},
    sunset: {
      '--bg': '#100910', '--ink': '#fffaf5', '--lav': '#ffd7c2', '--dim': 'rgba(255, 215, 195, 0.55)',
      '--blue': '#ef693c', '--violet': '#dc497d', '--pink': '#ff6b91', '--orange': '#ffab3d',
      '--green': '#c6e778', '--cyan': '#57d7cb', '--red': '#ef4f50', '--accent': '#ef693c',
      '--surface': '#1d1321', '--surface-2': '#342032', '--line': 'rgba(255, 210, 170, 0.16)',
      '--glow-a': 'rgba(234, 91, 68, 0.36)', '--glow-b': 'rgba(241, 125, 64, 0.32)', '--glow-c': 'rgba(255, 110, 145, 0.15)',
    },
    ice: {
      '--bg': '#060e1a', '--ink': '#f3fbff', '--lav': '#cce8ff', '--dim': 'rgba(190, 225, 255, 0.55)',
      '--blue': '#31b8f5', '--violet': '#567dff', '--pink': '#af8fff', '--orange': '#ffb55e',
      '--green': '#65e5d2', '--cyan': '#61e8ff', '--red': '#ff657b', '--accent': '#31b8f5',
      '--surface': '#0d1c30', '--surface-2': '#152b45', '--line': 'rgba(160, 215, 255, 0.17)',
      '--glow-a': 'rgba(49, 184, 245, 0.32)', '--glow-b': 'rgba(86, 125, 255, 0.35)', '--glow-c': 'rgba(97, 232, 255, 0.12)',
    },
  };
  const motion = MOTION[creative.motionIntensity];
  const theme = THEMES[creative.visualTheme];
  for (const [name, value] of Object.entries(theme)) document.documentElement.style.setProperty(name, value);
  document.documentElement.style.setProperty('--motion-speed', motion.speed);
  document.documentElement.style.setProperty('--motion-distance', motion.distance);
  document.documentElement.style.setProperty('--motion-scene', motion.scene ?? '1.05');
  document.documentElement.style.setProperty('--motion-slam', motion.slam);
  document.documentElement.style.setProperty('--motion-drop', motion.drop);
  document.documentElement.style.setProperty('--motion-blur', motion.blur);
  document.documentElement.style.setProperty('--motion-camera', motion.camera);
  document.documentElement.style.setProperty('--motion-pop', motion.pop);
  document.documentElement.style.setProperty('--motion-tile', motion.tile);

  // "2" = 2 beats, "0.3s" = seconds.
  const time = (v) => (String(v).trim().endsWith('s') ? parseFloat(v) : parseFloat(v) * BEAT);

  // ---- Release content (content.js) ----------------------------------------------------------

  const problems = creativeProblems;
  const ACCENTS = ['blue', 'violet', 'pink', 'orange', 'green', 'cyan', 'red'];
  const TILE_STEP = { 3: 4, 4: 3, 5: 2, 6: 2 }; // beats between tiles, so the grid is full by beat 12
  const el = (tag, cls, text) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  };

  // Each visual returns the element shown at the top of a tile. `at` is the tile's start in beats.
  const VISUALS = {
    compare(v) {
      const root = el('div', 'tv v-compare');
      root.style.setProperty('--ratio', Math.max(0.08, Math.min(1, v.ratio ?? 0.5)));
      for (const [label, on] of [[v.from, false], [v.to, true]]) {
        const row = el('div', on ? 'fmt on' : 'fmt');
        row.append(el('b', '', label), el('i', on ? 'size small' : 'size big'));
        root.append(row);
      }
      return root;
    },
    toggle(v) {
      const root = el('div', 'tv v-toggle');
      const seg = el('div', 'seg');
      seg.append(el('i', 'thumb'), el('span', '', v.from), el('span', 'on', v.to));
      root.append(seg);
      if (v.caption) root.append(el('em', '', v.caption));
      return root;
    },
    emoji(v) {
      const root = el('div', 'tv v-emoji');
      const [a, b, c] = v.emoji ?? [];
      const picked = el('span', 'e e2');
      picked.append(el('i', 'grip'), document.createTextNode(b ?? ''));
      root.append(el('span', 'e e1', a ?? ''), picked, el('span', 'e e3', c ?? ''));
      return root;
    },
    slider(v, at) {
      const root = el('div', 'tv v-slider');
      const from = v.from ?? 100;
      const to = v.to ?? 50;
      const max = Math.max(from, to, 1);
      const unit = v.unit ?? '%';
      root.style.setProperty('--p0', from / max);
      root.style.setProperty('--p1', to / max);
      const counter = (tag, format) => {
        const node = el(tag);
        Object.assign(node.dataset, { count: 'custom', from, to, at: at + 0.6, len: 1.6 });
        node.__format = format;
        return node;
      };
      const value = (n) => `${Math.round(n)}${unit}`;
      const slider = el('div', 'slider');
      slider.append(el('i', 'fill'), el('i', 'knob'));
      if (v.size) {
        const [w, h] = v.size;
        root.append(counter('strong', (n) => `${Math.round(w * n / max)} × ${Math.round(h * n / max)}`), slider, counter('b', value));
      } else {
        root.append(counter('strong', value), slider);
      }
      return root;
    },
    keys(v) {
      const root = el('div', 'tv v-keys');
      (v.keys ?? []).forEach((key, k) => {
        const cap = el('kbd', '', key);
        cap.style.setProperty('--k', k);
        root.append(cap);
      });
      return root;
    },
    stat(v) {
      const root = el('div', 'tv v-stat');
      root.append(el('strong', '', v.value));
      if (v.caption) root.append(el('em', '', v.caption));
      return root;
    },
    list() {
      const root = el('div', 'tv v-list');
      for (const t of ['t1', 't2', 't3']) {
        const row = el('div', 'row');
        row.append(el('i', t), el('span', 'l'), el('span', 'l s'));
        root.append(row);
      }
      return root;
    },
    panel(v) {
      const root = el('div', 'tv v-panel');
      const grid = el('div', 'grid');
      grid.append(el('i'), el('i', 'picked'), el('i'), el('i'));
      const pane = el('div', 'pane');
      const tags = el('div', 'tags');
      for (const tag of (v.tags ?? []).slice(0, 3)) tags.append(el('b', '', tag));
      pane.append(el('i', 'preview'), el('span', 'l'), tags);
      root.append(grid, pane);
      return root;
    },
  };

  const byId = (id) => document.getElementById(id);
  const setText = (id, text) => { byId(id).textContent = text ?? ''; };
  const required = (path, value) => {
    if (typeof value !== 'string' || !value.trim()) problems.push(`content.js: ${path} is required.`);
    return typeof value === 'string' ? value : '';
  };
  const exactly = (path, list, count) => {
    const items = Array.isArray(list) ? list : [];
    if (items.length !== count) problems.push(`content.js: ${path} needs exactly ${count} items, found ${items.length}.`);
    return items.slice(0, count);
  };

  {
    const content = window.HYPE_CONTENT ?? {};
    const brand = content.brand ?? {};
    const hero = content.hero ?? {};
    const name = required('brand.name', brand.name);
    byId('brand-mono').textContent = (Array.from(name.trim())[0] ?? '').toUpperCase();
    setText('hero-release', hero.release);
    setText('hero-kicker', hero.kicker || CAMPAIGN_KICKERS[creative.campaign]);
    setText('hero-lead', hero.headline);
    setText('hero-highlight', required('hero.highlight', hero.highlight));
    setText('hero-subline', hero.subline);
    setText('bug-text', [name, hero.release].filter(Boolean).join(' · '));
    setText('outro-name', name);
    setText('outro-url', required('brand.url', brand.url));
    setText('outro-footer', brand.footer);
    const platforms = Array.isArray(brand.platforms) ? brand.platforms : [];
    if (platforms.length < 1 || platforms.length > 3) problems.push(`content.js: brand.platforms needs 1 to 3 labels, found ${platforms.length}.`);
    platforms.slice(0, 3).forEach((label, i) => {
      const pill = el('b', 'plat-pill a-pop', label);
      pill.dataset.at = String(2.5 + i * 0.5);
      byId('outro-platforms').append(pill);
    });

    const pillars = content.pillars ?? {};
    setText('pillars-kicker', pillars.kicker);
    setText('pillars-title', required('pillars.title', pillars.title));
    setText('pillars-note', pillars.note);
    exactly('pillars.items', pillars.items, 3).forEach((item, i) => {
      const card = el('div', 'a-up');
      card.dataset.at = String(2 + i * 3);
      card.append(
        el('span', 'pillar-icon', required(`pillars.items[${i}].icon`, item.icon)),
        el('strong', '', required(`pillars.items[${i}].title`, item.title)),
        el('span', 'd', required(`pillars.items[${i}].detail`, item.detail)),
      );
      byId('pillars-items').append(card);
    });

    exactly('spotlights', content.spotlights, 2).forEach((spot, s) => {
      const scene = byId(s === 0 ? 'spot-a' : 'spot-b');
      scene.querySelector('.kicker').textContent = spot.kicker ?? '';
      scene.querySelector('h2').textContent = required(`spotlights[${s}].title`, spot.title);
      scene.querySelector('.spot-foot').textContent = spot.footnote ?? '';
      exactly(`spotlights[${s}].items`, spot.items, 3).forEach((item, i) => {
        const cell = el('div', 'a-up');
        cell.dataset.at = String(1.5 + i * 1.5);
        cell.append(
          el('kbd', '', required(`spotlights[${s}].items[${i}].key`, item.key)),
          el('strong', '', required(`spotlights[${s}].items[${i}].title`, item.title)),
          el('span', 'd', required(`spotlights[${s}].items[${i}].detail`, item.detail)),
        );
        scene.querySelector('.spot-items').append(cell);
      });
    });

    const news = content.whatsNew ?? {};
    const tiles = news.tiles ?? [];
    byId('new-pill').textContent = news.pill ?? '';
    byId('new-heading').textContent = required('whatsNew.heading', news.heading);
    byId('new-platforms').textContent = news.platforms ?? '';

    if (tiles.length < 3 || tiles.length > 6) problems.push(`content.js: whatsNew.tiles needs 3 to 6 tiles, found ${tiles.length}.`);
    const shown = tiles.slice(0, 6);
    const step = TILE_STEP[shown.length] ?? 2;
    const grid = document.getElementById('new-tiles');
    const slots = document.getElementById('new-slots');
    grid.classList.add(`n${shown.length}`);
    slots.classList.add(`n${shown.length}`);
    shown.forEach((tile, i) => {
      const name = `Tile ${i + 1} (“${tile.title}”)`;
      required(`${name} title`, tile.title);
      required(`${name} blurb`, tile.blurb);
      if (!ACCENTS.includes(tile.accent)) problems.push(`${name}: accent must be one of ${ACCENTS.join(', ')}.`);
      const build = VISUALS[tile.visual?.type];
      if (!build) problems.push(`${name}: unknown visual type “${tile.visual?.type}”. Use ${Object.keys(VISUALS).join(', ')}.`);
      const article = el('article', 'tile a-tile');
      article.dataset.at = i * step;
      article.style.setProperty('--n', i);
      article.style.setProperty('--accent', `var(--${ACCENTS.includes(tile.accent) ? tile.accent : 'blue'})`);
      article.append(build ? build(tile.visual, i * step) : el('div', 'tv'), el('h3', '', tile.title), el('p', '', tile.blurb));
      grid.append(article);
      slots.append(el('i'));
    });
  }

  // Shrinks any [data-fit] text until it fits one line. A hidden clone shrink-wraps the text so the
  // measurement does not depend on the scene's timing or on preview scaling.
  for (const node of document.querySelectorAll('[data-fit]')) {
    const max = Number(node.dataset.fit);
    const probe = node.cloneNode(true);
    probe.removeAttribute('id');
    for (const inner of probe.querySelectorAll('[id]')) inner.removeAttribute('id');
    probe.style.cssText = 'position:absolute;left:auto;right:auto;top:0;width:auto;visibility:hidden;animation:none;white-space:nowrap;';
    node.parentNode.appendChild(probe);
    const base = parseFloat(getComputedStyle(probe).fontSize);
    const widest = probe.offsetWidth;
    probe.remove();
    if (widest > max) node.style.fontSize = `${Math.floor(base * max / widest)}px`;
  }

  // ---- Timing attributes -> CSS variables ----------------------------------------------------

  for (const el of document.querySelectorAll('[data-bar]')) {
    el.style.setProperty('--start', `${parseFloat(el.dataset.bar) * BAR}s`);
    if (el.dataset.bars) el.style.setProperty('--dur', `${parseFloat(el.dataset.bars) * BAR}s`);
  }

  for (const el of document.querySelectorAll('[data-split]')) {
    const stagger = el.dataset.stagger ?? '0.03s';
    const cls = el.dataset.split;
    const words = el.textContent.trim().split(/\s+/);
    el.textContent = '';
    let i = 0;
    words.forEach((word, w) => {
      const wrap = document.createElement('span');
      wrap.className = 'word';
      for (const ch of Array.from(word)) {
        const span = document.createElement('span');
        span.className = `ch ${cls}`;
        span.textContent = ch;
        span.style.setProperty('--i', i++);
        span.style.setProperty('--stagger', stagger);
        wrap.appendChild(span);
      }
      el.appendChild(wrap);
      if (w < words.length - 1) el.appendChild(document.createTextNode(' '));
    });
  }

  for (const el of document.querySelectorAll('[data-at]')) el.style.setProperty('--at', `${time(el.dataset.at)}s`);
  for (const el of document.querySelectorAll('[data-d]')) el.style.setProperty('--d', `${time(el.dataset.d)}s`);
  for (const el of document.querySelectorAll('[data-stagger-children]')) {
    const step = time(el.dataset.staggerChildren);
    const base = el.dataset.at ? time(el.dataset.at) : 0;
    [...el.children].forEach((child, i) => child.style.setProperty('--at', `${base + i * step}s`));
  }

  // A flash on every cut; bigger on the three drops the soundtrack arranges around (bars 2, 17, 21).
  const flashes = document.getElementById('flashes');
  const DROPS = new Set([document.querySelectorAll('.scene')[1], byId('whats-new'), document.querySelector('.s-outro')].map((scene) => Number(scene.dataset.bar)));
  for (const scene of document.querySelectorAll('.scene')) {
    const bar = parseFloat(scene.dataset.bar);
    if (bar === 0) continue;
    const flash = document.createElement('i');
    flash.style.setProperty('--start', `${bar * BAR}s`);
    flash.style.setProperty('--peak', (DROPS.has(bar) ? 0.55 : 0.14) * motion.flash);
    flashes.appendChild(flash);
  }

  // Film grain hides banding in the dark gradients once the video is compressed.
  const grain = document.getElementById('grain');
  {
    const c = document.createElement('canvas');
    c.width = c.height = 256;
    const ctx = c.getContext('2d');
    const img = ctx.createImageData(256, 256);
    let s = 1234567;
    for (let i = 0; i < img.data.length; i += 4) {
      s = (s * 1664525 + 1013904223) >>> 0;
      const v = s >>> 24;
      img.data[i] = img.data[i + 1] = img.data[i + 2] = v;
      img.data[i + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
    grain.style.backgroundImage = `url(${c.toDataURL()})`;
  }

  // ---- Numeric readouts ----------------------------------------------------------------------

  const FORMATS = {
    timer: (v) => `${Math.floor(v / 60)}:${String(Math.floor(v % 60)).padStart(2, '0')}.${Math.floor((v * 10) % 10)}`,
    dur: (v) => `0:${String(Math.floor(v)).padStart(2, '0')}.${Math.floor((v * 10) % 10)}`,
    sq: (v) => `${Math.round(v)} × ${Math.round(v)}`,
  };
  const EASES = {
    linear: (p) => p,
    out: (p) => 1 - (1 - p) ** 3,
    inout: (p) => (p < 0.4 ? 3.9 * p ** 3 : 1 - ((1 - p) ** 2.6) * 2.83),
  };
  const counters = [...document.querySelectorAll('[data-count]')].map((el) => {
    const scene = el.closest('[data-bar]');
    const t0 = parseFloat(scene.dataset.bar) * BAR + time(el.dataset.at ?? 0);
    return {
      el, t0,
      len: time(el.dataset.len ?? 4),
      from: parseFloat(el.dataset.from ?? 0),
      to: parseFloat(el.dataset.to ?? 1),
      format: el.__format ?? FORMATS[el.dataset.count],
      ease: EASES[el.dataset.ease ?? 'out'],
    };
  });

  // ---- Seeking -------------------------------------------------------------------------------

  let animations = [];
  function seek(t) {
    const clamped = Math.max(0, Math.min(DURATION - 1e-4, t));
    const ms = clamped * 1000;
    for (const a of animations) a.currentTime = ms;
    for (const c of counters) {
      const p = Math.max(0, Math.min(1, (clamped - c.t0) / c.len));
      c.el.textContent = c.format(c.from + (c.to - c.from) * c.ease(p));
    }
    const frame = Math.round(clamped * 60);
    grain.style.backgroundPosition = `${(frame * 89) % 256}px ${(frame * 151) % 256}px`;
    return clamped;
  }

  async function init() {
    await document.fonts.ready;
    await Promise.all([...document.images].map(async (img) => {
      try {
        await img.decode();
      } catch {
        problems.push(`Image could not be loaded: ${img.getAttribute('src')}`);
      }
    }));
    animations = document.getAnimations();
    for (const a of animations) a.pause();
    validate();
    seek(0);
    window.__duration = DURATION;
    window.__seek = seek;
    window.__problems = problems;
    window.__reviewTimes = reviewTimes();
    if (!rendering) preview();
    window.__ready = true;
  }

  // ---- Fitting and checks --------------------------------------------------------------------

  function lineCount(node) {
    const range = document.createRange();
    range.selectNodeContents(node);
    return new Set([...range.getClientRects()].map((r) => Math.round(r.top))).size;
  }

  // Split text is built from inline-block letters, so its rows are counted from the letters.
  function rows(node) {
    const letters = [...node.querySelectorAll('.ch')];
    return letters.length ? new Set(letters.map((c) => c.offsetTop)).size : lineCount(node);
  }

  function validate() {
    const scenes = [...document.querySelectorAll('.scene')];
    let end = 0;
    for (const scene of scenes) {
      const start = Number(scene.dataset.bar);
      const bars = Number(scene.dataset.bars);
      if (start !== end || bars <= 0) problems.push(`Timeline gap, overlap, or invalid duration at bar ${start}.`);
      end = start + bars;
    }
    if (end !== BARS) problems.push(`Timeline must end at bar ${BARS}, found ${end}.`);
    // Late in each scene every entrance has finished, so text is measured where it settles.
    for (const scene of scenes) {
      seek((Number(scene.dataset.bar) + Number(scene.dataset.bars) * 0.95) * BAR);
      for (const node of scene.querySelectorAll('[data-oneline]')) {
        const text = node.textContent.trim();
        if (!text) continue;
        const range = document.createRange();
        range.selectNodeContents(node);
        const box = range.getBoundingClientRect();
        if (rows(node) > 1) problems.push(`“${text}” wraps onto a second line. Shorten it.`);
        else if (box.left < 40 || box.right > 1880) problems.push(`“${text}” runs past the frame edge. Shorten it.`);
      }
      for (const cell of scene.querySelectorAll('.pillars > div, .spot-items > div')) {
        const title = cell.querySelector('strong').textContent;
        if (lineCount(cell.querySelector('strong')) > 1) problems.push(`“${title}” wraps in its card. Shorten it.`);
        if (lineCount(cell.querySelector('.d')) > 2) problems.push(`“${title}”: the detail runs past two lines. Shorten it.`);
        if (cell.scrollWidth > cell.clientWidth + 1) problems.push(`“${title}”: the card content is wider than the card. Shorten it.`);
        const key = cell.querySelector('kbd');
        if (key && key.offsetWidth > 200) problems.push(`“${title}”: the key label “${key.textContent}” is too wide. Use about 4 characters or fewer.`);
      }
      // Rows that must stay inside the frame as a whole (the outro platform pills).
      for (const row of scene.querySelectorAll('[data-bounds]')) {
        const boxes = [...row.children].map((child) => child.getBoundingClientRect());
        if (boxes.length && (Math.min(...boxes.map((b) => b.left)) < 40 || Math.max(...boxes.map((b) => b.right)) > 1880)) {
          problems.push('The outro platform row runs past the frame edge. Use fewer or shorter platform labels.');
        }
      }
    }
    const news = byId('whats-new');
    seek((Number(news.dataset.bar) + Number(news.dataset.bars) * 0.99) * BAR); // every tile has landed and settled
    document.querySelectorAll('#new-tiles .tile').forEach((tile, i) => {
      const title = tile.querySelector('h3');
      const name = `Tile ${i + 1} (“${title.textContent}”)`;
      if (lineCount(title) > 1) problems.push(`${name}: the title wraps. Shorten it to fit one line.`);
      if (lineCount(tile.querySelector('p')) > 2) problems.push(`${name}: the blurb runs past two lines. Shorten it.`);
      // An unbroken long word does not wrap; it is clipped by the tile instead.
      if (title.scrollWidth > title.clientWidth + 1 || tile.querySelector('p').scrollWidth > tile.querySelector('p').clientWidth + 1) {
        problems.push(`${name}: a word is wider than the tile. Shorten it.`);
      }
      // The tile clips its contents, so anything reaching the edge would be cut off.
      const box = tile.getBoundingClientRect();
      const clipped = [...tile.querySelectorAll('.tv *')].some((node) => {
        const r = node.getBoundingClientRect();
        return r.width > 0 && (r.left < box.left + 6 || r.right > box.right - 6);
      });
      if (clipped) problems.push(`${name}: the visual is wider than the tile. Use shorter labels or fewer items.`);
    });
    const heading = document.getElementById('new-heading').getBoundingClientRect();
    const platforms = document.getElementById('new-platforms').getBoundingClientRect();
    if (heading.right > platforms.left - 24 || lineCount(document.getElementById('new-heading')) > 1) {
      problems.push('whatsNew.heading is too long for the header. Shorten it.');
    }
  }

  // Two frames per scene (early and late), plus one as each "what's new" tile lands.
  function reviewTimes() {
    const times = [];
    for (const scene of document.querySelectorAll('.scene')) {
      for (const share of [0.35, 0.9]) times.push((parseFloat(scene.dataset.bar) + parseFloat(scene.dataset.bars) * share) * BAR);
    }
    const newsStart = Number(document.getElementById('whats-new').dataset.bar) * BAR;
    for (const tile of document.querySelectorAll('#new-tiles .tile')) times.push(newsStart + (parseFloat(tile.dataset.at) + 1.5) * BEAT);
    times.push(DURATION - 0.05);
    return [...new Set(times.map((t) => Math.round(t * 100) / 100))].sort((a, b) => a - b);
  }

  // ---- Preview UI ----------------------------------------------------------------------------

  function preview() {
    if (problems.length) {
      const banner = document.createElement('div');
      banner.id = 'problems';
      banner.textContent = problems.join('\n');
      document.body.appendChild(banner);
    }
    const fit = () => {
      const scale = Math.min(innerWidth / 1920, (innerHeight - 56) / 1080);
      stage.style.transform = `scale(${scale})`;
      stage.style.left = `${(innerWidth - 1920 * scale) / 2}px`;
    };
    addEventListener('resize', fit);
    fit();

    const bar = document.createElement('div');
    bar.id = 'transport';
    bar.innerHTML = '<button type="button" aria-label="Play or pause">Play</button><input type="range" min="0" max="1" step="0.0005" value="0" aria-label="Scrub"><output></output>';
    document.body.appendChild(bar);
    const [button, range, readout] = bar.children;
    const audio = new Audio();
    let hasAudio = false;

    let t = 0;
    let playing = false;
    let last = 0;
    let audioClock = false;
    let playRequest = 0;
    const show = () => {
      t = seek(t);
      range.value = t / DURATION;
      readout.textContent = `${t.toFixed(2)}s · bar ${(t / BAR).toFixed(2)}`;
    };
    const tick = (now) => {
      if (!playing) return;
      t = audioClock ? audio.currentTime : t + (now - last) / 1000;
      last = now;
      if (t >= DURATION - 0.02) { toggle(false); t = DURATION; }
      show();
      requestAnimationFrame(tick);
    };
    const startAudio = () => {
      if (!hasAudio || !playing) return;
      const request = ++playRequest;
      const failed = () => {
        if (!playing || request !== playRequest) return;
        hasAudio = false;
        audioClock = false;
        audio.pause();
        last = performance.now();
      };
      audio.currentTime = Math.min(t, DURATION - 0.01);
      try {
        Promise.resolve(audio.play()).then(() => {
          if (!playing || request !== playRequest) return;
          audio.currentTime = Math.min(t, DURATION - 0.01);
          audioClock = true;
        }, failed);
      } catch {
        failed();
      }
    };
    const toggle = (on = !playing) => {
      playing = on;
      button.textContent = playing ? 'Pause' : 'Play';
      if (playing) {
        if (t >= DURATION - 0.05) t = 0;
        startAudio();
        last = performance.now();
        requestAnimationFrame(tick);
      } else {
        playRequest++;
        audioClock = false;
        audio.pause();
      }
    };
    const jump = (to) => { t = to; if (hasAudio) audio.currentTime = Math.min(t, DURATION - 0.01); show(); };
    audio.addEventListener('canplaythrough', () => {
      hasAudio = true;
      startAudio();
    }, { once: true });
    if (creative.musicStyle !== 'silent') audio.src = '../out/hype-beat.wav';
    button.addEventListener('click', () => toggle());
    range.addEventListener('input', () => jump(range.value * DURATION));
    addEventListener('keydown', (e) => {
      if (e.code === 'Space') { e.preventDefault(); toggle(); }
      if (e.code === 'ArrowRight') jump(t + BEAT);
      if (e.code === 'ArrowLeft') jump(t - BEAT);
    });
    const initial = parseFloat(new URLSearchParams(location.search).get('t'));
    if (!Number.isNaN(initial)) t = initial;
    show();
  }

  init();
})();
