import { readFileSync, writeFileSync } from 'node:fs'
import { ledger } from './loader.mjs'

const items = ledger.decode(readFileSync(process.argv[2], 'utf8'))
writeFileSync(process.argv[3], ledger.encode(items))
const view = new ledger.View(items, '2024-03-01', '', 0, 0, true)
console.log(JSON.stringify([ledger.money(view.assets), view.daily,
  view.rows.map(r => [r.item.id, r.days, ledger.money(r.net), ledger.money(r.net, r.days)])]))
