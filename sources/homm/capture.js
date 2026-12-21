// Capture Börsenbrief lessons from the logged-in course page on ablefy (formerly elopage): first
// academy.investment-master-society.com, now academy.homm-longshort.com, course "Börsenbrief" (homm-longshort).
//
// How to run: open the course in Chrome, logged in, keep that tab in front, open the console (Cmd+Option+J),
// paste this whole file, press Enter. Allow "multiple downloads" if Chrome asks. Files land in ~/Downloads:
//   BBU_capture_<label>.json   the lessons (text, html, images, links), every 20 rows and at the end
//   BB_YYYY-MM.pdf             a monthly issue ("Ausgabe November 2026" -> BB_2026-11.pdf)
//   BBA_<lesson>.pdf           a file attached to an update
// Progress: window.__cap.done / window.__cap.total; stop early with window.__cap.running = false.
//
// What it captures:
// - With window.__capCfg = {label, jobs: [{category, from, to, reverse}]} set first: exactly those menu items.
// - Without it: every lesson in "Börsenbrief Updates" and "Börsenbriefe" that sits above the newest one already
//   saved (window.__capSince, or LAST_SAVED below). The menu lists the newest first. window.__capLabel names the file.
// - sources/homm/auto_capture.py runs this same file in a browser that stays logged in, without anyone at the keyboard.
//
// Why it waits the way it does (measured 2026-11-01 on "23.02.21 | Research China Water Affairs"):
// - The title changes about 7 s after the click while the OLD content is still shown, so a title match proves nothing.
// - A lesson can render in steps (text, then a product or file block), so the read waits for 2 s of DOM quiet.
//   A first version read too early: one study's row held another's text, others could be cut off.
// - Chrome throttles chained timers in hidden tabs to once a minute, so every wait is driven by DOM mutations.
//   The timers here start from mutation callbacks or serve only as upper bounds.
// - Large downloads are read with body.getReader(); fetch().blob() failed on files over about 20 MB.
(async () => {
  const LAST_SAVED = {'Börsenbrief Updates': '30.10.2026 | Portfolio Update', 'Börsenbriefe': 'Ausgabe Oktober 2026'};
  const MONTHS = {januar: '01', februar: '02', 'märz': '03', maerz: '03', april: '04', mai: '05', juni: '06', juli: '07', august: '08', september: '09', oktober: '10', november: '11', dezember: '12'};
  const norm = t => (t || '').replace(/\s+/g, ' ').trim();
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const catEl = name => Array.from(document.querySelectorAll('#lessons-menu-list .category-wrap')).find(k => norm(k.firstElementChild.textContent) === name);
  const menuNames = c => Array.from(c.querySelectorAll('.lesson-wrap')).map(w => norm((w.querySelector('.lesson-name') || {}).textContent));

  // Expand both categories and work out what is new, unless the caller set the jobs.
  const found = {};
  if (!window.__capCfg) {
    const since = window.__capSince || LAST_SAVED;
    const jobs = [];
    for (const [cat, last] of Object.entries(since)) {
      const c = catEl(cat);
      if (!c) { found[cat] = 'category not in the menu'; continue; }
      if (!c.querySelector('.lesson-wrap .lesson-name')) { c.firstElementChild.click(); for (let t = 0; t < 40 && !c.querySelector('.lesson-wrap .lesson-name'); t++) await sleep(250); }
      const names = menuNames(c);
      const i = names.indexOf(last);
      if (i < 0) { found[cat] = 'newest saved lesson "' + last + '" not in the menu; menu starts with: ' + names.slice(0, 3).join(' / '); continue; }
      found[cat] = names.slice(0, i);
      if (i > 0) jobs.push({category: cat, from: 0, to: i - 1, reverse: true});
    }
    console.log('Börsenbrief capture, new lessons:', found);
    if (!jobs.length) return found;
    window.__capCfg = {label: window.__capLabel || 'G', jobs};
  }

  const cfg = window.__capCfg;
  const S = window.__cap = {label: cfg.label, found, done: 0, total: 0, flagged: [], errors: [], rows: [], attachments: [], running: true, startedAt: Date.now()};
  const raw = () => { const el = document.querySelector('.cs-lesson-content'); return el ? el.innerText : ''; };
  const safe = t => t.normalize('NFKD').replace(/[̀-ͯ]/g, '').replace(/[^\w.-]+/g, '_').replace(/_+/g, '_').slice(0, 80);
  const issueName = n => { const m = n.toLowerCase().match(/ausgabe\s+(\S+)\s+(\d{4})/); return m && MONTHS[m[1]] ? 'BB_' + m[2] + '-' + MONTHS[m[1]] : null; };
  const fileName = (c, n, k) => {
    if (c === 'Börsenbriefe' && issueName(n)) return issueName(n) + (k > 1 ? '_Anhang' + (k > 2 ? k - 1 : '') : '');
    const prefix = c === 'Börsenbrief Updates' ? 'BBA_' : c === 'Sonder- & Plus-Studien' ? 'BBS_' : 'BBE_';
    return prefix + safe(n) + (k > 1 ? '_' + k : '');
  };
  const tagFor = n => { const m = n.match(/^(?:Nachtrag zum )?(\d{2})\.(\d{2})\.(\d{4}|\d{2})?\s*[|I]/); if (!m) return null; const [, d, mo, y] = m; return y ? new RegExp(d + '\\.' + mo + '\\.(20)?' + y.slice(-2)) : new RegExp(d + '\\.' + mo + '\\.'); };
  const wrapAt = job => job.category === 'Startseite' ? () => document.querySelector('#lessons-menu-list .menu-lessons-tree > .lesson-wrap') : i => catEl(job.category).querySelectorAll('.lesson-wrap')[i];
  const waitContent = (name, tag, before) => new Promise(resolve => {
    let fin = false, soft = null, hard = null, obs = null;
    const finish = why => { if (fin) return; fin = true; if (obs) obs.disconnect(); clearTimeout(soft); clearTimeout(hard); resolve(why); };
    const check = () => { if (norm(document.title) !== name) return; const t = raw(); if (!t.trim() || t === before) return; if (!tag || tag.test(t)) return finish('ok'); if (!soft) soft = setTimeout(() => finish('tagMissing'), 8000); };
    obs = new MutationObserver(check);
    obs.observe(document.documentElement, {subtree: true, childList: true, characterData: true});
    hard = setTimeout(() => finish('timeout'), 45000);
    check();
  });
  const settle = (quiet, max) => new Promise(resolve => {
    let fin = false, q = null, m = null, obs = null;
    const finish = () => { if (fin) return; fin = true; if (obs) obs.disconnect(); clearTimeout(q); clearTimeout(m); resolve(); };
    const arm = () => { clearTimeout(q); q = setTimeout(finish, quiet); };
    obs = new MutationObserver(arm);
    obs.observe(document.querySelector('.cs-lesson-content') || document.documentElement, {subtree: true, childList: true, characterData: true, attributes: true});
    m = setTimeout(finish, max);
    arm();
  });
  const getBlob = async href => { const r = await fetch(href); if (!r.ok) throw new Error('HTTP ' + r.status); const len = +r.headers.get('content-length') || 0; const type = r.headers.get('content-type') || ''; const reader = r.body.getReader(); const chunks = []; let got = 0; while (true) { const {done, value} = await reader.read(); if (done) break; chunks.push(value); got += value.length; } if (len && got !== len) throw new Error('incomplete'); return new Blob(chunks, {type}); };
  const save = (fn, blob) => { const l = document.createElement('a'); l.href = URL.createObjectURL(blob); l.download = fn; document.body.appendChild(l); l.click(); l.remove(); setTimeout(() => URL.revokeObjectURL(l.href), 120000); };
  const exportNow = () => save('BBU_capture_' + S.label + '.json', new Blob([JSON.stringify({source: location.hostname + ', course Börsenbrief (homm-longshort), capture.js', label: S.label, saved: new Date().toISOString(), complete: !S.running, found: S.found, errors: S.errors, flagged: S.flagged, lessons: S.rows}, null, 1)], {type: 'application/json'}));
  // A download is a "Herunterladen" button, or for an issue any link to a PDF.
  const isDownload = (a, c) => /Herunterladen/i.test(a.textContent || '') || (c === 'Börsenbriefe' && /\.pdf(\?|$)/i.test(a.href || ''));

  const plan = [];
  for (const job of cfg.jobs) { const idx = []; for (let i = job.from; i <= job.to; i++) idx.push(i); if (job.reverse) idx.reverse(); for (const i of idx) plan.push({job, i}); }
  S.total = plan.length;
  for (const {job, i} of plan) {
    if (!S.running) break;
    const w = wrapAt(job)(i);
    if (!w) { S.errors.push({category: job.category, index: i, error: 'menu item not found'}); S.done++; continue; }
    const name = norm(w.querySelector('.lesson-name').textContent);
    try {
      const before = raw(); w.click();
      const tag = tagFor(name);
      const how = await waitContent(name, tag, before);
      await settle(2000, 10000);
      if (norm(document.title) !== name) throw new Error('title did not change');
      const text = raw();
      const el = document.querySelector('.cs-lesson-content');
      const anchors = el ? Array.from(el.querySelectorAll('a')) : [];
      const files = []; let k = 0;
      for (const a of anchors.filter(x => isDownload(x, job.category))) {
        k++;
        try { const b = await getBlob(a.href); const fn = fileName(job.category, name, k) + (/pdf/.test(b.type) ? '.pdf' : ''); save(fn, b); files.push(fn); S.attachments.push({name, file: fn, mb: +(b.size / 1048576).toFixed(2)}); } catch (e) { S.errors.push({name, error: 'attachment: ' + String(e).slice(0, 60)}); }
      }
      const links = anchors.filter(x => !isDownload(x, job.category) && x.getAttribute('href') && !x.getAttribute('href').startsWith('#') && !/myablefy|elopage-storage|amazonaws/.test(x.href)).map(x => ({text: norm(x.textContent).slice(0, 80), href: x.href}));
      const images = el ? Array.from(el.querySelectorAll('img')).map(g => ({src: g.currentSrc || g.src, alt: g.alt || '', w: g.naturalWidth || 0, h: g.naturalHeight || 0})) : [];
      const frames = el ? Array.from(el.querySelectorAll('iframe, embed, object')).map(f => f.src || f.data || '').filter(Boolean) : [];
      const row = {category: job.category, index: i, name, lesson_id: new URLSearchParams(location.search).get('lesson_id'), how, verified: tag ? tag.test(text) : null, stale: text === before, text, html: el ? el.innerHTML : '', images, links, frames, attachments: files, videos: el ? el.querySelectorAll('iframe, video').length : 0, blocks: el ? el.querySelectorAll('.content-block').length : 0};
      S.rows.push(row);
      if (row.stale || row.verified === false || !text.trim()) S.flagged.push({name, how, stale: row.stale, verified: row.verified, chars: text.length});
      if (job.category === 'Börsenbriefe' && !files.length) S.flagged.push({name, issue_without_pdf: true, frames});
    } catch (e) { S.errors.push({name, error: String(e).slice(0, 80)}); }
    S.done++;
    if (S.rows.length && S.rows.length % 20 === 0) exportNow();
  }
  S.running = false; S.finishedAt = Date.now();
  exportNow();
  return 'capture ' + S.label + ' finished: ' + S.rows.length + ' lessons, ' + S.attachments.length + ' files, ' + S.errors.length + ' errors';
})();
