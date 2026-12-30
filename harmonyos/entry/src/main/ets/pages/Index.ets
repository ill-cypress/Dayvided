import { common } from '@kit.AbilityKit'
import { KeyboardAvoidMode } from '@kit.ArkUI'
import { Store } from '../data/Store'
import { chooseBook, saveFile } from '../data/Documents'
import { Details } from '../components/Details'
import { Editor } from '../components/Editor'
import { Settings, AboutDayvided } from '../components/Settings'
import { iconFor } from '../components/Icons'
import { FeedBars } from '../model/FeedBars'
import { Item, View, Cost, FILTERS, SORTS, localDate, copyItem, csv, encode, money, nextId, prepare } from '../model/Ledger'

enum LedgerPage {
  Home,
  Detail,
  Edit,
  Data,
  Settings,
  About
}

@Entry
@Component
struct Index {
  private store: Store = new Store()
  private items: Item[] = []
  private original: Item = new Item()
  private timer: number = -1
  private creating: boolean = false
  private dataOrigin: LedgerPage = LedgerPage.Home
  private feed: ListScroller = new ListScroller()
  private bars: FeedBars = new FeedBars()
  @State private barsHidden: boolean = false
  @State private pastIntro: boolean = false
  @State private searching: boolean = false
  @State private screen: LedgerPage = LedgerPage.Home
  @State private day: string = localDate()
  @State private busy: boolean = false
  @State private failure: string = ''
  @State private query: string = ''
  @State private filter: number = 0
  @State private sort: number = 0
  @State private asc: boolean = false
  @State private view: View = new View([], localDate(), '', 0, 0, false)
  @State private draft: Item = new Item()
  @State private selected: Cost | undefined = undefined

  private abilityContext(): common.UIAbilityContext {
    return this.getUIContext().getHostContext() as common.UIAbilityContext
  }

  private notify(text: string): void {
    this.getUIContext().getPromptAction().showToast({ message: text, duration: 2400 })
  }

  private confirm(title: string, message: string, action: string, done: () => void): void {
    this.getUIContext().showAlertDialog({
      title: title, message: message,
      primaryButton: { value: '取消', action: () => {} },
      secondaryButton: { value: action, fontColor: $r('app.color.danger'), action: done }
    })
  }

  aboutToAppear(): void {
    this.getUIContext().setKeyboardAvoidMode(KeyboardAvoidMode.RESIZE)
    this.start()
    this.timer = setInterval(() => this.checkDay(), 30000)
  }

  aboutToDisappear(): void {
    clearInterval(this.timer)
  }

  onPageShow(): void {
    this.checkDay()
  }

  private checkDay(): void {
    if (this.day !== localDate()) {
      this.day = localDate()
      this.refresh()
      if (this.selected) {
        this.selected = new Cost(this.selected.item, this.day)
      }
    }
  }

  private async start(): Promise<void> {
    this.busy = true
    try {
      await this.store.open(this.abilityContext())
      await this.reload()
    } catch (error) {
      this.failure = '无法打开账本。请重试，或检查本机存储空间。'
    } finally {
      this.busy = false
    }
  }

  private refresh(): void {
    this.view = new View(this.items, this.day, this.query, this.filter, this.sort, this.asc)
  }

  private reset(): void {
    this.query = ''
    this.filter = 0
    this.refresh()
  }

  private async reload(): Promise<void> {
    try {
      this.items = await this.store.read()
      this.refresh()
      this.failure = ''
    } catch (error) {
      this.failure = '账本读取失败。请重试，原数据已保留。'
    }
  }

  private back(): void {
    if (this.busy) {
      return
    }
    if (this.screen === LedgerPage.Edit) {
      const previous = this.creating ? LedgerPage.Home : LedgerPage.Detail
      if (JSON.stringify(this.draft) !== JSON.stringify(this.original)) {
        this.confirm('放弃修改？', '退出后将丢失本次未保存的更改。', '放弃', () => this.screen = previous)
        return
      }
      this.screen = previous
    } else if (this.screen === LedgerPage.Data) {
      this.screen = this.dataOrigin
    } else if (this.screen === LedgerPage.About) {
      this.screen = LedgerPage.Settings
    } else {
      this.screen = LedgerPage.Home
    }
  }

