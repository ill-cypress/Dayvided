import { Entry as TransactionRow, Item, localDate, Cost, prepare, money } from '../model/Ledger'
import { ICONS, IconChoice, iconFor } from './Icons'

@Component
export struct Editor {
  @Link draft: Item
  original: Item = new Item()
  firstEntryId: number = 1
  @State private picking: boolean = false
  @State private preview: string = ''
  private next: number = 1

  aboutToAppear(): void {
    this.next = this.firstEntryId
    this.refresh()
  }

  private refresh(): void {
    try {
      const today = localDate()
      const row = new Cost(prepare(this.draft, this.original, today), today)
      this.preview = '使用 ' + row.days + ' 天   ·   净成本 ' + money(row.net) + '   ·   日均 ' + money(row.net, row.days)
    } catch {
      this.preview = '填写完整后可预览日均成本'
    }
  }

  private pick(value: string, done: (s: string) => void): void {
    this.getUIContext().showDatePickerDialog({
      start: new Date(1900, 0, 1),
      end: new Date(),
      selected: new Date(value + 'T12:00:00'),
      onDateAccept: (date: Date) => {
        done(localDate(date))
        this.refresh()
      }
    })
  }

  private add(): void {
    const e = new TransactionRow()
    e.item_id = this.draft.id
    e.id = this.next++
    this.draft.additional_entries = this.draft.additional_entries.concat([e])
    this.refresh()
  }

  private remove(id: number): void {
    this.draft.additional_entries = this.draft.additional_entries.filter((e: TransactionRow) => e.id !== id)
    this.refresh()
  }

  @Builder
  dateRow(title: string, value: string, buy: boolean) {
    Row() {
      Text(title).fontSize(15).fontColor($r('app.color.ink')).layoutWeight(1)
      Button(value + '  ›').fontColor($r('app.color.primary')).backgroundColor($r('app.color.tint'))
        .fontSize(15).onClick(() => {
          this.pick(value, (s: string) => {
            if (buy) {
              this.draft.buy_date = s
            } else {
              this.draft.retire_date = s
            }
          })
        })
    }.width('100%')
  }

  @Builder
  entryRow(e: TransactionRow) {
    Column({ space: 10 }) {
      Row({ space: 6 }) {
        Button(e.type + ' ⇄').fontSize(14).fontColor($r('app.color.primary')).backgroundColor($r('app.color.tint'))
          .onClick(() => {
            e.type = e.type === '支出' ? '收入' : '支出'
            this.draft.additional_entries = this.draft.additional_entries.slice()
            this.refresh()
          })
        Text(e.date + '  ›').fontSize(14).fontColor($r('app.color.muted')).layoutWeight(1)
          .textAlign(TextAlign.Center).height(44).onClick(() => {
            this.pick(e.date, (s: string) => {
              e.date = s
              this.draft.additional_entries = this.draft.additional_entries.slice()
            })
          })
        Button('移除').fontSize(14).fontColor($r('app.color.danger')).backgroundColor(Color.Transparent)
          .onClick(() => this.remove(e.id))
      }.width('100%')
      Row({ space: 8 }) {
        TextInput({ text: e.name, placeholder: e.type === '支出' ? '如 维修' : '如 转卖' })
          .layoutWeight(3).onChange((s: string) => {
            e.name = s
            this.refresh()
          })
        TextInput({ text: e.amount, placeholder: '金额' }).type(InputType.NUMBER_DECIMAL)
          .layoutWeight(2).onChange((s: string) => {
            e.amount = s
            this.refresh()
          })
      }
    }.padding(14).backgroundColor($r('app.color.card')).borderRadius(18).width('100%')
  }

  build() {
    Scroll() {
      Column({ space: 12 }) {
        Column({ space: 14 }) {
          Row({ space: 12 }) {
            Image(iconFor(this.draft.image_type)).width(48).height(48).padding(10)
              .backgroundColor('#087669').borderRadius(15)
            Text(this.draft.image_type === 'default' ? '选择物品图标' : this.draft.image_type)
              .layoutWeight(1).fontSize(16).fontColor($r('app.color.ink'))
            Text(this.picking ? '收起' : '更换  ›').fontColor($r('app.color.primary')).fontSize(14)
          }.width('100%').onClick(() => this.picking = !this.picking)
          if (this.picking) {
            Flex({ wrap: FlexWrap.Wrap }) {
              ForEach(ICONS, (icon: IconChoice) => {
                Column({ space: 4 }) {
                  Image(icon.image).width(40).height(40).padding(8)
                    .backgroundColor(icon.name === this.draft.image_type ? '#087669' : '#637E80').borderRadius(12)
                  Text(icon.name === 'default' ? '默认' : icon.name).fontSize(11)
                    .fontColor($r('app.color.ink')).maxLines(1).minFontSize(9)
                }.width('25%').padding({ bottom: 12 }).onClick(() => {
                  this.draft.image_type = icon.name
                  this.picking = false
                })
              }, (icon: IconChoice) => icon.name)
            }
          }
          TextInput({ text: this.draft.name, placeholder: '物品名称' }).onChange((s: string) => {
            this.draft.name = s
            this.refresh()
          })
          TextInput({ text: this.draft.price, placeholder: '购买价格（元）' }).type(InputType.NUMBER_DECIMAL)
            .onChange((s: string) => {
              this.draft.price = s
              this.refresh()
            })
          this.dateRow('购买日期', this.draft.buy_date, true)
          Row() {
            Text('已退役').fontColor($r('app.color.ink')).fontSize(15).layoutWeight(1)
            Toggle({ type: ToggleType.Switch, isOn: this.draft.retire_date !== '' }).selectedColor('#087669')
              .onChange((on: boolean) => {
                this.draft.retire_date = on ? localDate() : ''
                this.refresh()
              })
          }.width('100%')
          if (this.draft.retire_date) {
            this.dateRow('退役日期', this.draft.retire_date, false)
          }
          TextArea({ text: this.draft.notes, placeholder: '备注（选填）' }).height(80)
            .onChange((s: string) => this.draft.notes = s)
        }.width('100%').backgroundColor($r('app.color.card')).borderRadius(22).padding(16)
        Text(this.preview).fontSize(13).fontColor($r('app.color.primary')).width('100%')
          .textAlign(TextAlign.Center).padding(8)
        Row() {
          Text('收支明细').fontWeight(FontWeight.Bold).fontColor($r('app.color.ink')).fontSize(19).layoutWeight(1)
          Button('＋ 记一笔').backgroundColor($r('app.color.tint')).fontColor($r('app.color.primary'))
            .fontSize(15).onClick(() => this.add())
        }.width('100%')
        ForEach(this.draft.additional_entries, (e: TransactionRow) => {
          this.entryRow(e)
        }, (e: TransactionRow) => String(e.id) + e.type + e.date)
        if (this.draft.additional_entries.length > 0) {
          Button('＋ 再记一笔').fontColor($r('app.color.primary')).backgroundColor(Color.Transparent)
            .onClick(() => this.add())
        }
      }.padding({ bottom: 32 }).width('100%')
    }.width('100%').height('100%').align(Alignment.Top).scrollBar(BarState.Off)
  }
}
