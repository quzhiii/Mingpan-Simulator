import type { GameState } from '../api/client'
import type { Language } from '../i18n/translations'

interface EndingPageProps {
  state: GameState
  stateHash: string
  onNewGame: () => void
  lang: Language
  t: (key: string) => string
}

function EndingPage({ state, stateHash, onNewGame, lang, t }: EndingPageProps) {
  const player = state.player

  // Determine ending based on stats
  const getEnding = () => {
    if (player.hp <= 0) {
      return {
        title: lang === 'zh' ? '道消身殒' : 'Perished',
        subtitle: lang === 'zh' ? 'Your cultivation journey has ended' : '修仙途中不幸陨落',
        description: lang === 'zh'
          ? '你在修仙途中不幸陨落，但因果循环，或许来世还能再续前缘。'
          : 'You perished on your cultivation journey, but the cycle of karma continues...',
        color: '#ef4444',
      }
    }
    if (player.realm === 'immortal') {
      return {
        title: lang === 'zh' ? '飞升成仙' : 'Ascension',
        subtitle: lang === 'zh' ? 'Ascension achieved!' : '终成正果',
        description: lang === 'zh'
          ? '你历经磨难，终成正果，飞升仙界，得享长生。'
          : 'After countless trials, you have achieved ascension and eternal life.',
        color: '#22c55e',
      }
    }
    return {
      title: lang === 'zh' ? '凡尘一梦' : 'A Mortal Dream',
      subtitle: lang === 'zh' ? 'A mortal journey concludes' : '凡尘旅途暂告一段落',
      description: lang === 'zh'
        ? '你的修仙之路暂告一段落。虽然未成正果，但这一世的经历已是宝贵的财富。'
        : 'Your cultivation journey has paused. Though you did not achieve immortality, this life\'s experiences are a precious treasure.',
      color: '#c9a227',
    }
  }

  const ending = getEnding()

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
      {/* Ending Card */}
      <div className="card fade-in" style={{
        maxWidth: '600px',
        width: '100%',
        textAlign: 'center',
        padding: '48px',
      }}>
        {/* Stamp/Seal Effect */}
        <div style={{
          width: '120px',
          height: '120px',
          margin: '0 auto 24px',
          border: `4px solid ${ending.color}`,
          borderRadius: '50%',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          fontSize: '2rem',
          fontWeight: 'bold',
          color: ending.color,
          boxShadow: `0 0 30px ${ending.color}40`,
        }}>
          {lang === 'zh' ? '終' : 'END'}
        </div>

        <h1 style={{
          fontSize: '2.5rem',
          marginBottom: '8px',
          color: ending.color,
        }}>
          {ending.title}
        </h1>

        <p style={{
          fontSize: '1.1rem',
          color: '#a0a0a0',
          marginBottom: '24px',
          fontStyle: 'italic',
        }}>
          {ending.subtitle}
        </p>

        <p style={{ marginBottom: '32px', lineHeight: '1.8' }}>
          {ending.description}
        </p>

        {/* Stats Summary */}
        <div style={{
          padding: '16px',
          background: '#1a1a1a',
          borderRadius: '8px',
          marginBottom: '32px',
          textAlign: 'left',
        }}>
          <h3 style={{ marginBottom: '12px', fontSize: '1rem' }}>
            {lang === 'zh' ? '本世成就' : 'This Life\'s Achievements'}
          </h3>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', fontSize: '0.9rem' }}>
            <span className="text-muted">{t('common.realm')}:</span>
            <span>{player.realm}</span>
            <span className="text-muted">{t('common.turn')}:</span>
            <span>{state.turn_count}</span>
            <span className="text-muted">{t('common.location')}:</span>
            <span>{player.location}</span>
            <span className="text-muted">Seed:</span>
            <span>{state.world_seed}</span>
          </div>
        </div>

        {/* StateHash */}
        <p className="text-small text-muted" style={{ marginBottom: '24px' }}>
          StateHash: {stateHash}
        </p>

        {/* New Game Button */}
        <button
          className="btn btn-primary"
          onClick={onNewGame}
          style={{ padding: '16px 32px', fontSize: '1.1rem' }}
        >
          {lang === 'zh' ? '开启新轮回' : 'Start New Life'}
        </button>
      </div>
    </div>
  )
}

export default EndingPage