  onBackPress(): boolean {
    if (this.screen === LedgerPage.Home && !this.busy) {
      return false
    }
    this.back()
    return true
  }

  private edit(create: boolean): void {
    this.creating = create
    if (create) {
      this.original = new Item()
      this.original.id = nextId(this.items, false)
    } else if (this.selected) {
      this.original = copyItem(this.selected.item)
    } else {
      return
    }
    this.draft = copyItem(this.original)
    this.screen = LedgerPage.Edit
  }

  private async save(): Promise<void> {
    if (this.busy) {
      return
    }
    this.busy = true
    try {
      const item = prepare(this.draft, this.original, localDate())
      await this.store.save(item)
      this.selected = new Cost(item, localDate())
      this.screen = LedgerPage.Detail
      await this.reload()
      if (!this.view.rows.some((row: Cost) => row.item.id === item.id)) {
        this.reset()
      }
    } catch (error) {
      this.notify((error as Error).message || '未能保存，请重试')
    } finally {
      this.busy = false
    }
  }

  private async remove(id: number): Promise<void> {
    if (this.busy) {
      return
    }
    this.busy = true
    try {
      await this.store.remove(id)
      this.screen = LedgerPage.Home
      this.selected = undefined
      await this.reload()
    } catch {
      this.notify('删除失败，请重试')
    } finally {
      this.busy = false
    }
  }

  private askRemove(): void {
    if (this.selected) {
      const it = this.selected.item
      this.confirm('删除这件物品？', '「' + it.name + '」及其全部收支将一并删除。', '删除', () => {
        this.remove(it.id)
      })
    }
  }

  private async send(asCsv: boolean): Promise<void> {
    if (this.busy) {
      return
    }
    this.busy = true
    try {
      const text = asCsv ? csv(this.view.rows) : encode(this.items)
      if (await saveFile(this.abilityContext(), text, asCsv)) {
        this.notify(asCsv ? '当前清单已导出' : '完整账本已导出')
      }
    } catch (error) {
      this.notify((error as Error).message || '导出失败，请重试')
    } finally {
      this.busy = false
    }
  }

  private async receive(restore: boolean): Promise<void> {
    if (this.busy) {
      return
    }
    this.busy = true
    try {
      if (restore && !(await this.store.hasBackup())) {
        this.notify('还没有自动备份')
        return
      }
      const incoming = restore ? await this.store.read(1) : await chooseBook(this.abilityContext())
      if (incoming === undefined) {
        return
      }
      let entries = 0
      for (const it of incoming) {
        entries += it.additional_entries.length
      }
      this.confirm(restore ? '恢复上次导入前的账本？' : '替换本机完整账本？',
        '将写入 ' + incoming.length + ' 件物品、' + entries + ' 笔收支。当前 ' + this.items.length +
        ' 件物品将先备份，再全部替换。只保留最近一次替换前的备份。', '确认替换', () => {
          this.replace(incoming)
        })
    } catch (error) {
      this.notify('未导入。' + ((error as Error).message || '请检查文件格式'))
    } finally {
      this.busy = false
    }
  }

  private async replace(incoming: Item[]): Promise<void> {
    this.busy = true
    try {
      await this.store.replace(incoming)
      this.selected = undefined
      this.screen = LedgerPage.Home
      await this.reload()
      this.reset()
      if (!this.failure) {
        this.notify('已导入 ' + this.items.length + ' 件物品')
      }
    } catch {
      this.notify('导入失败，未替换本机账本')
    } finally {
      this.busy = false
    }
  }

  private sortOptions(): MenuElement[] {
    return SORTS.map((name: string, index: number): MenuElement => {
      const option: MenuElement = {
        value: name,
        action: () => {
          this.sort = index
          this.refresh()
        }
      }
      return option
    })
  }

