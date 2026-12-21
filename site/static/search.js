// The search page: lists the tests that match the form. It runs in the browser on search/tests.json, which build.py
// writes from data/. The form, the address of the page and the Python snippet always describe the same selection.
const $ = (id) => document.getElementById(id);
const form = $('finder');
const text = JSON.parse($('finder-text').textContent);
const PAGE = 50;
const FIELDS = ['material', 'age_from', 'age_to', 'fc_from', 'fc_to', 'with', 'mix', 'all', 'sort'];
const whole = new Intl.NumberFormat('en-US', { maximumFractionDigits: 1 });
const small = new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 });
const show = (v) => (v < 10 ? small : whole).format(v);
const say = (forms, n) => forms[n === 1 ? 0 : 1].replace('{}', whole.format(n));

let data;
let found = [];
let shown = 0;

// ---------------------------------------------------------------- the selection
const limit = (name) => (form.elements[name].value === '' ? null : Number(form.elements[name].value));

function choice() {
  return {
    material: text.materials[form.elements.material.value],
    age: [limit('age_from'), limit('age_to')],
    fc: [limit('fc_from'), limit('fc_to')],
    parts: [...form.querySelectorAll('[name=with]:checked')].map((box) => box.value),
    mix: form.elements.mix.checked,
    all: form.elements.all.checked,
    sort: form.elements.sort.value,
  };
}

// A test without a value is outside every range, as in pandas.
const inside = (v, [low, high]) => (low === null && high === null)
  || (v !== null && (low === null || v >= low) && (high === null || v <= high));

function select(c) {
  const kind = c.material && data[c.material.column];
  const codes = c.material && c.material.values.map((name) => String(kind.names.indexOf(name)));
  const parts = c.parts.map((name) => data.mix[name]);
  const rows = [];
  for (let i = 0; i < data.fc_MPa.length; i += 1) {
    if ((c.all || data.left_out[i] === '0')
      && (!kind || codes.includes(kind.codes[i]))
      && inside(data.age_d[i], c.age) && inside(data.fc_MPa[i], c.fc)
      && (!c.mix || data.has_mix[i])
      && parts.every((column) => column[i] > 0)) rows.push(i);
  }
  if (c.sort) {
    const column = c.sort.endsWith('age') ? data.age_d : data.fc_MPa;
    const sign = c.sort.startsWith('-') ? -1 : 1;
    rows.sort((a, b) => (column[a] === null) - (column[b] === null) || sign * (column[a] - column[b]));
  }
  return rows;
}

function python(c) {
  const parts = c.material ? [c.material.python] : [];
  for (const [name, [low, high]] of [['age_d', c.age], ['fc_MPa', c.fc]]) {
    const column = `tests["${name}"]`;
    if (low !== null && low === high) parts.push(`${column} == ${low}`);
    else if (low !== null && high !== null) parts.push(`${column}.between(${low}, ${high})`);
    else if (low !== null) parts.push(`${column} >= ${low}`);
    else if (high !== null) parts.push(`${column} <= ${high}`);
  }
  for (const name of c.parts) parts.push(`tests["${name}"] > 0`);
  if (c.mix) parts.push('~tests["flag_no_mix_kg"]');
  const lines = [
    'import concretebench as cb',
    '',
    `tests = cb.load_tests(${c.all ? 'drop_flags=(), positive_fc=False' : ''})`,
  ];
  if (!parts.length) lines.push('found = tests');
  else if (parts.length === 1) lines.push(`found = tests[${parts[0]}]`);
  else lines.push('found = tests[', ...parts.map((part, i) => `    ${i ? '& ' : ''}(${part})`), ']');
  return [...lines, 'credit = cb.cite(found)'].join('\n');
}

// ---------------------------------------------------------------- the page
const record = (i) => `R${String(data.id[i]).padStart(6, '0')}`;
const named = (column, i, names) => names[data[column].names[data[column].codes[i]]] ?? '';

function element(tag, content, options = {}) {
  const made = Object.assign(document.createElement(tag), options);
  made.append(...[content].flat());
  return made;
}

function row(i) {
  const source = data.deposits[data.deposit[i]];
  const kind = [named('material_family', i, text.families), named('material_subfamily', i, text.subfamilies)];
  const mix = Object.entries(data.mix).filter(([, column]) => column[i] > 0)
    .map(([name, column]) => element('span', [`${text.mix[name]} `, element('b', show(column[i]))]));
  const link = element('a', source.title, { href: source.url, title: source.title });
  const about = element('span', `${record(i)}, ${source.licence}`, { className: 'by' });
  return element('tr', [
    element('td', kind.filter(Boolean).join(', '), { className: 'kind' }),
    element('td', data.age_d[i] === null ? '' : show(data.age_d[i]), { className: 'r num age' }),
    element('td', show(data.fc_MPa[i]), { className: 'r num fc' }),
    element('td', mix, { className: 'num mix' }),
    element('td', named('specimen_shape', i, text.shapes), { className: 'shape' }),
    element('td', [link, about], { className: 'from' }),
  ]);
}

