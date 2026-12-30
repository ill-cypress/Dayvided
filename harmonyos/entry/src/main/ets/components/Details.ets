import { Cost, Entry as TransactionRow, localDate, money } from '../model/Ledger'
import { iconFor } from './Icons'

@Component
export struct Details {
  @Prop row: Cost
  onRemove: () => void = () => {}
  @State private target: string = ''

  private forecast(): string {
    if (!this.target) {
      return '假设净成本保持不变'
    }
    try {
      const today = localDate()
      const end = new Cost(this.row.item, today).target(this.target, today)
      return end === today ? '今天已达标' : '预计 ' + end + ' 达标'
    } catch (error) {
      return (error as Error).message
    }
  }

  @Builder
  pair(title: string, value: string) {
    Row({ space: 10 }) {
      Text(title).fontSize(15).fontColor($r('app.color.muted'))
      Text(value).fontSize(16).fontColor($r('app.color.ink')).layoutWeight(1).textAlign(TextAlign.End)
    }.width('100%')
  }

  build() {
    Scroll() {
      Column({ space: 14 }) {
        Column({ space: 10 }) {
          Row({ space: 12 }) {
            Image(iconFor(this.row.item.image_type)).width(46).height(46).padding(9)
              .borderRadius(14).backgroundColor('#24FFFFFF')
            Text(this.row.item.name).fontSize(21).fontWeight(FontWeight.Bold).fontColor(Color.White).layoutWeight(1)
          }.width('100%')
          Text(money(this.row.net, this.row.days)).fontSize(37).minFontSize(18).maxLines(1)
            .fontWeight(FontWeight.Bold).fontColor(Color.White).margin({ top: 10 })
          Text('日均成本   ·   使用 ' + this.row.days + ' 天' + (this.row.item.retire_date ? '   ·   已退役' : ''))
            .fontSize(14).fontColor('#C5E8E2')
        }.alignItems(HorizontalAlign.Start).padding(20).width('100%').borderRadius(24)
          .backgroundColor($r('app.color.hero'))
        Column({ space: 16 }) {
          this.pair('购买日期', this.row.item.buy_date)
          if (this.row.item.retire_date) {
            this.pair('退役日期', this.row.item.retire_date)
          }
          this.pair('购买价格', money(this.row.price))
          this.pair('附加支出', money(this.row.expense))
          this.pair('附加收入', money(this.row.income))
          Divider().color($r('app.color.line'))
          this.pair('净成本', money(this.row.net))
          if (this.row.item.notes) {
            Text(this.row.item.notes).width('100%').fontSize(15).fontColor($r('app.color.muted')).lineHeight(23)
          }
        }.padding(18).width('100%').borderRadius(20).backgroundColor($r('app.color.card'))
        if (!this.row.item.retire_date && this.row.net > 0n) {
          Column({ space: 12 }) {
            Text('日均试算').fontSize(17).fontWeight(FontWeight.Bold).fontColor($r('app.color.ink'))
            TextInput({ text: this.target, placeholder: '目标日均成本（元）' })
              .type(InputType.NUMBER_DECIMAL).onChange((s: string) => this.target = s)
            Text(this.forecast()).fontSize(14).fontColor($r('app.color.primary'))
          }.alignItems(HorizontalAlign.Start).padding(18).width('100%').backgroundColor($r('app.color.card'))
            .borderRadius(20)
        }
        if (this.row.item.additional_entries.length > 0) {
          Column({ space: 14 }) {
            Text('收支明细').width('100%').fontSize(17).fontWeight(FontWeight.Bold).fontColor($r('app.color.ink'))
            ForEach(this.row.item.additional_entries, (e: TransactionRow) => {
              Row({ space: 8 }) {
                Column({ space: 4 }) {
                  Text(e.name).fontSize(16).fontColor($r('app.color.ink'))
                  Text(e.date + '   ·   ' + e.type).fontSize(13).fontColor($r('app.color.muted'))
                }.layoutWeight(1).alignItems(HorizontalAlign.Start)
                Text((e.type === '收入' ? '＋' : '−') + '¥' + e.amount).fontSize(16)
                  .fontColor(e.type === '收入' ? $r('app.color.primary') : $r('app.color.ink')).constraintSize({ maxWidth: '55%' })
              }.width('100%')
            }, (e: TransactionRow) => JSON.stringify(e))
          }.padding(18).width('100%').borderRadius(20).backgroundColor($r('app.color.card'))
        }
        Button('删除物品').fontColor($r('app.color.danger')).backgroundColor(Color.Transparent)
          .onClick(() => this.onRemove())
      }.padding({ bottom: 28 }).width('100%')
    }.width('100%').height('100%').align(Alignment.Top).scrollBar(BarState.Off)
  }
}
