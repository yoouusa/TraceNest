/* TraceNest — deterministic, local passage retrieval. No network or model. */
'use strict';
const TraceSearch = (() => {
  function tokens(text) {
    const words = text.toLowerCase().match(/[a-z0-9]+(?:[-_.][a-z0-9]+)*|[\p{Script=Han}]+/gu) || [];
    return words.flatMap(word => {
      if (!/\p{Script=Han}/u.test(word)) return [word];
      const chars = Array.from(word);
      if (chars.length === 1) return chars;
      return chars.slice(1).map((c, i) => chars[i] + c);
    });
  }

  function split(name, raw) {
    const lines = raw.replace(/\r\n?/g, '\n').split('\n');
    const parts = [];
    let section = '', title = name;
    lines.forEach((line, i) => {
      const heading = line.match(/^(#{1,6})\s+(.+)/);
      if (heading) {
        if (heading[1] === '#') title = heading[2];
        section = heading[2];
        return;
      }
      const text = line.trim();
      for (let start = 0; start < text.length; start += 360) {
        const body = text.slice(start, start + 400);
        const counts = new Map();
        const terms = tokens((section === title ? '' : section) + ' ' + body);
        for (const term of terms) counts.set(term, (counts.get(term) || 0) + 1);
        parts.push({section, body, line: i, counts, length: terms.length});
        if (start + 400 >= text.length) break;
      }
    });
    if (!parts.length) throw new Error('没有可检索的正文');
    return {name, title, lines, parts};
  }

  function rank(docs, query) {
    const pool = docs.flatMap(doc => doc.parts.map(part => ({doc, part, score: 0, hits: []})));
    if (!pool.length) return [];
    const mean = pool.reduce((sum, row) => sum + row.part.length, 0) / pool.length || 1;
    const cleaned = query.replace(/多少天|多少|几天|什么|如何|怎么|是否|需要|可以|请问|哪些|多久/g, ' ');
    const keys = [...new Set(tokens(cleaned))].filter(t =>
      !/^[的了是要能吗有在为从和与后该可需应当]$/.test(t));
    for (const term of keys) {
      const matches = pool.filter(row => row.part.counts.has(term));
      const idf = Math.log(1 + (pool.length - matches.length + 0.5) / (matches.length + 0.5));
      for (const row of matches) {
        const tf = row.part.counts.get(term);
        row.score += idf * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 * row.part.length / mean));
        row.hits.push(term);
      }
    }
    return pool.filter(r => r.score > 0).sort((a, b) => b.score - a.score);
  }
  return {split, rank};
})();
if (typeof module !== 'undefined') module.exports = TraceSearch;
