import { useState } from 'react'
import type { Language } from '../i18n/translations'

interface LandingPageProps {
  onNewGame: (params?: { seed?: number; birth_datetime?: string; city?: string; timezone?: string; occupation?: string }) => void
  onLoadGame: (slot: string) => void
  lang: Language
  t: (key: string) => string
  changeLanguage: (lang: Language) => void
}

// Chinese hours (Shi Chen)
const CHINESE_HOURS = [
  { value: '0', label: '子时 (23:00-01:00)' },
  { value: '1', label: '丑时 (01:00-03:00)' },
  { value: '2', label: '寅时 (03:00-05:00)' },
  { value: '3', label: '卯时 (05:00-07:00)' },
  { value: '4', label: '辰时 (07:00-09:00)' },
  { value: '5', label: '巳时 (09:00-11:00)' },
  { value: '6', label: '午时 (11:00-13:00)' },
  { value: '7', label: '未时 (13:00-15:00)' },
  { value: '8', label: '申时 (15:00-17:00)' },
  { value: '9', label: '酉时 (17:00-19:00)' },
  { value: '10', label: '戌时 (19:00-21:00)' },
  { value: '11', label: '亥时 (21:00-23:00)' },
]

// Common cities for quick selection
const MAJOR_CITIES = [
  { name: '北京', timezone: 'Asia/Shanghai' },
  { name: '上海', timezone: 'Asia/Shanghai' },
  { name: '广州', timezone: 'Asia/Shanghai' },
  { name: '深圳', timezone: 'Asia/Shanghai' },
  { name: '成都', timezone: 'Asia/Shanghai' },
  { name: '杭州', timezone: 'Asia/Shanghai' },
  { name: 'New York', timezone: 'America/New_York' },
  { name: 'London', timezone: 'Europe/London' },
  { name: 'Tokyo', timezone: 'Asia/Tokyo' },
  { name: 'Sydney', timezone: 'Australia/Sydney' },
]

// Common occupations
const OCCUPATIONS = [
  { zh: '学生', en: 'Student' },
  { zh: '程序员', en: 'Programmer' },
  { zh: '工程师', en: 'Engineer' },
  { zh: '设计师', en: 'Designer' },
  { zh: '教师', en: 'Teacher' },
  { zh: '医生', en: 'Doctor' },
  { zh: '商人', en: 'Business' },
  { zh: '自由职业', en: 'Freelancer' },
  { zh: '其他', en: 'Other' },
]

