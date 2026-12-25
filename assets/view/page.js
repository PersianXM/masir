/* Live page. Config: {url, stamp, live, messages, text, locale}. */
(function (C) {
  const $ = (id) => document.getElementById(id), root = $('root'), T = C.text;
  let stamp = C.stamp, busy = false, timer;

  function toast(t) {
    const el = $('toast'); el.textContent = t; el.classList.add('on');
    clearTimeout(toast.t); toast.t = setTimeout(() => el.classList.remove('on'), 3200);
  }
  // Say "copied" only when the copy really worked; otherwise show the text to copy by hand.
  window.sendPrompt = async function (text) {
    let ok = false;
    try { await navigator.clipboard.writeText(text); ok = true; } catch (e) {
      const ta = document.createElement('textarea'); ta.value = text; ta.style.cssText = 'position:fixed;opacity:0';
      document.body.appendChild(ta); ta.select();
      try { ok = document.execCommand('copy'); } catch (e2) { ok = false; }
      ta.remove();
    }
    if (ok) return toast(T.copied);
    $('manualText').value = text; $('manual').showModal(); $('manualText').select();
  };

  const rows = () => [...root.querySelectorAll('[data-key]')];
  function snapshot() {
    const seen = new Map(), open = new Set();
    rows().forEach((r) => seen.set(r.dataset.key, r.dataset.v));
    root.querySelectorAll('details[open]').forEach((d) => open.add(d.dataset.d));
    return { seen, open };
  }
  function flash(el) {
    for (let d = el.parentElement.closest('details'); d; d = d.parentElement.closest('details')) d.open = true;
    el.classList.remove('hit'); void el.offsetWidth; el.classList.add('hit');
  }
  function wire() {
    if (C.messages) masirActions(root, C.messages);
    root.querySelectorAll('.jump').forEach((b) => {
      let i = 0;
      b.onclick = () => {
        const all = root.querySelectorAll('li[data-k="' + b.dataset.to + '"]');
        const el = all[i++ % all.length]; if (!el) return;
        flash(el); el.scrollIntoView({ block: 'center' });
      };
    });
  }
  // Where the keyboard is, as something that survives a redraw.
  function place() {
    const a = document.activeElement; if (!root.contains(a)) return () => {};
    const li = a.closest('[data-key]'), d = a.closest('details'), cls = a.classList.contains('go') ? '.go' : '.here';
    const find = (attr, v) => [...root.querySelectorAll('[data-' + attr + ']')].find((x) => x.dataset[attr] === v);
    return () => {
      const row = li && find('key', li.dataset.key), box = d && find('d', d.dataset.d);
      const el = a.matches('.ib') ? row && row.querySelector('.acts ' + cls) : a.matches('summary') ? box && box.querySelector('summary')
        : a.matches('.jump') ? root.querySelector('.jump[data-to="' + a.dataset.to + '"]') : null;
      if (el) el.focus({ preventScroll: true });
    };
  }
  // A new commit alone does not change the plan: replace only the lists at the end, quietly.
  function drawExtras(markup) {
    const box = root.querySelector('.extras'), next = new DOMParser().parseFromString(markup, 'text/html').querySelector('.extras');
    if (!box || !next) return;
    const old = snapshot(), back = place();
    box.innerHTML = next.innerHTML;
    box.querySelectorAll('details').forEach((d) => { if (old.open.has(d.dataset.d)) d.open = true; });
    back();
  }
  function draw(markup) {
    const old = snapshot(), y = scrollY, back = place();
    root.innerHTML = markup; wire();
    root.querySelectorAll('details').forEach((d) => { if (old.open.has(d.dataset.d)) d.open = true; });
    scrollTo(0, y); back();
    const changed = rows().filter((r) => old.seen.get(r.dataset.key) !== r.dataset.v);
    changed.forEach(flash);
    toast(changed.length ? T.changed.replace('{n}', changed.length.toLocaleString(C.locale)) : T.refreshed);
  }
  function status(ok, text) { $('live').classList.toggle('off', !ok); $('state').textContent = text; }
  const clock = () => new Date().toLocaleTimeString(C.locale, { hour: '2-digit', minute: '2-digit', second: '2-digit' });

  async function check() {
    if (busy || document.hidden) return;
    busy = true;
    let markup = null, planChanged = false;
    try {
      const s = await fetch('/stamp/' + C.url, { cache: 'no-store' });
      if (s.status === 404) { status(false, T.gone); return; }
      const now = await s.text();
      if (now !== stamp) {
        const f = await fetch('/frag/' + C.url, { cache: 'no-store' });
        if (!f.ok) { status(false, T.unreadable); return; } // keep the last good view, try again
        markup = await f.text(); planChanged = now.split('|')[0] !== stamp.split('|')[0]; stamp = now;
      }
      status(true, T.checked + ' ' + clock());
    } catch (e) { status(false, T.offline); return; } finally { busy = false; }
    if (markup !== null) (planChanged ? draw : drawExtras)(markup);
  }
  wire();
  if (C.live) {
    check(); timer = setInterval(check, 2000);
    document.addEventListener('visibilitychange', check);
  }
})(window.MASIR);
