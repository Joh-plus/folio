import test from 'node:test';
import assert from 'node:assert/strict';
import { firstInside, fromOf, onRight, pagesAt, realPage, relay, singlePage, spreadOf } from '../js/leaves.js';
import { turnAround } from '../js/turned.js';

test('only a PDF explicitly set to single uses the fixed view', () => {
  for (const readingLayout of [undefined, null, 'auto', 'unknown', true]) assert.equal(singlePage({ readingLayout }), false);
  assert.equal(singlePage({ text: true, readingLayout: 'single' }), false);
  assert.equal(singlePage({ readingLayout: 'single' }), true);
});

test('each inside page maps to one readable face, including odd and even endings', () => {
  for (const pages of [1, 2, 3, 4, 5, 6, 101]) {
    for (const from of [0, 1, 2, 3]) {
      const seen = [];
      for (let s = 0; s <= spreadOf(from, pages); s++) {
        for (const [side, page] of Object.entries(pagesAt(from, pages, s))) {
          if (!page) continue;
          assert.equal(spreadOf(from, page), s);
          assert.equal(onRight(from, page), side === 'right');
          seen.push(page);
        }
      }
      assert.deepEqual(seen, Array.from({ length: pages - firstInside(from) + 1 }, (_, i) => firstInside(from) + i));
    }
  }
});

test('changing the cover preserves the selected PDF page', () => {
  const book = { pages: 6, readingLayout: 'single', spread: 1, side: 1 };
  for (const from of [2, 3, 1]) {
    relay(book, from);
    assert.equal(pagesAt(from, book.pages, book.spread)[book.side ? 'right' : 'left'], 3);
  }
});

test('turning a fixed book round keeps the physical page and ink together', () => {
  for (const pages of [2, 3, 4, 5, 6]) {
    for (let n = 1; n <= pages; n++) {
      const book = { pages, readingLayout: 'single', spread: spreadOf(1, n), side: +onRight(1, n) };
      let marks = new Map([[n, ['mark']]]);
      for (let i = 0; i < 2; i++) {
        marks = turnAround(book, marks);
        const page = pagesAt(fromOf(book), book.pages, book.spread)[book.side ? 'right' : 'left'];
        assert.equal(realPage(book, page), n);
        assert.deepEqual(marks.get(page), ['mark']);
      }
    }
  }
});
