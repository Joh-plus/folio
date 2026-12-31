// The upstream generator is absent from this checkout. Reuse its explicit precache list.
import { createHash } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';

const worker = new URL('../sw.js', import.meta.url);
const source = await readFile(worker, 'utf8');
const version = /^const VERSION = '[a-f0-9]{12}';$/m;
if (!version.test(source)) throw new Error('Unexpected sw.js VERSION declaration');
const files = JSON.parse(source.match(/^const FILES = (\[.*\]);$/m)[1]);
const hash = createHash('sha256').update(source.replace(version, ''));
for (const path of files) {
  const bytes = await readFile(new URL(path === './' ? 'index.html' : path, worker));
  hash.update(String(bytes.length) + ':').update(bytes);
}
const id = hash.digest('hex').slice(0, 12);
const updated = source.replace(version, `const VERSION = '${id}';`);
if (updated !== source) await writeFile(worker, updated);
console.log('folio-' + id);
