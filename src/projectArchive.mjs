import { strToU8, zipSync } from 'fflate'

/** @param {string} name @param {Record<string, string>} files */
export function archiveProject(name, files) {
  if (!/^[a-z][a-z0-9-]*$/.test(name)) throw new Error('Invalid project archive name.')
  for (const path of Object.keys(files)) {
    if (path.startsWith('/') || /^[a-z]:/i.test(path) || path.includes('\\') || path.includes('\0') ||
        path.split('/').some(part => !part || part === '.' || part === '..')) {
      throw new Error('Invalid project file path.')
    }
  }
  const entries = Object.fromEntries(
    Object.entries(files).map(([path, source]) => [`${name}/${path}`, strToU8(source)]),
  )
  return zipSync(entries)
}
