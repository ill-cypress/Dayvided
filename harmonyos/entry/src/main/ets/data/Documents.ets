import { fileIo as fs, picker } from '@kit.CoreFileKit'
import { common } from '@kit.AbilityKit'
import { util } from '@kit.ArkTS'
import { decode, Item, MAX_BYTES, timestamp } from '../model/Ledger'

export async function chooseBook(context: common.UIAbilityContext): Promise<Item[] | undefined> {
  const options = new picker.DocumentSelectOptions()
  options.maxSelectNumber = 1
  options.fileSuffixFilters = ['.json']
  const uris = await new picker.DocumentViewPicker(context).select(options)
  if (uris.length === 0) {
    return undefined
  }
  const file = await fs.open(uris[0], fs.OpenMode.READ_ONLY)
  try {
    const size = (await fs.stat(file.fd)).size
    if (size <= 0 || size > MAX_BYTES) {
      throw new Error('请选择不超过 16 MiB 的非空账本')
    }
    const bytes = new ArrayBuffer(size)
    const count = await fs.read(file.fd, bytes)
    if (count !== size) {
      throw new Error('文件读取不完整，请重试')
    }
    const decoder = util.TextDecoder.create('utf-8', { fatal: true })
    return decode(decoder.decodeToString(new Uint8Array(bytes)))
  } finally {
    await fs.close(file)
  }
}

export async function saveFile(context: common.UIAbilityContext, text: string, csv: boolean): Promise<boolean> {
  const bytes = new util.TextEncoder().encodeInto(text)
  if (!csv && bytes.byteLength > MAX_BYTES) {
    throw new Error('账本超过 16 MiB，无法跨端导出')
  }
  const options = new picker.DocumentSaveOptions()
  const date = timestamp().replace(/[-:]/g, '').replace(' ', '_')
  options.newFileNames = ['物有时_' + date + (csv ? '.csv' : '.dayvided.json')]
  const uris = await new picker.DocumentViewPicker(context).save(options)
  if (uris.length === 0) {
    return false
  }
  const file = await fs.open(uris[0], fs.OpenMode.WRITE_ONLY | fs.OpenMode.TRUNC)
  try {
    const written = await fs.write(file.fd, bytes.buffer)
    if (written !== bytes.byteLength) {
      throw new Error('文件未完整写入，请重新导出')
    }
    return true
  } finally {
    await fs.close(file)
  }
}
