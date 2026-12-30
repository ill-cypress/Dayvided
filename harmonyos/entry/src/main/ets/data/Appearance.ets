import { common, ConfigurationConstant } from '@kit.AbilityKit'
import { preferences } from '@kit.ArkData'

export enum Appearance {
  System,
  Light,
  Dark
}

function store(context: common.UIAbilityContext): preferences.Preferences {
  return preferences.getPreferencesSync(context, { name: 'dayvided_settings' })
}

export function readAppearance(context: common.UIAbilityContext): Appearance {
  try {
    const value = store(context).getSync('appearance', Appearance.System)
    if (value === Appearance.Light || value === Appearance.Dark) {
      return value as Appearance
    }
  } catch {
    // Keep the ledger available if the preferences file cannot be read.
  }
  return Appearance.System
}

export function applyAppearance(context: common.UIAbilityContext, mode: Appearance): void {
  const color = mode === Appearance.System ? ConfigurationConstant.ColorMode.COLOR_MODE_NOT_SET :
    (mode === Appearance.Dark ? ConfigurationConstant.ColorMode.COLOR_MODE_DARK :
      ConfigurationConstant.ColorMode.COLOR_MODE_LIGHT)
  context.getApplicationContext().setColorMode(color)
}

export async function saveAppearance(context: common.UIAbilityContext, mode: Appearance): Promise<void> {
  const prefs = store(context)
  const previous = readAppearance(context)
  try {
    prefs.putSync('appearance', mode)
    await prefs.flush()
    applyAppearance(context, mode)
  } catch (error) {
    prefs.putSync('appearance', previous)
    await prefs.flush()
    throw error as Error
  }
}
