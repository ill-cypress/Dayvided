import { relationalStore } from '@kit.ArkData'
import { common } from '@kit.AbilityKit'
import { Item, validate } from '../model/Ledger'

// Each item and its entries form one row. Slot 1 holds the pre-import snapshot.
export class Store {
  private db?: relationalStore.RdbStore

  async open(context: common.UIAbilityContext): Promise<void> {
    const config: relationalStore.StoreConfig = {
      name: 'dayvided.db',
      securityLevel: relationalStore.SecurityLevel.S1
    }
    const db = await relationalStore.getRdbStore(context, config)
    await db.executeSql('CREATE TABLE IF NOT EXISTS ledger (slot INTEGER, id INTEGER, created TEXT, ' +
      'payload TEXT NOT NULL, PRIMARY KEY(slot,id))')
    this.db = db
  }

  private connection(): relationalStore.RdbStore {
    if (!this.db) {
      throw new Error('账本尚未打开')
    }
    return this.db
  }

  async read(slot: number = 0): Promise<Item[]> {
    const result = await this.connection().querySql(
      'SELECT payload FROM ledger WHERE slot=? AND id>0 ORDER BY created DESC,id DESC', [slot])
    const rows: Item[] = []
    try {
      while (result.goToNextRow()) {
        rows.push(JSON.parse(result.getString(0)) as Item)
      }
      if (rows.length !== result.rowCount) {
        throw new Error('账本读取不完整')
      }
    } finally {
      result.close()
    }
    validate(rows)
    return rows
  }

  async save(item: Item): Promise<void> {
    validate([item])
    await this.connection().executeSql('INSERT OR REPLACE INTO ledger(slot,id,created,payload) VALUES(0,?,?,?)',
      [item.id, item.created_at, JSON.stringify(item)])
  }

  async remove(id: number): Promise<void> {
    await this.connection().executeSql('DELETE FROM ledger WHERE slot=0 AND id=?', [id])
  }

  async hasBackup(): Promise<boolean> {
    const result = await this.connection().querySql('SELECT id FROM ledger WHERE slot=? LIMIT 1', [1])
    try {
      return result.rowCount > 0
    } finally {
      result.close()
    }
  }

  async replace(items: Item[]): Promise<void> {
    validate(items)
    const db = this.connection()
    db.beginTransaction()
    try {
      await db.executeSql('DELETE FROM ledger WHERE slot=1')
      await db.executeSql('UPDATE ledger SET slot=1 WHERE slot=0')
      // ID zero marks an existing backup even if the previous ledger was empty.
      await db.executeSql("INSERT INTO ledger(slot,id,created,payload) VALUES(1,0,'','')")
      for (const item of items) {
        await this.save(item)
      }
      db.commit()
    } catch (error) {
      db.rollBack()
      throw error as Error
    }
  }
}
