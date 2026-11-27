import { strToU8, zipSync } from 'fflate'

/** @param {string} name @param {Record<string, string>} files */
export function archiveProject(name, files) {
  const entries = Object.fromEntries(
    Object.entries(files).map(([path, source]) => [`${name}/${path}`, strToU8(source)]),
  )
  return zipSync(entries)
}
