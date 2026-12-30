import { UIAbility } from '@kit.AbilityKit'
import { applyAppearance, readAppearance } from '../data/Appearance'
import { window } from '@kit.ArkUI'
import { hilog } from '@kit.PerformanceAnalysisKit'

export default class EntryAbility extends UIAbility {
  onCreate(): void {
    try {
      applyAppearance(this.context, readAppearance(this.context))
    } catch {
      hilog.warn(0x0000, 'Dayvided', '启动时无法应用外观设置')
    }
  }

  onWindowStageCreate(stage: window.WindowStage): void {
    stage.loadContent('pages/Index', (error) => {
      if (error.code) {
        hilog.error(0x0000, 'Dayvided', '页面加载失败 %{public}d', error.code)
      }
    })
  }
}