function more() {
  $('tests').tBodies[0].append(...found.slice(shown, shown + PAGE).map(row));
  shown = Math.min(found.length, shown + PAGE);
  $('more').hidden = shown === found.length;
  $('more').textContent = text.more.replace('{}', Math.min(PAGE, found.length - shown));
}

function credit() {
  const tally = new Map();
  for (const i of found) tally.set(data.deposit[i], (tally.get(data.deposit[i]) ?? 0) + 1);
  const rows = [...tally].sort((a, b) => b[1] - a[1]).map(([k, n]) => {
    const d = data.deposits[k];
    return element('tr', [
      element('td', [element('a', d.title, { href: d.url }), element('span', `${d.creators} (${d.year})`, { className: 'by' })]),
      element('td', [element('i', '', { className: `dot ${d.cls}` }), d.repository]),
      element('td', d.licence),
      element('td', whole.format(n), { className: 'r num' }),
    ]);
  });
  $('credit').hidden = !rows.length;
  $('credit').querySelector('summary').textContent = text.credit.replace('{}', rows.length);
  $('credit').querySelector('tbody').replaceChildren(...rows);
  return rows.length;
}

function update() {
  const c = choice();
  const query = new URLSearchParams([...new FormData(form)].filter(([, v]) => v !== '')).toString();
  history.replaceState(null, '', query ? `?${query}` : location.pathname);
  document.querySelector('header nav a[hreflang]').search = query;
  for (const pick of form.querySelectorAll('[data-age]')) {
    pick.setAttribute('aria-pressed', c.age.every((v) => v === Number(pick.dataset.age)));
  }
  $('python').textContent = python(c);
  $('copy').dataset.copy = python(c);
  if (!data) return;
  found = select(c);
  shown = 0;
  $('tests').tBodies[0].replaceChildren();
  more();
  const sources = credit();
  const crossed = [c.age, c.fc].some(([low, high]) => low !== null && high !== null && low > high);
  const none = crossed ? text.crossed : text.none;
  $('count').textContent = found.length
    ? text.found.replace('%t', say(text.test, found.length)).replace('%s', say(text.source, sources)) : none;
  $('tests').hidden = !found.length;
  $('csv').disabled = !found.length;
}

function download() {
  const mix = Object.keys(data.mix);
  const head = ['record_id', 'material_family', 'material_subfamily', 'age_d', 'fc_MPa', ...mix,
    'specimen_shape', 'deposit_id', 'source_title', 'source_url', 'source_licence'];
  const code = (column, i) => data[column].names[data[column].codes[i]];
  const lines = found.map((i) => {
    const d = data.deposits[data.deposit[i]];
    return [record(i), code('material_family', i), code('material_subfamily', i), data.age_d[i], data.fc_MPa[i],
      ...mix.map((name) => data.mix[name][i]), code('specimen_shape', i), d.id, d.title, d.url, d.licence];
  });
  const quote = (v) => (/[",\n]/.test(v) ? `"${String(v).replaceAll('"', '""')}"` : v ?? '');
  const file = new Blob([[head, ...lines].map((line) => line.map(quote).join(',')).join('\n'), '\n'], { type: 'text/csv' });
  const link = element('a', '', { href: URL.createObjectURL(file), download: `concretebench_${data.release}_${found.length}_tests.csv` });
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

// ---------------------------------------------------------------- start: the choices in the address, then the data
for (const [name, v] of new URLSearchParams(location.search)) {
  if (!FIELDS.includes(name)) continue;
  for (const field of document.querySelectorAll(`[name=${name}]`)) {
    if (field.type === 'checkbox') field.checked ||= field.value === v;
    else field.value = v;
    if (field.selectedIndex === -1) field.selectedIndex = 0;
  }
}

let wait;
form.addEventListener('input', () => { clearTimeout(wait); wait = setTimeout(update, 120); });
form.addEventListener('submit', (event) => event.preventDefault());
form.addEventListener('click', (event) => {
  const { age } = event.target.dataset;
  if (!age) return;
  const off = event.target.getAttribute('aria-pressed') === 'true';
  form.elements.age_from.value = off ? '' : age;
  form.elements.age_to.value = off ? '' : age;
  update();
});
$('sort').addEventListener('input', update);
$('more').addEventListener('click', more);
$('clear').addEventListener('click', () => { form.reset(); update(); });
$('csv').addEventListener('click', download);
update();

async function load() {
  const answer = await fetch(form.dataset.src);
  if (!answer.ok) throw new Error(answer.status);
  const json = await answer.json();
  let id = 0;
  json.id = json.id.map((step) => { id += step; return id; });
  json.deposit_id = { names: json.deposits.map((d) => d.id), codes: json.deposit.map(String) };
  const columns = Object.values(json.mix);
  json.has_mix = json.fc_MPa.map((_, i) => columns.some((column) => column[i] !== null));
  data = json;
}
load().then(update, () => { $('count').textContent = text.failed; });
