import { readFileSync } from 'node:fs'
import { stripTypeScriptTypes } from 'node:module'

export function source(file) {
  return readFileSync(new URL('../entry/src/main/ets/' + file + '.ets', import.meta.url), 'utf8')
}

export function load(code) {
  const js = stripTypeScriptTypes(code)
  return import('data:text/javascript;base64,' + Buffer.from(js).toString('base64'))
}

export const ledger = await load(source('model/Ledger'))
