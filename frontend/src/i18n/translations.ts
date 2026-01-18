/**
 * i18n translations for Xianxia World Engine
 * Chinese-first with English fallback
 */

import { useState } from 'react'

export type Language = 'zh' | 'en'

export const translations = {
  // Common
  common: {
    app_title: { zh: '修仙模拟器', en: 'Xianxia Simulator' },
    turn: { zh: '回合', en: 'Turn' },
    realm: { zh: '境界', en: 'Realm' },
    location: { zh: '位置', en: 'Location' },
    hp: { zh: '气血', en: 'HP' },
    essence: { zh: '精气', en: 'Essence' },
    karma: { zh: '业力', en: 'Karma' },
    save: { zh: '保存', en: 'Save' },
    load: { zh: '加载', en: 'Load' },
    new_game: { zh: '重开', en: 'New Game' },
    close: { zh: '关闭', en: 'Close' },
  },

  // Landing Page
  landing: {
    title: { zh: '修仙模拟器', en: 'Xianxia Simulator' },
    subtitle: { zh: '踏上修仙之路，探索天地奥秘', en: 'Embark on the path of cultivation, explore the mysteries of heaven and earth' },
    start_game: { zh: '开始修仙', en: 'Start Cultivation' },
    load_game: { zh: '加载存档', en: 'Load Save' },
    start_new_game: { zh: '开始新游戏', en: 'Start New Game' },
    birth_info: { zh: '出生信息', en: 'Birth Information' },
    birth_date: { zh: '出生日期', en: 'Birth Date' },
    birth_time: { zh: '出生时辰', en: 'Birth Time' },
    city: { zh: '出生城市', en: 'Birth City' },
    timezone: { zh: '时区', en: 'Timezone' },
    occupation: { zh: '职业', en: 'Occupation' },
    world_seed: { zh: '世界种子', en: 'World Seed' },
    seed_desc: { zh: '相同的种子会产生相同的游戏体验', en: 'Same seed produces identical gameplay' },
    use_ip_location: { zh: '使用 IP 定位', en: 'Use IP Location' },
    or: { zh: '或', en: 'OR' },
    quick_load: { zh: '快速加载存档', en: 'Quick Load Save' },
    deterministic_engine: { zh: '确定性引擎:', en: 'Deterministic Engine:' },
    deterministic_desc: { zh: '相同的种子和选择总是产生相同的结果', en: 'Same seed and choices always produce same results' },
    event_sourcing: { zh: '事件溯源:', en: 'Event Sourcing:' },
    event_sourcing_desc: { zh: '每个操作都可以回放和验证', en: 'Every action can be replayed and verified' },
    disclaimer: { zh: '提示：本游戏为娱乐与叙事体验，不构成现实建议。', en: 'Note: This game is for entertainment and narrative purposes only, not real advice.' },
  },

  // Game Page
  game: {
    current_situation: { zh: '当前情况', en: 'Current Situation' },
    you_are_at: { zh: '你位于', en: 'You are at' },
    current_realm_is: { zh: '当前境界', en: 'Current realm' },
    state_hash: { zh: '状态哈希', en: 'StateHash' },
    select_action: { zh: '选择行动', en: 'Select Action' },
    explore_forest: { zh: '探索森林', en: 'Explore Forest' },
    explore_forest_desc: { zh: '前往森林区域寻找机缘', en: 'Go to the forest area to seek opportunities' },
    explore: { zh: '探索', en: 'Explore' },
    climb_mountain: { zh: '攀登仙山', en: 'Climb Mountain' },
    climb_mountain_desc: { zh: '前往山区寻找灵脉', en: 'Go to the mountains to find spiritual veins' },
    cultivation: { zh: '修为', en: 'Cultivation' },
    gather_herbs: { zh: '采集草药', en: 'Gather Herbs' },
    gather_herbs_desc: { zh: '在野外采集珍贵草药', en: 'Gather precious herbs in the wild' },
    herbs: { zh: '草药', en: 'Herbs' },
    meditate: { zh: '打坐修炼', en: 'Meditate' },
    meditate_desc: { zh: '原地打坐恢复精气', en: 'Meditate in place to restore essence' },
    rest: { zh: '打坐修炼', en: 'Meditate & Rest' },
    restore_essence: { zh: '精气', en: 'Essence' },
    turn_result: { zh: '回合结果', en: 'Turn Result' },
    stat_changes: { zh: '属性变化', en: 'Stat Changes' },
    recent_events: { zh: '最近事件', en: 'Recent Events' },
    events_count: { zh: '最近', en: 'Last' },
    status_panel: { zh: '状态面板', en: 'Status Panel' },
    life: { zh: '生命', en: 'Life' },
    inventory_empty: { zh: '空空如也', en: 'Empty' },
    backpack: { zh: '背包', en: 'Inventory' },
    show_log: { zh: '显示事件日志', en: 'Show Event Log' },
    hide_log: { zh: '隐藏事件日志', en: 'Hide Event Log' },
    gather_spirit_herbs: { zh: '采集灵药', en: 'Gather Spirit Herbs' },
    gather_herbs_desc2: { zh: '在当前区域采集灵草', en: 'Gather spirit herbs in current area' },
    end_turn: { zh: '结束回合', en: 'End Turn' },
    end_turn_desc: { zh: '推进时间，进入下一回合', en: 'Advance time, enter next turn' },
    explore_plus: { zh: '探索 +1', en: 'Explore +1' },
    cultivation_plus: { zh: '修为 +2', en: 'Cultivation +2' },
    herbs_plus: { zh: '草药 +1', en: 'Herbs +1' },
    essence_plus: { zh: '精气 +10', en: 'Essence +10' },
  },

  // Ending Page
  ending: {
    game_over: { zh: '游戏结束', en: 'Game Over' },
    final_realm: { zh: '最终境界', en: 'Final Realm' },
    turns_played: { zh: '游玩回合', en: 'Turns Played' },
    play_again: { zh: '再玩一次', en: 'Play Again' },
  },

  // Karma Types
  karma: {
    kindness: { zh: '善业', en: 'Kindness' },
    anger: { zh: '怒业', en: 'Anger' },
    greed: { zh: '贪业', en: 'Greed' },
    ignorance: { zh: '痴业', en: 'Ignorance' },
    jealousy: { zh: '嫉业', en: 'Jealousy' },
    pride: { zh: '慢业', en: 'Pride' },
    virtue: { zh: '功德', en: 'Virtue' },
  },

  // Locations
  locations: {
    origin: { zh: '起点', en: 'Origin' },
    village: { zh: '村庄', en: 'Village' },
    town: { zh: '城镇', en: 'Town' },
    city: { zh: '城市', en: 'City' },
    forest: { zh: '森林', en: 'Forest' },
    mountain: { zh: '仙山', en: 'Mountain' },
    river: { zh: '灵河', en: 'River' },
    cave: { zh: '洞府', en: 'Cave' },
    sect: { zh: '宗门', en: 'Sect' },
    market: { zh: '集市', en: 'Market' },
    temple: { zh: '道观', en: 'Temple' },
  },

  // Realms
  realms: {
    mortal: { zh: '凡人', en: 'Mortal' },
    outer_disciple: { zh: '外门弟子', en: 'Outer Disciple' },
    inner_disciple: { zh: '内门弟子', en: 'Inner Disciple' },
    core_disciple: { zh: '核心弟子', en: 'Core Disciple' },
    elder: { zh: '长老', en: 'Elder' },
    zhuji: { zh: '筑基', en: 'Foundation Establishment' },
    jindan: { zh: '金丹', en: 'Golden Core' },
    yuanying: { zh: '元婴', en: 'Nascent Soul' },
    huashen: { zh: '化神', en: 'Soul Formation' },
    dujie: { zh: '渡劫', en: 'Tribulation' },
    dacheng: { zh: '大乘', en: 'Mahayana' },
    feisheng: { zh: '飞升', en: 'Ascension' },
  },

  // Items
  items: {
    potion: { zh: '丹药', en: 'Potion' },
    herb: { zh: '草药', en: 'Herb' },
    spirit_stone: { zh: '灵石', en: 'Spirit Stone' },
    pill: { zh: '丹药', en: 'Pill' },
    talisman: { zh: '符箓', en: 'Talisman' },
    sword: { zh: '飞剑', en: 'Flying Sword' },
    manual: { zh: '功法', en: 'Cultivation Manual' },
  },

  // API Errors
  api: {
    error: { zh: 'API 错误', en: 'API Error' },
    backend_not_running: { zh: '后端服务未运行', en: 'Backend service not running' },
    failed_to_step: { zh: '行动执行失败', en: 'Failed to execute action' },
    failed_to_save: { zh: '保存失败', en: 'Failed to save' },
    failed_to_load: { zh: '加载失败', en: 'Failed to load' },
    failed_to_verify: { zh: '回放校验失败', en: 'Failed to verify replay' },
  },
} as const

