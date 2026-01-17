import { useState } from 'react'
import type { Language } from '../i18n/translations'

interface LandingPageProps {
  onNewGame: (seed?: number) => void
  onLoadGame: (slot: string) => void
  lang: Language
  t: (key: string) => string
  changeLanguage: (lang: Language) => void
}

function LandingPage({ onNewGame, onLoadGame, lang, t, changeLanguage }: LandingPageProps) {
  const [seed, setSeed] = useState<number>(12345)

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
      <div className="fade-in" style={{ textAlign: 'center', marginBottom: '48px' }}>
        <h1 style={{
          fontSize: '3rem',
          marginBottom: '16px',
          background: 'linear-gradient(135deg, #c9a227, #8b5cf6)',
          WebkitBackgroundClip: 'text',
          WebkitTextFillColor: 'transparent',
          backgroundClip: 'text',
        }}>
          {t('common.app_title')}
        </h1>
        <p style={{ fontSize: '1.2rem', color: '#a0a0a0' }}>
          Xianxia World Engine - Phase 1.5 Demo
        </p>
        <p className="text-small text-muted" style={{ marginTop: '16px' }}>
          {lang === 'zh' ? '现实身份 → 人生磨难 → 轮回 → 平行修仙' : 'Mortal Life → Trials → Reincarnation → Cultivation'}
        </p>
      </div>

      {/* Main Card */}
      <div className="card fade-in" style={{ maxWidth: '500px', width: '100%' }}>
        <h2 style={{ marginBottom: '24px', textAlign: 'center' }}>
          {lang === 'zh' ? '开始新游戏' : 'Start New Game'}
        </h2>

        {/* Seed Input */}
        <div style={{ marginBottom: '24px' }}>
          <label style={{ display: 'block', marginBottom: '8px', color: '#a0a0a0' }}>
            {lang === 'zh' ? '世界种子' : 'World Seed'}
          </label>
          <input
            type="number"
            value={seed}
            onChange={(e) => setSeed(parseInt(e.target.value) || 12345)}
            style={{ fontSize: '1rem' }}
          />
          <p className="text-small text-muted" style={{ marginTop: '8px' }}>
            {lang === 'zh' ? '相同的种子会产生相同的游戏体验' : 'Same seed produces identical gameplay'}
          </p>
        </div>

        {/* New Game Button */}
        <button
          className="btn btn-primary w-full"
          onClick={() => onNewGame(seed)}
          style={{ padding: '16px', fontSize: '1.1rem', marginBottom: '16px' }}
        >
          {t('landing.start_game')}
        </button>

        {/* Divider */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          margin: '24px 0',
          color: '#606060',
        }}>
          <div style={{ flex: 1, height: '1px', background: '#2a2a2a' }} />
          <span style={{ padding: '0 16px', fontSize: '0.9rem' }}>{lang === 'zh' ? '或' : 'OR'}</span>
          <div style={{ flex: 1, height: '1px', background: '#2a2a2a' }} />
        </div>

        {/* Quick Load Buttons */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
          <p className="text-small text-muted text-center">
            {lang === 'zh' ? '快速加载存档' : 'Quick Load Save'}
          </p>
          <div style={{ display: 'flex', gap: '8px' }}>
            <button
              className="btn w-full"
              onClick={() => onLoadGame('save_1')}
            >
              {lang === 'zh' ? '存档 1' : 'Save 1'}
            </button>
            <button
              className="btn w-full"
              onClick={() => onLoadGame('save_2')}
            >
              {lang === 'zh' ? '存档 2' : 'Save 2'}
            </button>
            <button
              className="btn w-full"
              onClick={() => onLoadGame('save_3')}
            >
              {lang === 'zh' ? '存档 3' : 'Save 3'}
            </button>
          </div>
        </div>
      </div>

      {/* Info */}
      <div className="text-small text-muted text-center" style={{ marginTop: '32px', maxWidth: '500px' }}>
        <p style={{ marginBottom: '8px' }}>
          <strong style={{ color: '#e0e0e0' }}>
            {lang === 'zh' ? '确定性引擎:' : 'Deterministic Engine:'}
          </strong> {lang === 'zh' ? '相同的种子和选择总是产生相同的结果' : 'Same seed and choices always produce same results'}
        </p>
        <p>
          <strong style={{ color: '#e0e0e0' }}>
            {lang === 'zh' ? '事件溯源:' : 'Event Sourcing:'}
          </strong> {lang === 'zh' ? '每个操作都可以回放和验证' : 'Every action can be replayed and verified'}
        </p>
      </div>
    </div>
  )
}

export default LandingPage
