import { copyFile, mkdir, readFile } from 'node:fs/promises'
import { createHash } from 'node:crypto'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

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
