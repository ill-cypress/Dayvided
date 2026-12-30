import { test } from 'node:test'
import assert from 'node:assert/strict'
import { DatabaseSync } from 'node:sqlite'
import { ledger, source, load } from './loader.mjs'

const { Item, Entry, encode, decode, Cost, View, prepare, money, amount, csv } = ledger
const today = '2024-03-01'

function sample(id = 1) {
  return Object.assign(new Item(), {
    id, name: 'Camera', price: '100', buy_date: '2020-02-27', image_type: '相机', notes: '黑色',
    additional_entries: [
      Object.assign(new Entry(), { id: id * 2, item_id: id, name: '电池', amount: '19.95', date: '2020-02-28' }),
      Object.assign(new Entry(), { id: id * 2 + 1, item_id: id, name: '退款', amount: '10.05', type: '收入', date: '2020-02-29' })
    ]
  })
}

test('decimal input, legacy precision, leap day, retirement and negative costs', () => {
  const it = sample()
  const row = new Cost(it, '2020-03-01')
  assert.equal(row.days, 3)
  assert.equal(money(row.net), '¥109.90')
  assert.equal(money(row.net, row.days), '¥36.63')
  it.retire_date = it.buy_date
  it.price = '1.005'
  assert.equal(prepare(it, it, today).price, '1.005')
  assert.equal(money(amount(it.price)), '¥1.01')
  assert.throws(() => prepare(it, sample(), today))
  it.additional_entries.shift()
  const retired = new Cost(it, today)
  assert.equal(retired.days, 1)
  assert.equal(money(retired.net), '¥-9.05')
  assert.throws(() => retired.target('1', today))
  for (const invalid of ['.', '-1', '', '1e5', 'nan', '1.234', '1000000000000']) {
    assert.throws(() => ledger.inputAmount(invalid))
  }
  assert.equal(ledger.inputAmount('.5'), '0.5')
})

test('editor identifies missing fields in order and accepts a free item', () => {
  const draft = { ...sample(), name: ' ', price: '', additional_entries: [] }
  assert.throws(() => prepare(draft, sample(), today), /物品名称/)
  draft.name = 'test'
  assert.throws(() => prepare(draft, sample(), today), /购买价格/)
  draft.price = '0'
  assert.equal(prepare(draft, sample(), today).price, '0')
  draft.additional_entries.push(new Entry())
  assert.throws(() => prepare(draft, sample(), today), /收支名称和金额/)
})

test('target uses unrounded costs', () => {
  const row = new Cost({ ...sample(), additional_entries: [], price: '10.01', buy_date: '2024-02-28' }, '2024-02-28')
  assert.equal(row.target('5', '2024-02-28'), '2024-03-02')
  assert.equal(row.target('11', '2024-02-28'), '2024-02-28')
  assert.throws(() => row.target('0', today))
})

test('search, active purchase totals, all six sorts, tied fractional cents', () => {
  const active = { ...sample(), additional_entries: [], price: '0.01', buy_date: '2024-02-27' }
  const old = { ...sample(2), name: '手机', additional_entries: [], price: '0.01', buy_date: '2024-01-01',
    retire_date: '2024-01-07' }
  const view = new View([active, old], today, '', 0, 3, true)
  assert.deepEqual(view.counts, [2, 1, 1])
  assert.equal(view.daily, '¥0.01')
  assert.equal(money(view.assets), '¥0.01')
  for (let i = 0; i < 6; i++) {
    const ids = asc => new View([sample(), old], today, '', 0, i, asc).rows.map(r => r.item.id)
    assert.deepEqual(ids(true), ids(false).reverse())
  }
  assert.equal(new View([sample(), old], today, 'CAmera 黑色 相机 电池', 1, 0, true).rows.length, 1)
  assert.equal(new View([sample(), old], today, '', 2, 0, true).assets, 0n)
})

test('validates the whole document including nested IDs, formats and dates', () => {
  const doc = encode([sample()])
  assert.equal(JSON.parse(doc).format, 'dayvided')
  assert.equal(encode(decode(doc.replace('"dayvided"', '"guiwu"'))), doc)
  assert.equal(encode(decode('\uFEFF' + doc)), doc)
  for (const change of [
    b => b.version++, b => b.items.push(sample()), b => b.items[0].price = 3,
    b => b.items[0].additional_entries[0].item_id++, b => b.items[0].additional_entries[0].id++,
    b => b.items[0].buy_date = '2021-02-29', b => b.items[0].retire_date = '2019-01-01',
    b => b.items[0].buy_date = '2099-02-28', b => delete b.items[0].notes, b => b.items[0].id = 2 ** 53
  ]) {
    const b = JSON.parse(doc)
    change(b)
    assert.throws(() => decode(JSON.stringify(b), today))
  }
  assert.match(csv([new Cost({ ...sample(), name: '=1+1' }, today)]), /"'=1\+1"/)
})

test('actual Store SQL against in-memory SQLite with a simulated RDB bridge and failed second insert', async () => {
  const code = source('model/Ledger') + '\n' + source('data/Store').replace(/^import .*$/gm, '')
  const { Store } = await load(code)
  const db = new DatabaseSync(':memory:')
  const store = new Store()
  const bridge = {
    executeSql: async (sql, args = []) => db.prepare(sql).run(...args),
    querySql: async (sql, args) => {
      const rows = db.prepare(sql).all(...args)
      let i = -1
      return { rowCount: rows.length, goToNextRow: () => ++i < rows.length, getString: () => rows[i].payload, close() {} }
    },
    beginTransaction: () => db.exec('BEGIN'),
    commit: () => db.exec('COMMIT'),
    rollBack: () => db.exec('ROLLBACK')
  }
  globalThis.relationalStore = { SecurityLevel: { S1: 1 }, getRdbStore: async () => bridge }
  try {
    await store.open({})
    assert.equal(await store.hasBackup(), false)
    await store.save(sample())
    await store.replace([sample(2)])
    db.exec("CREATE TRIGGER fail BEFORE INSERT ON ledger WHEN NEW.id=4 BEGIN SELECT RAISE(ABORT,'full'); END")
    await assert.rejects(store.replace([sample(3), sample(4)]))
    assert.equal(encode(await store.read()), encode([sample(2)]))
    assert.equal(encode(await store.read(1)), encode([sample()]))
    await store.replace(await store.read(1))
    assert.equal(encode(await store.read()), encode([sample()]))
    await store.remove(1)
    assert.deepEqual(await store.read(), [])
    await store.replace([sample(3)])
    assert.equal(await store.hasBackup(), true)
    assert.deepEqual(await store.read(1), [])
    await store.replace(await store.read(1))
    assert.deepEqual(await store.read(), [])
    assert.equal(encode(await store.read(1)), encode([sample(3)]))
  } finally {
    db.close()
    delete globalThis.relationalStore
  }
})
