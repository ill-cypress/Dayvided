/** Independent of ArkUI and file APIs so the same code can be exercised on a PC. */
export const SORTS: string[] = ['购买时间', '购买价格', '使用天数', '日均成本', '净成本', '物品名称']
export const FILTERS: string[] = ['全部', '现役', '退役']
export const MAX_BYTES: number = 16 * 1024 * 1024
const DAY: number = 86400000
const UNIT: bigint = BigInt('1000000000000000000')

function pad(n: number): string {
  return String(n).padStart(2, '0')
}

export function localDate(d: Date = new Date()): string {
  return String(d.getFullYear()).padStart(4, '0') + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate())
}

export function timestamp(d: Date = new Date()): string {
  return localDate(d) + ' ' + pad(d.getHours()) + ':' + pad(d.getMinutes()) + ':' + pad(d.getSeconds())
}

// UTC midnight is used only for calendar arithmetic, never to determine the local day.
function ordinal(s: string): number {
  const d = new Date(s + 'T00:00:00Z')
  if (typeof s !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(s) || s.startsWith('0000') ||
    !Number.isFinite(d.getTime()) || d.toISOString().slice(0, 10) !== s) {
    throw new Error('日期无效')
  }
  return d.getTime() / DAY
}

function checkDate(s: string, today: string): void {
  if (ordinal(s) > ordinal(today)) {
    throw new Error('日期不能晚于今天')
  }
}

export class Entry {
  id: number = 0
  item_id: number = 0
  name: string = ''
  type: string = '支出'
  amount: string = ''
  date: string = localDate()
  created_at: string = timestamp()
}

export class Item {
  id: number = 0
  name: string = ''
  image_type: string = 'default'
  price: string = ''
  buy_date: string = localDate()
  retire_date: string = ''
  notes: string = ''
  created_at: string = timestamp()
  additional_entries: Entry[] = []
}

export class Book {
  format: string = 'dayvided'
  version: number = 1
  items: Item[] = []
}

export function copyItem(it: Item): Item {
  return JSON.parse(JSON.stringify(it)) as Item
}

// Keep imported legacy precision. Newly edited values are restricted to cents.
export function amount(text: string): bigint {
  if (typeof text !== 'string' || !/^[0-9]{1,12}(\.[0-9]{1,18})?$/.test(text)) {
    throw new Error('金额无效或超出范围')
  }
  const parts = text.split('.')
  return BigInt(parts[0]) * UNIT + BigInt((parts[1] || '').padEnd(18, '0'))
}

export function inputAmount(raw: string, previous: string = ''): string {
  const s = raw.trim()
  if (s !== '' && s === previous) {
    amount(s)
    return s
  }
  if (!/^(\d+(\.\d{0,2})?|\.\d{1,2})$/.test(s)) {
    throw new Error('请填写非负金额，最多两位小数')
  }
  const parts = s.split('.')
  const n = (parts[0].replace(/^0+/, '') || '0') + (parts[1] ? '.' + parts[1] : '')
  amount(n)
  return n
}

export function money(value: bigint, divisor: number = 1): string {
  return formatRatio(value, BigInt(divisor))
}

function formatRatio(value: bigint, divisor: bigint): string {
  const base = UNIT * divisor
  const abs = value < 0n ? -value : value
  const cents = (abs * 100n + base / 2n) / base
  const whole = String(cents / 100n).replace(/\B(?=(\d{3})+(?!\d))/g, ',')
  return '¥' + (value < 0n ? '-' : '') + whole + '.' + pad(Number(cents % 100n))
}

function checkId(id: number, seen: Set<number>): void {
  if (!Number.isSafeInteger(id) || id <= 0 || seen.has(id)) {
    throw new Error('账本编号无效或重复')
  }
  seen.add(id)
}

function checkText(value: string): void {
  if (typeof value !== 'string' || value.includes('\u0000')) {
    throw new Error('账本文本字段无效')
  }
  encodeURIComponent(value)
}

export function validate(items: Item[], today: string = localDate()): void {
  const ids = new Set<number>()
  const entries = new Set<number>()
  for (const it of items) {
    if (!it || Object.keys(it).length !== 9 || !Array.isArray(it.additional_entries)) {
      throw new Error('物品字段不完整')
    }
    checkId(it.id, ids)
    checkText(it.name)
    checkText(it.image_type)
    checkText(it.created_at)
    checkText(it.notes)
    if (!it.name.trim()) {
      throw new Error('请填写物品名称')
    }
    amount(it.price)
    checkDate(it.buy_date, today)
    if (it.retire_date !== '') {
      checkDate(it.retire_date, today)
      if (it.retire_date < it.buy_date) {
        throw new Error('退役日期不能早于购买日期')
      }
    }
    for (const e of it.additional_entries) {
      if (!e || Object.keys(e).length !== 7 || e.item_id !== it.id) {
        throw new Error('收支明细与物品不匹配')
      }
      checkId(e.id, entries)
      checkText(e.name)
      checkText(e.created_at)
      if (!e.name.trim() || (e.type !== '收入' && e.type !== '支出')) {
        throw new Error('请检查收支名称和类型')
      }
      amount(e.amount)
      checkDate(e.date, today)
    }
    if (JSON.stringify(it).length > 300000) {
      throw new Error('单件物品的明细过长')
    }
  }
}

export function decode(raw: string, today: string = localDate()): Item[] {
  const data = JSON.parse(raw.replace(/^\uFEFF/, '')) as Book
  if (!data || (data.format !== 'dayvided' && data.format !== 'guiwu') || data.version !== 1 ||
    Object.keys(data).length !== 3 || !Array.isArray(data.items)) {
    throw new Error('请选择物有时 v1 完整账本')
  }
  validate(data.items, today)
  return data.items
}

