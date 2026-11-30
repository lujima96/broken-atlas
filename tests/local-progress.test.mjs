import assert from 'node:assert/strict'
import { mkdtemp, readFile, readdir, rm, stat, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { test } from 'node:test'
import { createProgressStore, localProgressPlugin } from '../scripts/local-progress.mjs'
import { progressBackup, readProgressBackup } from '../src/progressBackup.mjs'
import { Readable } from 'node:stream'

const progress = (savedAt, changes = {}) => ({
  active: 'reading:skyport-courier', track: 'founder', savedAt,
  settings: { fontSize: 14, contrast: false, reducedMotion: false },
  records: {}, assessments: {}, readings: {}, notes: {}, ...changes,
})

async function directory(t) {
  const path = await mkdtemp(join(tmpdir(), 'atlas-progress-'))
  t.after(() => rm(path, { recursive: true, force: true }))
  return path
}

test('a new process recovers the exact saved work and resume point', async t => {
  const path = await directory(t)
  const store = createProgressStore(path)
  assert.equal(await store.read(), undefined)
  const value = progress(2, {
    active: 'practice:skyport-courier',
    records: { 'skyport-courier@1': { code: { practice: 'print("last edit")' }, completedAt: 1 } },
    readings: { 'ashen-reach@1/reading:skyport-courier': { position: 350, finished: true } },
    notes: { 'ashen-reach@1': 'Keep the valid zero.' },
  })
  await store.write(progressBackup(value))
  const restarted = createProgressStore(path)
  assert.deepEqual(readProgressBackup(await restarted.read()).progress, { ...value, activeTest: undefined })
  if (process.platform !== 'win32') assert.equal((await stat(store.file)).mode & 0o777, 0o600)
})

test('stale requests cannot overwrite newer progress, including after a file-store restart', async t => {
  const path = await directory(t)
  const store = createProgressStore(path)
  await Promise.all([store.write(progressBackup(progress(2))), store.write(progressBackup(progress(4))), store.write(progressBackup(progress(3)))])
  await createProgressStore(path).write(progressBackup(progress(1)))
  assert.equal(readProgressBackup(await store.read()).progress.savedAt, 4)
  assert.deepEqual((await readdir(path)).sort(), ['progress.json', 'progress.previous.json'])
})

test('an interrupted or corrupted latest file falls back to a valid previous copy', async t => {
  const path = await directory(t)
  const store = createProgressStore(path)
  await store.write(progressBackup(progress(1)))
  await store.write(progressBackup(progress(2)))
  await writeFile(store.file, '{"incomplete"')
  assert.equal(readProgressBackup(await createProgressStore(path).read()).progress.savedAt, 1)
  await store.write(progressBackup(progress(3)))
  assert.equal(readProgressBackup(await store.read()).progress.savedAt, 3)
  assert.equal(readProgressBackup(await readFile(join(path, 'progress.previous.json'), 'utf8')).progress.savedAt, 1)
})

test('bad requests and corrupt storage preserve existing evidence', async t => {
  const path = await directory(t)
  const store = createProgressStore(path)
  await store.write(progressBackup(progress(1)))
  await assert.rejects(store.write(progressBackup(progress(2, { notes: { bad: {} } }))), /not a Broken Atlas/)
  assert.equal(readProgressBackup(await store.read()).progress.savedAt, 1)
  await writeFile(store.file, 'broken JSON')
  await assert.rejects(store.write(progressBackup(progress(3))), /files are invalid/)
  assert.equal(await readFile(store.file, 'utf8'), 'broken JSON')
})

async function request(handler, { method = 'GET', origin = 'http://localhost:5173', host = 'localhost:5173', peer = '127.0.0.1', body, type = 'application/json' } = {}) {
  const incoming = Readable.from(body === undefined ? [] : [Buffer.from(body)])
  incoming.url = '/__atlas/progress'
  incoming.method = method
  incoming.headers = { host, origin, 'content-type': type }
  incoming.socket = { remoteAddress: peer }
  return new Promise(resolve => {
    const headers = {}
    const response = { statusCode: 200, writableEnded: false,
      setHeader(name, value) { headers[name] = value },
      end(text) { this.writableEnded = true; resolve({ status: this.statusCode, headers, text }) },
    }
    handler(incoming, response, () => resolve({ next: true }))
  })
}

test('the local endpoint rejects cross-origin and malformed writes before touching disk', async t => {
  const path = await directory(t)
  let handler
  const plugin = localProgressPlugin({ directory: path })
  plugin.configureServer({ middlewares: { use(callback) { handler = callback } } })
  const payload = progressBackup(progress(1))
  assert.equal((await request(handler)).status, 404)
  assert.equal((await request(handler, { peer: '192.168.1.2' })).status, 403)
  assert.equal((await request(handler, { host: 'unrelated.example:5173', origin: 'http://unrelated.example:5173' })).status, 403)
  assert.equal((await request(handler, { method: 'POST', origin: 'https://unrelated.example', body: payload })).status, 403)
  assert.equal((await request(handler, { method: 'POST', body: payload, type: 'text/plain' })).status, 415)
  assert.equal((await request(handler, { method: 'POST', body: '{}' })).status, 400)
  assert.equal((await request(handler, { method: 'POST', body: progressBackup(progress(undefined)) })).status, 400)
  assert.equal((await request(handler, { method: 'POST', body: 'x'.repeat(20 * 1024 * 1024 + 1) })).status, 413)
  assert.equal((await request(handler, { method: 'POST', body: payload })).status, 200)
  const saved = await request(handler)
  assert.equal(saved.status, 200)
  assert.equal(saved.headers['Cache-Control'], 'no-store')
  assert.equal(readProgressBackup(saved.text).progress.savedAt, 1)
  assert.equal((await request(handler, { method: 'DELETE' })).status, 405)
})
