import assert from 'node:assert/strict'
import { test } from 'node:test'
import { strFromU8, unzipSync } from 'fflate'
import { archiveProject } from '../src/projectArchive.mjs'

test('imported drafts cannot create paths outside the extracted project', () => {
  for (const path of ['../outside.py', '/absolute.py', 'data/../../escape.py', 'C:/outside.py', 'data\\escape.py']) {
    assert.throws(() => archiveProject('atlas', { [path]: 'code' }), /Invalid project file path/)
  }
  assert.throws(() => archiveProject('../atlas', { 'main.py': 'code' }), /Invalid project archive name/)
})

test('a project download keeps the current drafts, documentation, and sample paths', () => {
  const files = {
    'relay_report.py': 'from readings import parse_line\n',
    'readings.py': 'def parse_line(line):\n    return line.strip()\n',
    'test_readings.py': 'import unittest\n',
    'README.md': '# Relay Report CLI\nÉtape 1\n',
    'samples/readings.csv': 'North,3\n',
  }
  const archive = unzipSync(archiveProject('relay-report-cli', files))
  assert.deepEqual(Object.keys(archive).sort(), Object.keys(files).map(name => `relay-report-cli/${name}`).sort())
  for (const [name, source] of Object.entries(files)) {
    assert.equal(strFromU8(archive[`relay-report-cli/${name}`]), source)
  }
})