  private openData(): void {
    this.dataOrigin = this.screen
    this.screen = LedgerPage.Data
  }

  private showHomeBars(): void {
    this.bars.reset()
    this.barsHidden = false
    this.pastIntro = false
  }

  private toTop(): void {
    this.feed.scrollToIndex(0, true, ScrollAlign.START)
  }

  private pageTitle(): string {
    if (this.screen === LedgerPage.About) {
      return '关于物有时'
    }
    if (this.screen === LedgerPage.Data) {
      return '数据管理'
    }
    if (this.screen === LedgerPage.Detail) {
      return '物品详情'
    }
    return this.creating ? '添加物品' : '编辑物品'
  }

  @Builder
  navItem(page: LedgerPage, label: string, icon: Resource) {
    Row({ space: 8 }) {
      Image(icon).width(21).height(21)
        .opacity(this.screen === page ? 1 : 0.72)
      Text(label).fontSize(15).fontWeight(this.screen === page ? FontWeight.Bold : FontWeight.Medium)
        .fontColor(this.screen === page ? $r('app.color.primary') : $r('app.color.muted'))
    }.layoutWeight(1).height(44).justifyContent(FlexAlign.Center).borderRadius(22)
      .backgroundColor(this.screen === page ? $r('app.color.tint') : Color.Transparent)
      .accessibilityGroup(true).accessibilityText(label + (this.screen === page ? '，已选中' : ''))
      .onClick(() => {
        if (this.screen !== page) {
          this.screen = page
        } else if (page === LedgerPage.Home) {
          this.toTop()
        }
      })
  }

  private navigationHidden(): boolean {
    return this.screen === LedgerPage.Home && (this.barsHidden || this.searching)
  }

  @Builder
  navigation() {
    Row({ space: 4 }) {
      this.navItem(LedgerPage.Home, '首页', $r('app.media.ui_home'))
      this.navItem(LedgerPage.Settings, '设置', $r('app.media.ui_settings'))
    }.width(224).constraintSize({ maxWidth: '94%' }).padding(5).borderRadius(28)
      .backgroundBlurStyle(BlurStyle.COMPONENT_THICK)
      .border({ width: 0.8, color: '#40FFFFFF' })
      .shadow({ radius: 18, color: '#28051719', offsetY: 5 })
      .margin({ bottom: 12 })
      .translate({ y: this.navigationHidden() ? 86 : 0 }).opacity(this.navigationHidden() ? 0 : 1)
      .animation({ duration: 210, curve: Curve.EaseOut })
      .hitTestBehavior(this.navigationHidden() ? HitTestMode.None : HitTestMode.Default)
      .accessibilityLevel(this.navigationHidden() ? 'no-hide-descendants' : 'auto')
      .enabled(!this.busy)
  }

  private compactHeaderHidden(): boolean {
    return !this.pastIntro || this.barsHidden || this.searching
  }

  @Builder
  compactHeader() {
    Row({ space: 8 }) {
      Image($r('app.media.app_icon')).height(28).width(28).borderRadius(9)
      Text($r('app.string.app_name')).fontSize(18).fontWeight(FontWeight.Bold)
        .fontColor($r('app.color.ink')).layoutWeight(1)
      Text('回到顶部 ↑').fontColor($r('app.color.primary')).fontSize(14)
    }.width('100%').height(48).padding({ left: 14, right: 16 }).borderRadius(18)
      .backgroundBlurStyle(BlurStyle.COMPONENT_THICK)
      .shadow({ radius: 10, color: '#1C051719', offsetY: 3 })
      .margin({ top: 6 }).translate({ y: this.compactHeaderHidden() ? -70 : 0 }).opacity(this.compactHeaderHidden() ? 0 : 1)
      .animation({ duration: 180, curve: Curve.EaseOut })
      .hitTestBehavior(this.compactHeaderHidden() ? HitTestMode.None : HitTestMode.Default)
      .accessibilityGroup(true).accessibilityLevel(this.compactHeaderHidden() ? 'no-hide-descendants' : 'auto')
      .onClick(() => this.toTop())
  }