export type TranslationKey = keyof typeof translations

// Get translation for a key path
export function t(key: string, lang: Language = 'zh'): string {
  const keys = key.split('.')
  let value: any = translations

  for (const k of keys) {
    value = value?.[k]
  }

  if (value && typeof value === 'object' && lang in value) {
    return value[lang]
  }

  // Fallback to key if not found
  return key
}

// Get language from localStorage or default to 'zh'
export function getLanguage(): Language {
  if (typeof window === 'undefined') return 'zh'
  const stored = localStorage.getItem('lang')
  return (stored === 'en' || stored === 'zh') ? stored : 'zh'
}

// Set language in localStorage
export function setLanguage(lang: Language): void {
  if (typeof window !== 'undefined') {
    localStorage.setItem('lang', lang)
  }
}

// React hook for translations
export function useTranslation() {
  const [lang, setLangState] = useState<Language>(getLanguage())

  const changeLanguage = (newLang: Language) => {
    setLanguage(newLang)
    setLangState(newLang)
  }

  return {
    lang,
    t: (key: string) => t(key, lang),
    changeLanguage,
  }
}

// Display name mappings for game entities
export function getDisplayName(type: 'location' | 'realm' | 'karma' | 'item', key: string, lang: Language = 'zh'): string {
  const keyMap: Record<string, Record<string, { zh: string; en: string }>> = {
    location: { ...translations.locations },
    realm: { ...translations.realms },
    karma: { ...translations.karma },
    item: { ...translations.items },
  }

  const typeMap = keyMap[type] || {}
  const entry = typeMap[key]

  if (entry && typeof entry === 'object' && 'zh' in entry && 'en' in entry) {
    return entry[lang]
  }

  // Fallback: try to capitalize the key
  return key.split('_').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ')
}

// Helper to get karma display name
export function getKarmaName(karmaType: string, lang: Language = 'zh'): string {
  return getDisplayName('karma', karmaType, lang)
}

// Helper to get location display name
export function getLocationName(location: string, lang: Language = 'zh'): string {
  return getDisplayName('location', location, lang)
}

// Helper to get realm display name
export function getRealmName(realm: string, lang: Language = 'zh'): string {
  return getDisplayName('realm', realm, lang)
}

// Helper to get item display name
export function getItemName(item: string, lang: Language = 'zh'): string {
  return getDisplayName('item', item, lang)
}
