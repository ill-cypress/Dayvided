import { bundleManager, common } from '@kit.AbilityKit'
import { Appearance, readAppearance, saveAppearance } from '../data/Appearance'

const PROJECT: string = 'https://github.com/ill-cypress/Dayvided'

@Component
export struct Settings {
  count: number = 0
  onData: () => void = () => {}
  onAbout: () => void = () => {}
  @State private mode: Appearance = Appearance.System
  @State private saving: boolean = false

  aboutToAppear(): void {
    this.mode = readAppearance(this.getUIContext().getHostContext() as common.UIAbilityContext)
  }

  private async change(mode: Appearance): Promise<void> {
    if (this.saving || mode === this.mode) {
      return
    }
    this.saving = true
    try {
      await saveAppearance(this.getUIContext().getHostContext() as common.UIAbilityContext, mode)
      this.mode = mode
    } catch {
      this.getUIContext().getPromptAction().showToast({ message: '外观设置保存失败，请重试' })
    } finally {
      this.saving = false
    }
  }

  private feedback(): void {
    this.getUIContext().showAlertDialog({
      title: '问题反馈',
      message: '将打开 GitHub Issues。反馈内容公开可见，请勿上传账本、签名文件或包含个人信息的截图。',
      primaryButton: { value: '取消', action: () => {} },
      secondaryButton: { value: '前往反馈', action: () => {
        openProject(this.getUIContext(), PROJECT + '/issues/new')
      } }
    })
  }

  @Builder
  choice(mode: Appearance, name: string, image: Resource) {
    Column({ space: 9 }) {
      Image(image).size({ width: 24, height: 24 })
        .opacity(this.mode === mode ? 1 : 0.72)
      Text(name).fontSize(14).fontWeight(this.mode === mode ? FontWeight.Bold : FontWeight.Regular)
        .fontColor(this.mode === mode ? $r('app.color.primary') : $r('app.color.ink'))
    }.height(78).layoutWeight(1).borderRadius(16)
      .backgroundColor(this.mode === mode ? $r('app.color.tint') : $r('app.color.paper'))
      .border({ width: 1.5, color: this.mode === mode ? $r('app.color.primary') : Color.Transparent })
      .justifyContent(FlexAlign.Center).accessibilityGroup(true)
      .accessibilityText(name + (this.mode === mode ? '，已选中' : ''))
      .onClick(() => this.change(mode))
  }

  @Builder
  option(icon: Resource, title: string, value: string, action: () => void) {
    Row({ space: 12 }) {
      Image(icon).size({ width: 36, height: 36 }).padding(8).borderRadius(12)
        .backgroundColor($r('app.color.tint'))
      Text(title).fontSize(16).fontColor($r('app.color.ink')).layoutWeight(1)
      Text(value).fontSize(13).fontColor($r('app.color.muted'))
      Text('›').fontSize(23).fontColor($r('app.color.muted'))
    }.width('100%').padding({ top: 14, bottom: 14 }).accessibilityGroup(true).onClick(action)
  }

  build() {
    Scroll() {
      Column({ space: 16 }) {
        Column({ space: 16 }) {
          Text('外观').fontSize(18).fontWeight(FontWeight.Bold).fontColor($r('app.color.ink'))
          Row({ space: 8 }) {
            this.choice(Appearance.System, '跟随系统', $r('app.media.ui_auto'))
            this.choice(Appearance.Light, '浅色', $r('app.media.ui_light'))
            this.choice(Appearance.Dark, '深色', $r('app.media.ui_dark'))
          }.width('100%').enabled(!this.saving)
        }.alignItems(HorizontalAlign.Start).width('100%').padding(18)
          .backgroundColor($r('app.color.card')).borderRadius(22)
        Column() {
          this.option($r('app.media.ui_book'), '数据管理', this.count + ' 件物品', this.onData)
          Divider().color($r('app.color.line'))
          this.option($r('app.media.ui_feedback'), '问题反馈', 'GitHub', () => this.feedback())
          Divider().color($r('app.color.line'))
          this.option($r('app.media.ui_info'), '关于物有时', '', this.onAbout)
        }.width('100%').padding({ left: 18, right: 18 }).backgroundColor($r('app.color.card')).borderRadius(22)
      }.width('100%').padding({ bottom: 80 })
    }.align(Alignment.Top).width('100%').height('100%')
  }
}

async function openProject(ui: UIContext, url: string): Promise<void> {
  try {
    const context = ui.getHostContext() as common.UIAbilityContext
    await context.openLink(url, { appLinkingOnly: false })
  } catch {
    ui.showAlertDialog({ title: '请在浏览器中打开', message: url, confirm: { value: '知道了', action: () => {} } })
  }
}

@Component
export struct AboutDayvided {
  private version(): string {
    try {
      return bundleManager.getBundleInfoForSelfSync(bundleManager.BundleFlag.GET_BUNDLE_INFO_DEFAULT).versionName
    } catch {
      return ''
    }
  }

  build() {
    Scroll() {
      Column({ space: 14 }) {
        Image($r('app.media.app_icon')).size({ width: 82, height: 82 }).borderRadius(22)
        Text('物有时 · Dayvided').fontSize(23).fontWeight(FontWeight.Bold).fontColor($r('app.color.ink'))
        Text('版本 ' + this.version()).fontSize(14).fontColor($r('app.color.muted'))
        Text('记录购买、维修与转卖，看看每件物品每天花了多少钱。账本保存在本机，换机前请先导出。')
          .fontSize(15).lineHeight(24).fontColor($r('app.color.ink')).padding(18)
          .backgroundColor($r('app.color.card')).borderRadius(18).width('100%')
        Button('查看开源项目').backgroundColor($r('app.color.tint')).fontColor($r('app.color.primary'))
          .onClick(() => openProject(this.getUIContext(), PROJECT))
        Text(PROJECT).fontSize(13).fontColor($r('app.color.primary')).copyOption(CopyOptions.LocalDevice)
        Text('© 2026 ill-cypress 和贡献者 · GPL-3.0-only').fontSize(13).fontColor($r('app.color.muted'))
      }.width('100%').padding({ top: 26, bottom: 24 })
    }.align(Alignment.Top).width('100%').height('100%')
  }
}
