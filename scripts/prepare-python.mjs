import { copyFile, mkdir } from 'node:fs/promises'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = fileURLToPath(new URL('..', import.meta.url))
const assets = ['pyodide.js', 'pyodide.asm.js', 'pyodide.asm.wasm', 'python_stdlib.zip', 'pyodide-lock.json']
await Promise.all(assets.map(async asset => {
  const destination = resolve(root, 'public/runtime/python', asset)
  await mkdir(dirname(destination), { recursive: true })
  await copyFile(resolve(root, 'node_modules/pyodide', asset), destination)
}))
