import { test } from 'node:test'
import assert from 'node:assert/strict'
import { load, source } from './loader.mjs'

test('appearance survives restart, supports system mode and rolls back failed changes', async () => {
  // Node's type stripper does not emit enum values. Mirror the persisted numeric keys here.
  const { Appearance, readAppearance, saveAppearance } = await load(source('data/Appearance')
    .replace(/^import .*$/gm, '')
    .replace(/export enum Appearance\s*\{\s*System,\s*Light,\s*Dark\s*\}/,
      'export const Appearance = { System: 0, Light: 1, Dark: 2 }'))
  let stored, cached, applied
  const prefs = {
    getSync: (_, fallback) => cached ?? fallback,
    putSync: (_, value) => { cached = value },
    flush: async () => { stored = cached }
  }
  const app = { setColorMode: mode => { applied = mode } }
  const ctx = { getApplicationContext: () => app }
  globalThis.preferences = { getPreferencesSync: () => prefs }
  globalThis.ConfigurationConstant = { ColorMode: {
    COLOR_MODE_NOT_SET: -1, COLOR_MODE_DARK: 0, COLOR_MODE_LIGHT: 1
  } }
  try {
    assert.equal(readAppearance(ctx), Appearance.System)
    for (const [mode, expected] of [[Appearance.Light, 1], [Appearance.Dark, 0], [Appearance.System, -1]]) {
      await saveAppearance(ctx, mode)
      cached = stored
      assert.equal(readAppearance(ctx), mode)
      assert.equal(applied, expected)
    }
    app.setColorMode = () => { throw new Error('unavailable') }
    await assert.rejects(saveAppearance(ctx, Appearance.Dark), /unavailable/)
    assert.equal(stored, Appearance.System)
    cached = 'unknown'
    assert.equal(readAppearance(ctx), Appearance.System)
  } finally {
    delete globalThis.preferences
    delete globalThis.ConfigurationConstant
  }
})