function LandingPage({ onNewGame, onLoadGame, lang, t, changeLanguage }: LandingPageProps) {
  const [seed, setSeed] = useState<number>(12345)
  const [birthDate, setBirthDate] = useState<string>('1990-01-01')
  const [birthHour, setBirthHour] = useState<string>('6') // Default to noon (午时)
  const [city, setCity] = useState<string>('Beijing')
  const [timezone, setTimezone] = useState<string>('Asia/Shanghai')
  const [occupation, setOccupation] = useState<string>('')

  const handleNewGame = () => {
    // Combine date and hour into ISO datetime
    const birthDateTime = `${birthDate}T${String(parseInt(birthHour) * 2).padStart(2, '0')}:00:00`

    onNewGame({
      seed,
      birth_datetime: birthDateTime,
      city,
      timezone,
      occupation: occupation || (lang === 'zh' ? '自由职业' : 'Freelancer'),
    })
  }

  const handleCitySelect = (cityName: string, tz: string) => {
    setCity(cityName)
    setTimezone(tz)
  }

  return (
    <div style={{
      minHeight: '100vh',
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '24px',
      background: 'linear-gradient(180deg, #0a0a0a 0%, #1a0f0a 100%)',
    }}>
      {/* Language Toggle */}
      <div style={{ position: 'absolute', top: '24px', right: '24px' }}>
        <button
          onClick={() => changeLanguage(lang === 'zh' ? 'en' : 'zh')}
          style={{
            padding: '8px 16px',
            background: 'rgba(201, 162, 39, 0.1)',
            border: '1px solid #c9a227',
            borderRadius: '4px',
            color: '#c9a227',
            cursor: 'pointer',
            fontSize: '0.9rem',
          }}
        >
          {lang === 'zh' ? 'English' : '中文'}
        </button>
      </div>

      {/* Title */}
      <div className="fade-in" style={{ textAlign: 'center', marginBottom: '32px' }}>
        <h1 style={{
          fontSize: '2.5rem',
          marginBottom: '16px',
          background: 'linear-gradient(135deg, #c9a227, #8b5cf6)',
          WebkitBackgroundClip: 'text',
          WebkitTextFillColor: 'transparent',
          backgroundClip: 'text',
        }}>
          {t('common.app_title')}
        </h1>
        <p style={{ fontSize: '1rem', color: '#a0a0a0' }}>
          {lang === 'zh' ? '命盘模拟器 - 暗色桌面版' : 'Fate Plate Simulator - Desktop Edition'}
        </p>
      </div>

      {/* Main Card */}
      <div className="card fade-in" style={{ maxWidth: '600px', width: '100%', maxHeight: '70vh', overflowY: 'auto' }}>
        <h2 style={{ marginBottom: '24px', textAlign: 'center', color: '#c9a227' }}>
          {t('landing.start_new_game')}
        </h2>

        {/* Birth Info Section */}
        <div style={{ marginBottom: '24px', padding: '16px', background: 'rgba(201, 162, 39, 0.05)', borderRadius: '8px', border: '1px solid rgba(201, 162, 39, 0.2)' }}>
          <h3 style={{ marginBottom: '16px', fontSize: '1rem', color: '#c9a227' }}>
            {t('landing.birth_info')}
          </h3>

          {/* Birth Date */}
          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', marginBottom: '6px', color: '#a0a0a0', fontSize: '0.9rem' }}>
              {t('landing.birth_date')}
            </label>
            <input
              type="date"
              value={birthDate}
              onChange={(e) => setBirthDate(e.target.value)}
              style={{ width: '100%', fontSize: '0.95rem' }}
            />
          </div>

          {/* Birth Time (Shi Chen) */}
          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', marginBottom: '6px', color: '#a0a0a0', fontSize: '0.9rem' }}>
              {t('landing.birth_time')}
            </label>
            <select
              value={birthHour}
              onChange={(e) => setBirthHour(e.target.value)}
              style={{ width: '100%', fontSize: '0.95rem' }}
            >
              {CHINESE_HOURS.map((hour) => (
                <option key={hour.value} value={hour.value}>
                  {hour.label}
                </option>
              ))}
            </select>
          </div>

          {/* City Selection */}
          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', marginBottom: '6px', color: '#a0a0a0', fontSize: '0.9rem' }}>
              {t('landing.city')}
            </label>
            <div style={{ display: 'flex', gap: '8px', marginBottom: '8px' }}>
              <input
                type="text"
                value={city}
                onChange={(e) => setCity(e.target.value)}
                placeholder={lang === 'zh' ? '输入城市名称' : 'Enter city name'}
                style={{ flex: 1, fontSize: '0.95rem' }}
              />
            </div>
            {/* Quick city buttons */}
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
              {MAJOR_CITIES.slice(0, 6).map((c) => (
                <button
                  key={c.name}
                  onClick={() => handleCitySelect(c.name, c.timezone)}
                  style={{
                    padding: '4px 10px',
                    fontSize: '0.8rem',
                    background: city === c.name ? 'rgba(201, 162, 39, 0.3)' : 'rgba(255, 255, 255, 0.05)',
                    border: '1px solid #333',
                    borderRadius: '4px',
                    color: '#ccc',
                    cursor: 'pointer',
                  }}
                >
                  {c.name}
                </button>
              ))}
            </div>
          </div>

          {/* Timezone (auto-filled from city) */}
          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', marginBottom: '6px', color: '#a0a0a0', fontSize: '0.9rem' }}>
              {t('landing.timezone')}
            </label>
            <input
              type="text"
              value={timezone}
              onChange={(e) => setTimezone(e.target.value)}
              placeholder="Asia/Shanghai"
              style={{ width: '100%', fontSize: '0.95rem' }}
            />
          </div>

          {/* Occupation */}
          <div style={{ marginBottom: '8px' }}>
            <label style={{ display: 'block', marginBottom: '6px', color: '#a0a0a0', fontSize: '0.9rem' }}>
              {t('landing.occupation')}
            </label>
            <select
              value={occupation}
              onChange={(e) => setOccupation(e.target.value)}
              style={{ width: '100%', fontSize: '0.95rem' }}
            >
              <option value="">{lang === 'zh' ? '请选择职业' : 'Select occupation'}</option>
              {OCCUPATIONS.map((occ) => (
                <option key={occ.zh} value={occ.zh}>
                  {occ[lang]}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Seed Input (Advanced) */}
        <div style={{ marginBottom: '20px', padding: '12px', background: 'rgba(0, 0, 0, 0.3)', borderRadius: '8px' }}>
          <details>
            <summary style={{ cursor: 'pointer', color: '#888', fontSize: '0.9rem', marginBottom: '12px' }}>
              {lang === 'zh' ? '高级设置（可选）' : 'Advanced Settings (Optional)'}
            </summary>
            <div>
              <label style={{ display: 'block', marginBottom: '6px', color: '#a0a0a0', fontSize: '0.85rem' }}>
                {t('landing.world_seed')}
              </label>
              <input
                type="number"
                value={seed}
                onChange={(e) => setSeed(parseInt(e.target.value) || 12345)}
                style={{ fontSize: '0.9rem' }}
              />
              <p className="text-small text-muted" style={{ marginTop: '6px', fontSize: '0.75rem' }}>
                {t('landing.seed_desc')}
              </p>
            </div>
          </details>
        </div>

        {/* Disclaimer */}
        <div style={{ marginBottom: '16px', padding: '10px', background: 'rgba(139, 92, 246, 0.1)', borderRadius: '4px', border: '1px solid rgba(139, 92, 246, 0.3)' }}>
          <p className="text-small text-muted" style={{ margin: 0, fontSize: '0.8rem', color: '#a080ff' }}>
            {t('landing.disclaimer')}
          </p>
        </div>

        {/* New Game Button */}
        <button
          className="btn btn-primary w-full"
          onClick={handleNewGame}
          style={{ padding: '14px', fontSize: '1rem', marginBottom: '16px' }}
        >
          {t('landing.start_game')}
        </button>

        {/* Divider */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          margin: '20px 0',
          color: '#606060',
        }}>
          <div style={{ flex: 1, height: '1px', background: '#2a2a2a' }} />
          <span style={{ padding: '0 12px', fontSize: '0.85rem' }}>{t('landing.or')}</span>
          <div style={{ flex: 1, height: '1px', background: '#2a2a2a' }} />
        </div>

        {/* Quick Load Buttons */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
          <p className="text-small text-muted text-center" style={{ fontSize: '0.85rem' }}>
            {t('landing.quick_load')}
          </p>
          <div style={{ display: 'flex', gap: '8px' }}>
            <button
              className="btn w-full"
              onClick={() => onLoadGame('save_1')}
              style={{ fontSize: '0.9rem' }}
            >
              Save 1
            </button>
            <button
              className="btn w-full"
              onClick={() => onLoadGame('save_2')}
              style={{ fontSize: '0.9rem' }}
            >
              Save 2
            </button>
            <button
              className="btn w-full"
              onClick={() => onLoadGame('save_3')}
              style={{ fontSize: '0.9rem' }}
            >
              Save 3
            </button>
          </div>
        </div>
      </div>

      {/* Info */}
      <div className="text-small text-muted text-center" style={{ marginTop: '24px', maxWidth: '500px', fontSize: '0.8rem' }}>
        <p style={{ marginBottom: '6px' }}>
          <strong style={{ color: '#e0e0e0' }}>{t('landing.deterministic_engine')}</strong>
          {' '}{t('landing.deterministic_desc')}
        </p>
        <p>
          <strong style={{ color: '#e0e0e0' }}>{t('landing.event_sourcing')}</strong>
          {' '}{t('landing.event_sourcing_desc')}
        </p>
      </div>
    </div>
  )
}

export default LandingPage
