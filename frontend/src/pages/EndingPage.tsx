import type { GameState } from '../api/client'

interface EndingPageProps {
  state: GameState
  stateHash: string
  onNewGame: () => void
}

function EndingPage({ state, stateHash, onNewGame }: EndingPageProps) {
  const player = state.player

  // Determine ending based on stats
  const getEnding = () => {
    if (player.hp <= 0) {
      return {
        title: '道消身殒',
        subtitle: 'Your cultivation journey has ended',
        description: '你在修仙途中不幸陨落，但因果循环，或许来世还能再续前缘。',
        color: '#ef4444',
      }
    }
    if (player.realm === 'immortal') {
      return {
        title: '飞升成仙',
        subtitle: 'Ascension achieved!',
        description: '你历经磨难，终成正果，飞升仙界，得享长生。',
        color: '#22c55e',
      }
    }
    return {
      title: '凡尘一梦',
      subtitle: 'A mortal journey concludes',
      description: '你的修仙之路暂告一段落。虽然未成正果，但这一世的经历已是宝贵的财富。',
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
          終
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
          <h3 style={{ marginBottom: '12px', fontSize: '1rem' }}>本世成就</h3>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', fontSize: '0.9rem' }}>
            <span className="text-muted">境界:</span>
            <span>{player.realm}</span>
            <span className="text-muted">回合:</span>
            <span>{state.turn_count}</span>
            <span className="text-muted">位置:</span>
            <span>{player.location}</span>
            <span className="text-muted">种子:</span>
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
          开启新轮回
        </button>
      </div>
    </div>
  )
}

export default EndingPage
