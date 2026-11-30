import { randomUUID } from 'node:crypto'
import { mkdir, open, readFile, rename, rm } from 'node:fs/promises'
import { resolve } from 'node:path'
import { readProgressBackup } from '../src/progressBackup.mjs'

const endpoint = '/__atlas/progress'
const maximumBytes = 20 * 1024 * 1024
const timestamp = backup => backup.progress.savedAt ?? 0

export function createProgressStore(directory) {
  const file = resolve(directory, 'progress.json')
  const previous = resolve(directory, 'progress.previous.json')
  let pending = Promise.resolve()

  async function latest() {
    const copies = await Promise.all([file, previous].map(async path => {
      let text
      try {
        text = await readFile(path, 'utf8')
      } catch (error) {
        if (error.code === 'ENOENT') return undefined
        throw error
      }
      try {
        return { text, backup: readProgressBackup(text) }
      } catch {
        return { invalid: true }
      }
    }))
    const valid = copies.filter(copy => copy?.backup).sort((a, b) => timestamp(b.backup) - timestamp(a.backup))
    if (!valid.length && copies.some(copy => copy?.invalid)) {
      throw new Error('The local progress files are invalid. They were preserved; restore a downloaded backup in Settings.')
    }
    return valid[0]
  }

  async function atomicWrite(path, text) {
    const temporary = `${path}.${randomUUID()}.tmp`
    try {
      const handle = await open(temporary, 'wx', 0o600)
      try {
        await handle.writeFile(text, 'utf8')
        await handle.sync()
      } finally {
        await handle.close()
      }
      await rename(temporary, path)
      if (process.platform !== 'win32') {
        const folder = await open(directory, 'r')
        try {
          await folder.sync()
        } finally {
          await folder.close()
        }
      }
    } finally {
      await rm(temporary, { force: true })
    }
  }

  return {
    file,
    async read() {
      await pending
      return (await latest())?.text
    },
    write(text) {
      const write = pending.then(async () => {
        const backup = readProgressBackup(text)
        if (!Number.isFinite(backup.progress.savedAt)) throw new Error('Progress must include its save timestamp.')
        const current = await latest()
        if (current && timestamp(current.backup) >= timestamp(backup)) return current.backup
        await mkdir(directory, { recursive: true, mode: 0o700 })
        if (current) await atomicWrite(previous, current.text)
        await atomicWrite(file, text)
        return backup
      })
      pending = write.catch(() => {})
      return write
    },
  }
}

function readBody(request) {
  return new Promise((resolve, reject) => {
    let length = 0
    let failed = false
    const chunks = []
    request.on('data', chunk => {
      if (failed) return
      length += chunk.length
      if (length > maximumBytes) {
        failed = true
        chunks.length = 0
        reject(Object.assign(new Error('Progress exceeds the 20 MB limit.'), { status: 413 }))
      } else chunks.push(chunk)
    })
    request.on('end', () => { if (!failed) resolve(Buffer.concat(chunks).toString('utf8')) })
    request.on('error', reject)
    request.on('aborted', () => reject(new Error('Progress upload was interrupted.')))
  })
}

/** @returns {import('vite').Plugin} */
export function localProgressPlugin({ directory }) {
  directory = resolve(directory)
  const store = createProgressStore(directory)
  return {
    name: 'broken-atlas-local-progress',
    apply: 'serve',
    config() {
      return { server: {
        watch: { ignored: [`${directory.replaceAll('\\', '/')}/**`] },
        fs: { deny: ['.env', '.env.*', '*.{crt,pem}', '**/.git/**', `${directory.replaceAll('\\', '/')}/**`] },
      } }
    },
    configureServer(server) {
      server.middlewares.use((request, response, next) => {
        if (request.url?.split('?')[0] !== endpoint) return next()
        response.setHeader('Cache-Control', 'no-store')
        response.setHeader('Content-Type', 'application/json; charset=utf-8')
        response.setHeader('X-Content-Type-Options', 'nosniff')
        const send = (status, value) => {
          response.statusCode = status
          response.end(JSON.stringify(value))
        }
        const protocol = request.socket.encrypted ? 'https:' : 'http:'
        let localHost = false
        try {
          localHost = ['localhost', '127.0.0.1', '[::1]'].includes(new URL(`${protocol}//${request.headers.host}`).hostname)
        } catch { /* Reject malformed host headers. */ }
        const localPeer = ['127.0.0.1', '::1', '::ffff:127.0.0.1'].includes(request.socket.remoteAddress)
        if (!localHost || !localPeer ||
            (request.headers.origin && request.headers.origin !== `${protocol}//${request.headers.host}`) ||
            request.headers['sec-fetch-site'] === 'cross-site') {
          send(403, { error: 'The local progress file is available only to this app on localhost.' })
          return
        }
        void (async () => {
          if (request.method === 'GET') {
            const text = await store.read()
            if (text === undefined) return send(404, { error: 'No local progress file yet.' })
            response.end(text)
          } else if (request.method === 'POST') {
            if (request.headers['content-type']?.split(';')[0] !== 'application/json') {
              return send(415, { error: 'Send a JSON progress backup.' })
            }
            const text = await readBody(request)
            try {
              const backup = readProgressBackup(text)
              if (!Number.isFinite(backup.progress.savedAt)) throw new Error('Missing save timestamp.')
            } catch {
              return send(400, { error: 'Invalid progress backup; the saved file was not changed.' })
            }
            const saved = await store.write(text)
            send(200, { savedAt: timestamp(saved) })
          } else {
            response.setHeader('Allow', 'GET, POST')
            send(405, { error: 'Use GET or POST.' })
          }
        })().catch(error => {
          if (!response.writableEnded && !response.destroyed) send(error.status ?? 503, { error: 'Could not read or write the local progress file. Your browser copy is still available.' })
        })
      })
    },
  }
}