  @Builder
  header() {
    Row({ space: 8 }) {
      if (this.screen === LedgerPage.Home) {
        Image($r('app.media.app_icon')).height(34).width(34).borderRadius(10)
        Text($r('app.string.app_name')).fontWeight(FontWeight.Bold).fontSize(25).minFontSize(16)
          .maxLines(1).fontColor($r('app.color.ink')).layoutWeight(1)
        Button('数据管理').fontColor($r('app.color.primary')).fontSize(14).backgroundColor(Color.Transparent)
          .onClick(() => this.openData())
      } else if (this.screen === LedgerPage.Settings) {
        Text('设置').fontSize(25).fontWeight(FontWeight.Bold).fontColor($r('app.color.ink')).layoutWeight(1)
      } else {
        Button('‹ 返回').fontColor($r('app.color.primary')).fontSize(16).backgroundColor(Color.Transparent)
          .padding({ left: 0, right: 6 }).onClick(() => this.back())
        Text(this.pageTitle())
          .fontSize(19).fontWeight(FontWeight.Bold).fontColor($r('app.color.ink')).layoutWeight(1)
        if (this.screen === LedgerPage.Edit || this.screen === LedgerPage.Detail) {
          Button(this.screen === LedgerPage.Edit ? '保存' : '编辑').fontSize(15)
            .backgroundColor('#087669').fontColor(Color.White).onClick(() => {
              if (this.screen === LedgerPage.Edit) {
                this.save()
              } else {
                this.edit(false)
              }
            })
        }
      }
    }.height(64).width('100%')
  }

  @Builder
  overview() {
    Column({ space: 6 }) {
      Row() {
        Text('现役总资产').fontSize(14).fontColor('#CCEBE4').layoutWeight(1)
        Text(this.day.replace(/-/g, '.')).fontSize(13).fontColor('#CCEBE4')
      }.width('100%')
      Text(money(this.view.assets)).fontSize(35).fontWeight(FontWeight.Bold).fontColor(Color.White)
        .maxLines(1).minFontSize(17).width('100%')
      Divider().color('#33FFFFFF').margin({ top: 7, bottom: 5 })
      Row({ space: 6 }) {
        Text('日均总成本').fontSize(13).fontColor('#CCEBE4')
        Text(this.view.daily).fontSize(17).fontWeight(FontWeight.Medium).fontColor(Color.White)
          .layoutWeight(1).minFontSize(11).maxLines(1)
        Text(this.view.rows.length + ' 件物品').fontSize(13).fontColor('#CCEBE4')
      }.width('100%')
    }.width('100%').padding(18).borderRadius(22)
      .linearGradient({ angle: 120, colors: [['#064E49', 0], ['#0B776B', 1]] })
  }

  @Builder
  tab(label: string, index: number) {
    Text(label + ' ' + this.view.counts[index]).fontSize(14).fontWeight(FontWeight.Medium)
      .fontColor(this.filter === index ? $r('app.color.primary') : $r('app.color.muted'))
      .backgroundColor(this.filter === index ? $r('app.color.tint') : Color.Transparent)
      .height(36).padding({ left: 8, right: 8 }).borderRadius(16).maxLines(1)
      .onClick(() => {
        this.filter = index
        this.refresh()
      })
  }

  @Builder
  itemCard(row: Cost) {
    Row({ space: 12 }) {
      Image(iconFor(row.item.image_type)).width(46).height(46).padding(10)
        .backgroundColor(row.item.retire_date ? '#688081' : '#087669').borderRadius(15)
      Column({ space: 6 }) {
        Text(row.item.name).fontSize(17).fontWeight(FontWeight.Medium).fontColor($r('app.color.ink'))
          .maxLines(1).textOverflow({ overflow: TextOverflow.Ellipsis })
        Text((row.item.retire_date ? '退役  ·  ' : '') + row.days + ' 天  ·  ' + money(row.net))
          .fontColor($r('app.color.muted')).fontSize(12).maxLines(1).textOverflow({ overflow: TextOverflow.Ellipsis })
      }.layoutWeight(1).alignItems(HorizontalAlign.Start)
      Column({ space: 4 }) {
        Text(money(row.net, row.days)).fontSize(18).fontWeight(FontWeight.Bold).minFontSize(11)
          .maxLines(1).fontColor($r('app.color.primary'))
        Text('每日').fontSize(12).fontColor($r('app.color.muted'))
      }.alignItems(HorizontalAlign.End).constraintSize({ maxWidth: '38%' })
    }.padding(14).width('100%').borderRadius(18).backgroundColor($r('app.color.card')).onClick(() => {
      this.selected = row
      this.screen = LedgerPage.Detail
    })
  }

