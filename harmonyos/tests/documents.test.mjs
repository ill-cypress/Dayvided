import { test } from 'node:test'
import assert from 'node:assert/strict'
import { ledger, load, source } from './loader.mjs'

// Simulate the system picker and file descriptors. No access to user documents.
test('document bridge handles Unicode, cancellation, size limit, short I/O and cleanup', async () => {
  const files = await load(source('model/Ledger') + '\n' + source('data/Documents').replace(/^import .*$/gm, ''))
  const book = ledger.encode([Object.assign(new ledger.Item(), {
    id: 1, name: '镜头 📷', price: '1399.99', notes: '第一行\n第二行'
  })])
  let data = new Uint8Array()
  let closed = 0
  let short = false
  let cancel = false
  const choose = () => cancel ? [] : ['file://demo']
  globalThis.picker = { DocumentSelectOptions: class {}, DocumentSaveOptions: class {},
    DocumentViewPicker: class {
      select = choose
      save(options) {
        assert.match(options.newFileNames[0], /^物有时_\d{8}_\d{6}\.dayvided\.json$/)
        return choose()
      }
    } }
  globalThis.util = {
    TextDecoder: { create: (name, options) => {
      const decoder = new TextDecoder(name, options)
      return { decodeToString: buffer => decoder.decode(buffer) }
    } },
    TextEncoder: class { encodeInto(text) { return new TextEncoder().encode(text) } }
  }
  globalThis.fs = {
    OpenMode: { READ_ONLY: 0, WRITE_ONLY: 1, TRUNC: 2 },
    open: () => ({ fd: 1 }),
    stat: () => ({ size: data.length }),
    read: (fd, buffer) => { new Uint8Array(buffer).set(data); return data.length - Number(short) },
    write: (fd, buffer) => { data = new Uint8Array(buffer); return data.length - Number(short) },
    close: () => closed++
  }
  try {
    assert.equal(await files.saveFile({}, book, false), true)
    assert.equal(ledger.encode(await files.chooseBook({})), book)
    short = true
    await assert.rejects(files.saveFile({}, book, false))
    await assert.rejects(files.chooseBook({}))
    data = new Uint8Array(ledger.MAX_BYTES + 1)
    await assert.rejects(files.chooseBook({}))
    cancel = true
    assert.equal(await files.chooseBook({}), undefined)
    assert.equal(await files.saveFile({}, book, false), false)
    assert.equal(closed, 5)
  } finally {
    delete globalThis.fs
    delete globalThis.picker
    delete globalThis.util
  }
})