export function encode(items: Item[]): string {
  validate(items)
  const book = new Book()
  book.items = items
  return JSON.stringify(book)
}

export function nextId(items: Item[], entry: boolean): number {
  let max = 0
  for (const it of items) {
    if (entry) {
      for (const e of it.additional_entries) {
        max = Math.max(e.id, max)
      }
    } else {
      max = Math.max(it.id, max)
    }
  }
  return max + 1
}

export function prepare(draft: Item, original: Item, today: string): Item {
  const item = copyItem(draft)
  item.name = item.name.trim()
  if (!item.name) {
    throw new Error('请填写物品名称')
  }
  if (!item.price.trim()) {
    throw new Error('请填写购买价格，赠品可填 0')
  }
  item.price = inputAmount(item.price, original.price)
  for (const entry of item.additional_entries) {
    const prev = original.additional_entries.find((e: Entry) => e.id === entry.id)
    entry.name = entry.name.trim()
    if (!entry.name || !entry.amount.trim()) {
      throw new Error('请填写收支名称和金额，或移除空白明细')
    }
    entry.amount = inputAmount(entry.amount, prev ? prev.amount : '')
  }
  validate([item], today)
  return item
}

export class Cost {
  item: Item
  days: number
  price: bigint
  net: bigint
  income: bigint = 0n
  expense: bigint = 0n
  search: string

  constructor(it: Item, today: string) {
    this.item = it
    this.days = Math.max(1, ordinal(it.retire_date || today) - ordinal(it.buy_date))
    this.price = amount(it.price)
    const terms = [it.name, it.notes, it.image_type, it.buy_date]
    for (const e of it.additional_entries) {
      terms.push(e.name)
      if (e.type === '收入') {
        this.income += amount(e.amount)
      } else {
        this.expense += amount(e.amount)
      }
    }
    this.net = this.price + this.expense - this.income
    this.search = terms.join('\n').toLowerCase()
  }

  target(raw: string, today: string): string {
    const goal = amount(inputAmount(raw))
    if (goal <= 0n || this.item.retire_date || this.net <= 0n) {
      throw new Error('仅支持正目标和净成本为正的现役物品')
    }
    const days = (this.net + goal - 1n) / goal
    if (days <= BigInt(this.days)) {
      return today
    }
    const end = BigInt(ordinal(this.item.buy_date)) + days
    if (end > BigInt(ordinal('9999-12-31'))) {
      throw new Error('目标日期超出范围')
    }
    return new Date(Number(end) * DAY).toISOString().slice(0, 10)
  }
}

function compare(a: Cost, b: Cost, sort: number): number {
  if (sort === 2) {
    return a.days - b.days
  }
  if (sort === 0 || sort === 5) {
    const l = sort === 0 ? a.item.buy_date : a.item.name
    const r = sort === 0 ? b.item.buy_date : b.item.name
    return l === r ? 0 : (l > r ? 1 : -1)
  }
  if (sort === 3) {
    return Number(a.net * BigInt(b.days) - b.net * BigInt(a.days))
  }
  return Number(sort === 1 ? a.price - b.price : a.net - b.net)
}

export class View {
  rows: Cost[] = []
  counts: number[] = [0, 0, 0]
  assets: bigint = 0n
  daily: string = '¥0.00'

  constructor(items: Item[], today: string, query: string, filter: number, sort: number, asc: boolean) {
    const words = query.trim().toLowerCase().split(/\s+/)
    let sum = 0n
    let denominator = 1n
    for (const item of items) {
      const row = new Cost(item, today)
      if (!words.every((word: string) => row.search.includes(word))) {
        continue
      }
      const status = item.retire_date ? 2 : 1
      this.counts[0]++
      this.counts[status]++
      if (filter !== 0 && filter !== status) {
        continue
      }
      this.rows.push(row)
      if (status === 1) {
        this.assets += row.price
      }
      // Add exact fractions over their least common denominator, including half-cent ties.
      let a = denominator
      let b = BigInt(row.days)
      while (b !== 0n) {
        const rem = a % b
        a = b
        b = rem
      }
      const factor = BigInt(row.days) / a
      sum = sum * factor + row.net * (denominator / a)
      denominator *= factor
    }
    this.daily = formatRatio(sum, denominator)
    this.rows.sort((a: Cost, b: Cost) => compare(a, b, sort) * (asc ? 1 : -1))
  }
}

function cell(value: string): string {
  return '"' + (/^\s*[=+\-@]/.test(value) ? "'" : '') + value.replace(/"/g, '""') + '"'
}

export function csv(rows: Cost[]): string {
  const lines = ['\uFEFF物品名称,图标,状态,购买日期,退役日期,使用天数,购买价格,附加支出,附加收入,净成本,日均成本,备注,附加项明细']
  for (const row of rows) {
    const it = row.item
    const details = it.additional_entries.map((e: Entry) => [e.date, e.type, e.amount, e.name].join(' ')).join('\n')
    lines.push([cell(it.name), cell(it.image_type), it.retire_date ? '退役' : '现役', it.buy_date,
      it.retire_date, String(row.days), it.price, money(row.expense), money(row.income),
      money(row.net), money(row.net, row.days), cell(it.notes), cell(details)]
      .map((v: string) => v.startsWith('¥') ? v.slice(1).replace(/,/g, '') : v).join(','))
  }
  return lines.join('\r\n') + '\r\n'
}
