// Shared by every search page. <body data-search> says which search to show.
const $ = id => document.getElementById(id);
const eur = n => n.toLocaleString('es-ES', {style:'currency', currency:'EUR'});
const day = s => { const [y,m,d] = s.split('-').map(Number); return new Date(y, m-1, d).toLocaleDateString('es-ES', {day:'numeric', month:'long', year:'numeric'}); };
const many = (n, one, more) => `${n} ${n === 1 ? one : more}`;
// All data goes in as text, never as markup.
const el = (tag, cls, ...kids) => { const e = document.createElement(tag); if (cls) e.className = cls; e.append(...kids); return e; };
const link = (e, url) => { if (/^https:\/\//.test(url)) e.href = url; e.target = '_blank'; e.rel = 'noopener noreferrer'; return e; };
const get = async path => { const r = await fetch(path, {cache:'no-cache'}); if (!r.ok) throw Error(path); return r.json(); };
const id = document.body.dataset.search;
let cur, picks = [], items = [], last = '', cards = new Map();

// One entry per product, newest sighting first.
const group = runs => {
  const by = new Map();
  for (const run of runs) for (const d of run.deals) {
    const key = d.url.split(/[?#]/)[0], seen = {...d, date: run.date};
    if (by.has(key)) by.get(key).seen.push(seen); else by.set(key, {...seen, key, seen: [seen]});
  }
  return [...by.values()];
};
// The search's own section, if it has one: products from some value up, with their own price limit.
const special = p => !!cur.section && p.specs[cur.section.field] >= cur.section.min;
const specs = p => cur.fields.filter(f => p.specs[f.key] !== undefined).map(f => [f.label, `${typeof p.specs[f.key] === 'number' ? p.specs[f.key].toLocaleString('es-ES') : p.specs[f.key]}${f.unit ? ' ' + f.unit : ''}`]);

const card = p => {
  const tags = el('div', 'tags'), before = p.seen[1];
  if (p.isNew) tags.append(el('b', '', 'Nuevo'));
  if (before && before.condition === p.condition && before.price > p.price) tags.append(el('b', '', `Baja ${eur(before.price - p.price)}`));
  tags.append(`Visto el ${day(p.date)}`);
  const rows = [...specs(p), ['Estado', p.condition], ['Garantía', p.warranty], ['Vendedor', p.seller]].filter(r => r[1]);
  const go = link(el('a', 'go', `Ver en ${p.store}`), p.url);
  go.setAttribute('aria-label', `Ver ${p.name} en ${p.store}`);
  const end = el('div', 'end');
  if (before) end.append(el('details', '', el('summary', '', `Precios anteriores (${p.seen.length - 1})`),
    el('ul', '', ...p.seen.slice(1).map(s => el('li', '', `${day(s.date)}: ${eur(s.price)} · ${s.condition}`)))));
  end.append(go);
  return el('li', '', tags, el('h2', '', p.name), el('div', 'price', eur(p.price)), el('dl', '', ...rows.flatMap(([k, v]) => [el('dt', '', k), el('dd', '', v)])), end);
};

const plot = show => {
  $('chart').hidden = !show.length;
  if (!show.length) return;
  const width = $('plot').clientWidth, min = Math.min(...show.map(p => p.price)), high = show.some(special) ? cur.section.max_price : cur.max_price;
  const step = [1,2,5,10,20,25,50,100,200,500,1000,5000].find(s => (high - min) / s <= (width < 500 ? 4 : 7)) || 10000;
  const low = Math.max(0, Math.min(Math.floor(min / step) * step, high - step));
  const x = v => (v - low) / (high - low) * width, lanes = [];
  const say = p => { $('tip').textContent = p ? `${p.name}: ${eur(p.price)} en ${p.store}` : 'Cada punto es un producto. En negro, los de la última búsqueda; en amarillo, el más barato.'; };
  const sorted = [...show].sort((a,b) => a.price - b.price);
  $('plot').replaceChildren(...sorted.map((p, i) => {
    const at = x(p.price);
    let lane = lanes.findIndex(end => at - end >= 30);
    if (lane < 0) lane = lanes.length;
    lanes[lane] = at;
    const b = el('button', i === 0 ? 'min' : p.date === last ? 'now' : '');
    b.type = 'button';
    b.style.left = `${at}px`; b.style.bottom = `${8 + lane * 32}px`;
    b.setAttribute('aria-label', `${p.name}, ${eur(p.price)}`);
    b.onmouseenter = b.onfocus = () => say(p);
    b.onmouseleave = b.onblur = () => say();
    b.onclick = () => { for (const c of cards.values()) c.classList.remove('on'); const c = cards.get(p.key); c.classList.add('on'); c.scrollIntoView({block:'center'}); };
    return b;
  }));
  $('plot').style.height = `${16 + Math.max(2, lanes.length) * 32}px`;
  const ticks = [];
  for (let v = low; v < high - step / 2; v += step) ticks.push(v);
  $('axis').replaceChildren(...[...ticks, high].map(v => { const s = el('span', '', `${v.toLocaleString('es-ES')} €`); s.style.left = `${x(v)}px`; return s; }));
  say();
};

const draw = () => {
  const words = $('q').value.trim().toLowerCase().split(/\s+/), store = $('store').value;
  const show = items.filter(p => (!store || p.store === store) && ($('scope').value === 'all' || p.date === last) && words.every(w => p.text.includes(w)) && picks.every(([key, s]) => !s.value || String(p.specs[key]) === s.value));
  show.sort((a,b) => $('sort').value === 'date' ? b.date.localeCompare(a.date) || a.price - b.price : a.price - b.price);
  $('count').textContent = show.length ? many(show.length, 'producto', 'productos') : items.length ? 'Ningún resultado con estos filtros.' : 'Todavía no hay ofertas que cumplan los requisitos.';
  cards = new Map(show.map(p => [p.key, card(p)]));
  const some = show.filter(special), rest = show.filter(p => !special(p));
  const none = !!cur.section && !items.some(special) && !words[0] && picks.every(([key, s]) => !s.value || (key === cur.section.field && +s.value >= cur.section.min));
  $('special').hidden = !some.length && !none;
  $('none').hidden = !!some.length;
  $('rest').hidden = $('special').hidden || !rest.length;
  $('specials').replaceChildren(...some.map(p => cards.get(p.key)));
  $('list').replaceChildren(...rest.map(p => cards.get(p.key)));
  plot(show);
};

const load = async () => {
  const [search, {runs}] = await Promise.all([get(`../searches/${id}.json`), get(`../data/${id}.json`)]);
  cur = search; last = runs[0]?.date || ''; items = group(runs);
  for (const p of items) {
    p.isNew = runs.length > 1 && p.date === last && p.seen.length === 1;
    p.text = [p.name, p.store, p.seller, p.condition, ...specs(p).flat()].join(' ').toLowerCase();
  }
  $('when').textContent = last ? `Última búsqueda: ${day(last)}.` : 'Todavía no hay resultados. Aparecerán aquí después de la primera búsqueda.';
  $('store').replaceChildren(new Option('Todas', ''), ...[...new Set(items.map(p => p.store))].sort().map(n => new Option(n, n)));
  if (cur.section) $('special-title').textContent = `${cur.section.title}, hasta ${cur.section.max_price.toLocaleString('es-ES')} €`;
  picks = cur.fields.filter(f => f.filter).map(f => {
    const values = new Set(items.map(p => p.specs[f.key]).filter(v => v !== undefined)), s = el('select');
    if (cur.section?.field === f.key) values.add(cur.section.min);
    s.append(new Option('Todas', ''), ...[...values].sort((a,b) => typeof a === 'number' ? a - b : a.localeCompare(b)).map(v => new Option(`${v}${f.unit ? ' ' + f.unit : ''}`, v)));
    $('store').parentElement.before(el('label', '', f.label, s));
    return [f.key, s];
  });
  const best = items.filter(p => p.date === last).sort((a,b) => a.price - b.price)[0];
  $('best').hidden = !best;
  if (best) link($('best'), best.url).replaceChildren('El más barato de la última búsqueda', el('b', '', eur(best.price)), `${best.name}, en ${best.store}`);
  $('notes').replaceChildren(...runs.map(r => el('li', '', el('b', '', day(r.date)), ` · ${many(r.deals.length, 'oferta', 'ofertas')}. ${r.note || ''}`)));
  $('filters').hidden = !items.length;
  $('body').hidden = !runs.length;
  draw();
};
load().catch(() => { $('when').textContent = 'No se han podido cargar los resultados. Recarga la página.'; });
let drawn = innerWidth;
addEventListener('resize', () => { if (cur && innerWidth !== drawn) { drawn = innerWidth; draw(); } });
$('filters').addEventListener('input', draw);
$('filters').addEventListener('submit', e => e.preventDefault());
