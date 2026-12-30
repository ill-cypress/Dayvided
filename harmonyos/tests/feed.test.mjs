import { test } from 'node:test'
import assert from 'node:assert/strict'
import { load, source } from './loader.mjs'

const { FeedBars } = await load(source('model/FeedBars'))

test('feed folds after sustained forward travel and reveals sooner on reversal', () => {
  const bars = new FeedBars()
  assert.deepEqual([8, 0, 9, 7, 150, -4, 0, -8].map(d => bars.scroll(d)),
    [false, false, false, true, true, true, true, false])
})

test('finger jitter does not toggle bars and reaching the start clears pending travel', () => {
  const bars = new FeedBars()
  for (const d of [19, -3, 17, -1, 20]) assert.equal(bars.scroll(d), false)
  assert.equal(bars.scroll(6), true)
  for (const d of [-8, 1, -9, 3, -10]) assert.equal(bars.scroll(d), true)
  bars.reset()
  assert.equal(bars.scroll(1), false)
  bars.scroll(21)
  bars.reset()
  assert.equal(bars.scroll(4), false)
})