  @Builder
  swipeActions(row: Cost) {
    Row({ space: 6 }) {
      Button('编辑').fontColor(Color.White).backgroundColor('#087669').onClick(() => {
        this.selected = row
        this.edit(false)
      })
      Button('删除').fontColor(Color.White).backgroundColor('#B93B3B').onClick(() => {
        this.selected = row
        this.askRemove()
      })
    }.padding({ left: 8 })
  }

  @Builder
  homeControls() {
    Column({ space: 10 }) {
      this.overview()
      Row({ space: 6 }) {
        Search({ value: this.query, placeholder: '物品、备注或收支' }).layoutWeight(1).height(42)
          .onEditChange((editing: boolean) => { this.searching = editing })
          .backgroundColor($r('app.color.card')).onChange((s: string) => {
            this.query = s
            this.refresh()
          })
        Button('＋ 添加').fontSize(15).fontColor(Color.White).backgroundColor('#087669').height(42)
          .onClick(() => this.edit(true))
      }.width('100%')
      Row() {
        this.tab(FILTERS[0], 0)
        this.tab(FILTERS[1], 1)
        this.tab(FILTERS[2], 2)
        Blank()
        Text(SORTS[this.sort] + ' ▾').fontSize(13).height(40).fontColor($r('app.color.muted'))
          .bindMenu(this.sortOptions())
        Button(this.asc ? '↑' : '↓').padding(0).width(32).fontSize(19).backgroundColor(Color.Transparent)
          .fontColor($r('app.color.primary')).onClick(() => {
            this.asc = !this.asc
            this.refresh()
          })
      }.width('100%')
    }.width('100%')
  }

  @Builder
  emptyList() {
    Column({ space: 12 }) {
      Image(iconFor('default')).width(56).height(56).backgroundColor('#548D85').padding(12).borderRadius(18)
      Text(this.items.length === 0 ? '还没有物品' : '没有符合条件的物品')
        .fontColor($r('app.color.ink')).fontSize(18)
      Button(this.items.length === 0 ? '导入已有账本' : '清空筛选')
        .backgroundColor($r('app.color.tint')).fontColor($r('app.color.primary')).onClick(() => {
          if (this.items.length === 0) {
            this.openData()
          } else {
            this.reset()
          }
        })
    }.width('100%').padding({ top: 40, bottom: 24 }).justifyContent(FlexAlign.Center)
  }

  @Builder
  home() {
    Stack({ alignContent: Alignment.Top }) {
      List({ space: 10, scroller: this.feed }) {
        ListItem() {
          Column() {
            this.header()
            this.homeControls()
          }.width('100%')
        }
        if (this.view.rows.length === 0) {
          ListItem() {
            this.emptyList()
          }
        } else {
          ForEach(this.view.rows, (row: Cost) => {
            ListItem() {
              this.itemCard(row)
            }.swipeAction({ end: () => { this.swipeActions(row) } })
          }, (row: Cost) => this.day + JSON.stringify(row.item))
        }
      }.width('100%').height('100%').scrollBar(BarState.Off).edgeEffect(EdgeEffect.None)
        .contentEndOffset(80)
        .onScrollIndex((first: number) => { this.pastIntro = first > 0 })
        .onDidScroll((delta: number, state: ScrollState) => {
          if (state !== ScrollState.Idle && !this.searching) {
            this.barsHidden = this.bars.scroll(delta)
          }
        })
        .onReachStart(() => this.showHomeBars())
        .onDisAppear(() => {
          this.searching = false
          this.showHomeBars()
        })
      this.compactHeader()
    }.width('100%').height('100%')
  }

