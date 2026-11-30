import { createHash } from 'node:crypto'
import { readdir, readFile, writeFile } from 'node:fs/promises'

const dist = new URL('../dist/', import.meta.url)
const assets = await readdir(new URL('assets/', dist))
const files = ['/index.html', '/ashen-reach.webp', '/favicon.svg', ...assets.filter(name => /\.(css|js|woff2)$/.test(name)).map(name => '/assets/' + name)]
const source = await readFile(new URL('./service-worker.js', import.meta.url), 'utf8')
const html = await readFile(new URL('index.html', dist), 'utf8')
const hash = createHash('sha256').update(source).update(html).update(JSON.stringify(files))
for (const file of ['ashen-reach.webp', 'runtime/runner.js', 'runtime/grader.py', 'runtime/python/pyodide-lock.json']) {
  hash.update(await readFile(new URL(file, dist)))
}
const version = hash.digest('hex').slice(0, 12)
await writeFile(new URL('service-worker.js', dist), source
  .replace('__ATLAS_CACHE__', JSON.stringify(`broken-atlas-shell-${version}`))
  .replace('__ATLAS_FILES__', JSON.stringify(files)))
