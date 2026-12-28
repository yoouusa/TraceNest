'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { split, rank } = require('../demo/search');
const read = file => fs.readFileSync(path.join(__dirname, '..', file), 'utf8');
const docs = ['Aurora.md', 'Access.md', 'Release.md'].map(name => split(name, read('examples/' + name)));

test('offline copy matches the sample files', () => {
  const data = JSON.parse(read('demo/examples.js').split('const examples = ')[1].trim().slice(0,-1));
  for (const doc of docs) assert.equal(data[doc.name], read('examples/' + doc.name));
});

test('archive query identifies the original source lines', () => {
  const rows = rank(docs, 'Aurora-7492 的归档周期是多少天？');
  assert.deepEqual(rows.map(r => [r.doc.name, r.part.line + 1]), [['Aurora.md', 7], ['Aurora.md', 11]]);
  assert.match(rows[0].part.body, /37 天.*审核通过当天/);
});

test('sample questions retrieve the expected evidence', () => {
  for (const [q, match] of [
    ['缺少签名怎么办？', /补全并审核通过后重新计算/],
    ['访客权限如何延期？', /提前 2 个工作日/],
    ['何时回滚版本？', /连续 5 分钟错误率超过 1%/]
  ]) assert.match(rank(docs, q)[0].part.body, match);
});

test('empty, missing and scoped searches never fabricate results', () => {
  assert.deepEqual(rank([], '归档'), []);
  assert.deepEqual(rank(docs, '月球公转'), []);
  assert.deepEqual(rank([docs[0]], '回滚条件'), []);
  assert.throws(() => split('empty.txt', '  \n '), /正文/);
});

test('long lines retain source numbers and overlap across chunk boundaries', () => {
  const doc = split('long.txt', '# Header\r\n\r\n' + '前'.repeat(399) + '跨界查询');
  assert.equal(rank([doc], '跨界查询')[0].part.line, 2);
  assert.match(rank([doc], '跨界查询')[0].part.body, /跨界查询/);
});