  @Builder
  dataPage() {
    Scroll() {
      Column({ space: 16 }) {
        Column({ space: 14 }) {
          Text('跨端账本').fontSize(21).fontWeight(FontWeight.Bold).fontColor($r('app.color.ink'))
          Text('本机共 ' + this.items.length + ' 件物品。可通过文件在电脑和手机间转移全部记录，包含备注和每笔收支。')
            .fontColor($r('app.color.muted')).fontSize(15).lineHeight(24)
          Button('导出完整账本 · JSON').width('100%').backgroundColor('#087669').fontColor(Color.White)
            .onClick(() => this.send(false))
          Button('从文件导入').width('100%').backgroundColor($r('app.color.tint')).fontColor($r('app.color.primary'))
            .onClick(() => this.receive(false))
          Text('导入会替换本机账本。文件为明文，请妥善保管。').fontSize(13).lineHeight(20).fontColor($r('app.color.muted'))
        }.alignItems(HorizontalAlign.Start).width('100%').padding(20).backgroundColor($r('app.color.card')).borderRadius(22)
        Column({ space: 10 }) {
          Text('本机备份').fontSize(18).fontWeight(FontWeight.Bold).fontColor($r('app.color.ink'))
          Text('保留上次替换前的账本，卸载应用前请手动导出。').fontSize(14).lineHeight(21).fontColor($r('app.color.muted'))
          Button('恢复上次导入前的账本').fontColor($r('app.color.primary')).backgroundColor($r('app.color.tint'))
            .width('100%').onClick(() => this.receive(true))
        }.alignItems(HorizontalAlign.Start).width('100%').padding(20).backgroundColor($r('app.color.card')).borderRadius(22)
        Button('导出筛选结果 · CSV（' + this.view.rows.length + ' 件）').width('100%')
          .backgroundColor($r('app.color.card')).fontColor($r('app.color.primary')).onClick(() => this.send(true))
      }.width('100%').padding({ bottom: 24 })
    }.width('100%').height('100%').align(Alignment.Top)
  }

  build() {
    Stack({ alignContent: Alignment.Bottom }) {
      Column() {
        if (this.failure) {
          Text(this.failure).fontColor($r('app.color.danger')).margin(20)
          Button('重新打开').backgroundColor('#087669').onClick(() => this.start())
        } else {
          if (this.screen !== LedgerPage.Home) {
            this.header()
          }
          Column() {
            if (this.screen === LedgerPage.Home) {
              this.home()
            } else if (this.screen === LedgerPage.Settings) {
              Settings({ count: this.items.length, onData: () => this.openData(),
                onAbout: () => this.screen = LedgerPage.About })
            } else if (this.screen === LedgerPage.About) {
              AboutDayvided()
            } else if (this.screen === LedgerPage.Data) {
              this.dataPage()
            } else if (this.screen === LedgerPage.Edit) {
              Editor({ draft: $draft, original: this.original, firstEntryId: nextId(this.items, true) })
            } else if (this.selected) {
              Details({ row: this.selected, onRemove: () => this.askRemove() })
            }
          }.layoutWeight(1).width('100%')
        }
      }.width('100%').height('100%').padding({ left: 16, right: 16, bottom: this.screen === LedgerPage.Home ? 0 : 10 })
        .backgroundColor($r('app.color.paper')).enabled(!this.busy)
      if (!this.failure && (this.screen === LedgerPage.Home || this.screen === LedgerPage.Settings)) {
        this.navigation()
      }
      if (this.busy) {
        LoadingProgress().width(44).height(44).color($r('app.color.primary')).align(Alignment.Center)
          .position({ x: '50%', y: '50%' }).markAnchor({ x: 22, y: 22 })
      }
    }.width('100%').height('100%')
  }
}
