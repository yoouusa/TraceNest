'use strict';
const $ = id => document.getElementById(id);
const docs = new Map();
let selected;
function el(tag, text, cls) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (cls) node.className = cls;
  return node;
}

function showSource(row) {
  selected = row;
  $('copy').hidden = !row;
  $('copy').textContent = '复制引用';
  const pane = $('source');
  pane.replaceChildren();
  for (const card of $('results').children) {
    if (card.tagName === 'BUTTON') card.setAttribute('aria-pressed', card.row === row);
  }
  if (!row) {
    pane.append(el('p', '选中检索结果后，在这里查看上下文。', 'empty'));
    return;
  }
  const {doc, part} = row;
  pane.append(el('h3', doc.name));
  const start = Math.max(0, part.line - 40);
  const end = Math.min(doc.lines.length, part.line + 41);
  for (let i = start; i < end; i++) {
    const line = doc.lines[i];
    if (!line.trim()) continue;
    const node = el('div', line.replace(/^#+ +/, ''), 'row');
    node.dataset.line = i + 1;
    if (i === part.line) node.classList.add('active');
    if (/^#+ /.test(line)) node.classList.add('head');
    pane.append(node);
  }
  const active = pane.querySelector('.active');
  pane.scrollTop = active.getBoundingClientRect().top - pane.getBoundingClientRect().top + pane.scrollTop - 145;
}

function search() {
  const scope = $('scope').value;
  const pool = scope ? [docs.get(scope)] : [...docs.values()];
  const rows = TraceSearch.rank(pool, $('query').value.trim());
  $('results').replaceChildren();
  $('count').textContent = rows.length > 12 ? '前 12 / ' + rows.length : rows.length;
  if (!rows.length) $('results').append(el('p', '没有匹配的段落，请更换关键词或检索范围。', 'empty'));
  for (const row of rows.slice(0, 12)) {
    const {doc, part, hits} = row;
    const card = el('button', '');
    card.row = row;
    const meta = el('div', '', 'meta');
    meta.append(el('span', doc.name + ' · L' + (part.line + 1)), el('span', 'BM25 ' + row.score.toFixed(2)));
    const quote = el('p', '');
    const match = new RegExp(hits.map(t => t.replaceAll('.', '\\.')).join('|'), 'gi');
    let offset = 0;
    for (const found of part.body.matchAll(match)) {
      quote.append(part.body.slice(offset, found.index), el('mark', found[0]));
      offset = found.index + found[0].length;
    }
    quote.append(part.body.slice(offset));
    card.append(meta, el('b', part.section || doc.title), quote);
    card.onclick = () => {
      showSource(row);
      if (matchMedia('(max-width:730px)').matches) $('preview').scrollIntoView();
    };
    $('results').append(card);
  }
  showSource(rows[0]);
}

function refresh(scope = '') {
  $('scope').replaceChildren(new Option('全部文档 (' + docs.size + ')', ''));
  $('documents').replaceChildren();
  for (const name of docs.keys()) {
    $('scope').add(new Option(name, name));
    const item = el('div', '', 'entry');
    const remove = el('button', '移除');
    remove.onclick = () => {
      docs.delete(name);
      refresh();
      $('notice').textContent = '已从本页移除 ' + name;
    };
    item.append(el('span', name), remove);
    $('documents').append(item);
  }
  $('scope').value = scope;
  search();
}

function restore() {
  for (const [name, text] of Object.entries(examples)) {
    if (docs.size < 20 && !docs.has(name)) docs.set(name, TraceSearch.split(name, text));
  }
  refresh();
  $('notice').textContent = '';
}
$('search').onsubmit = event => { event.preventDefault(); search(); };
$('scope').onchange = search;
$('suggestions').onclick = event => {
  if (event.target.tagName !== 'BUTTON') return;
  $('scope').value = '';
  $('query').value = event.target.textContent;
  search();
};
$('engine').onclick = () => $('guide').showModal();
if (location.pathname === '/tracenest/' && location.hostname === '127.0.0.1') $('launch').href = '/';
$('manage').onclick = () => $('library').showModal();
document.querySelectorAll('.close').forEach(b => b.onclick = () => b.closest('dialog').close());
$('restore').onclick = restore;
$('upload').onclick = () => $('files').click();
$('files').onchange = async event => {
  const files = [...event.target.files];
  const errors = [];
  let n = 0;
  for (const file of files) {
    try {
      if (!/\.(md|txt)$/i.test(file.name) || file.size > 524288) throw new Error('仅支持 512 KB 以内的 MD / TXT');
      if (docs.size >= 20 && !docs.has(file.name)) throw new Error('最多 20 份文档');
      const raw = new TextDecoder('utf-8', {fatal:true}).decode(await file.arrayBuffer());
      if (raw.includes('\0') || raw.split('\n').length > 10000) throw new Error('请使用不超过一万行的文本');
      docs.set(file.name, TraceSearch.split(file.name, raw));
      n++;
    } catch (e) { errors.push(file.name + ' · ' + e.message); }
  }
  $('files').value = '';
  $('notice').textContent = ['本次导入 ' + n + ' 份文档', ...errors].join(' ｜ ');
  refresh();
};
$('copy').onclick = async () => {
  const {doc, part} = selected;
  const citation = part.body + ' [' + doc.name + ', L' + (part.line + 1) + ']';
  try {
    await navigator.clipboard.writeText(citation);
    $('copy').textContent = '已复制';
  } catch { window.prompt('复制以下引用', citation); }
};
restore();
