import { copyFile, mkdir, readFile, writeFile } from 'node:fs/promises'
import { execFile } from 'node:child_process'
import { createHash } from 'node:crypto'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { promisify } from 'node:util'

const root = fileURLToPath(new URL('..', import.meta.url))
const assets = ['pyodide.js', 'pyodide.asm.js', 'pyodide.asm.wasm', 'python_stdlib.zip', 'pyodide-lock.json']
await Promise.all(assets.map(async asset => {
  const destination = resolve(root, 'public/runtime/python', asset)
  await mkdir(dirname(destination), { recursive: true })
  await copyFile(resolve(root, 'node_modules/pyodide', asset), destination)
}))

const lock = JSON.parse(await readFile(resolve(root, 'node_modules/pyodide/pyodide-lock.json'), 'utf8'))
const sqlite = lock.packages.sqlite3
const wheel = resolve(root, 'vendor/pyodide', sqlite.file_name)
const checksum = createHash('sha256').update(await readFile(wheel)).digest('hex')
if (checksum !== sqlite.sha256) throw new Error('The SQLite wheel checksum does not match the pinned Pyodide lock.')
await copyFile(wheel, resolve(root, 'public/runtime/python', sqlite.file_name))
await copyFile(resolve(root, 'vendor/pyodide/CPython-LICENSE.txt'), resolve(root, 'public/runtime/python/sqlite3-LICENSE.txt'))

const packages = new Set(['pandas', 'scikit-learn'])
for (const name of packages) {
  for (const dependency of lock.packages[name].depends) packages.add(dependency)
}

const run = promisify(execFile)
const matchesLock = (bytes, pkg) => createHash('sha256').update(bytes).digest('hex') === pkg.sha256
await Promise.all([...packages].map(async name => {
  const pkg = lock.packages[name]
  const destination = resolve(root, 'public/runtime/python', pkg.file_name)
  const cached = await readFile(destination).catch(error => {
    if (error.code !== 'ENOENT') throw error
  })
  if (cached && matchesLock(cached, pkg)) return

  const url = `https://cdn.jsdelivr.net/pyodide/v${lock.info.version}/full/${pkg.file_name}`
  let bytes
  try {
    const response = await fetch(url, { signal: AbortSignal.timeout(15000) })
    if (!response.ok) throw new Error(`Wheel download returned HTTP ${response.status}.`)
    bytes = Buffer.from(await response.arrayBuffer())
  } catch {
    // curl can use the host's proxy and trust store on managed build hosts.
    const result = await run('curl', ['--fail', '--silent', '--show-error', '--location', '--max-time', '45', url], {
      encoding: 'buffer', maxBuffer: 32 * 1024 * 1024,
    })
    bytes = result.stdout
  }
  if (!matchesLock(bytes, pkg)) throw new Error(`The ${name} wheel checksum does not match the pinned Pyodide lock.`)
  await writeFile(destination, bytes)
}))
