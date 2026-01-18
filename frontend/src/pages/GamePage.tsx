import { useState, useEffect } from 'react'
import type { GameState } from '../api/client'
import type { Language } from '../i18n/translations'
import { getLocationName, getRealmName, getKarmaName, getItemName } from '../i18n/translations'

interface GamePageProps {
  state: GameState
  eventLog: Record<string, unknown>[]
  stateHash: string
  turn: number
  onStep: (action: string, params?: Record<string, unknown>) => void
  onSave: (slot: string) => void
  onLoad: (slot: string) => void
  onReplayVerify: () => void
  onNewGame: () => void
  previousState?: GameState | null
  recentNewEvents?: Record<string, unknown>[]
  lang: Language
  t: (key: string) => string
  changeLanguage: (lang: Language) => void
}

function GamePage({
  state,
  eventLog,
  stateHash,
  turn,
  onStep,
  onSave,
  onLoad,
  onReplayVerify,
  onNewGame,
  previousState,
  recentNewEvents = [],
  lang,
  t,
  changeLanguage,
}: GamePageProps) {
  const [showLog, setShowLog] = useState(false)
  const [showTurnResult, setShowTurnResult] = useState(false)

  // Show turn result card briefly when new events arrive
  useEffect(() => {
    if (recentNewEvents.length > 0) {
      setShowTurnResult(true)
      const timer = setTimeout(() => setShowTurnResult(false), 5000)
      return () => clearTimeout(timer)
    }
  }, [recentNewEvents.length])

  const player = state.player

  // Calculate karma percentages
  const karmaTotal = Object.values(player.karma_vector).reduce((a, b) => a + b, 0)
  const karmaDisplay = Object.entries(player.karma_vector).map(([key, value]) => ({
    key,
    value,
    percent: karmaTotal > 0 ? (value / karmaTotal) * 100 : 0,
  }))

  // Recent events (last 10)
  const recentEvents = eventLog.slice(-10).reverse()

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      {/* Top Bar */}
      <header style={{
        borderBottom: '1px solid #2a2a2a',
        padding: '12px 24px',
        background: '#0a0a0a',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '24px' }}>
          <h1 style={{ fontSize: '1.2rem', margin: 0 }}>
            <span className="text-accent">{t('common.app_title')}</span>
          </h1>
          <div style={{ display: 'flex', gap: '16px', fontSize: '0.9rem' }}>
            <span className="text-muted">{t('common.turn')}: {turn}</span>
            <span className="text-muted">{t('common.realm')}: {getRealmName(player.realm, lang)}</span>
          </div>
        </div>
        <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
          {/* Language Toggle */}
          <button
            onClick={() => changeLanguage(lang === 'zh' ? 'en' : 'zh')}
            style={{
              padding: '6px 12px',
              background: 'rgba(201, 162, 39, 0.1)',
              border: '1px solid #c9a227',
              borderRadius: '4px',
              color: '#c9a227',
              cursor: 'pointer',
              fontSize: '0.85rem',
            }}
          >
            {lang === 'zh' ? 'EN' : '中文'}
          </button>
          <button className="btn" onClick={() => onSave('save_1')}>{t('common.save')}</button>
          <button className="btn" onClick={() => onLoad('save_1')}>{t('common.load')}</button>
          <button className="btn" onClick={onReplayVerify}>{lang === 'zh' ? '回放校验' : 'Replay'}</button>
          <button className="btn btn-danger" onClick={onNewGame}>{t('common.new_game')}</button>
        </div>
      </header>

      {/* Main Content */}
      <div style={{ flex: 1, display: 'flex', maxWidth: '1440px', margin: '0 auto', width: '100%' }}>
        {/* Left: Event Area */}
        <main style={{ flex: 1, padding: '24px', overflowY: 'auto' }}>
          <div className="card" style={{ marginBottom: '24px' }}>
            <h2 style={{ marginBottom: '16px', color: '#c9a227' }}>{t('game.current_situation')}</h2>
            <p style={{ marginBottom: '16px' }}>
              {t('game.you_are_at')} <strong className="text-accent">{getLocationName(player.location, lang)}</strong>，
              {t('game.current_realm_is')} <strong className="text-accent">{getRealmName(player.realm, lang)}</strong>。
            </p>
            <p className="text-muted text-small">
              {t('game.state_hash')}: {stateHash.slice(0, 16)}...
            </p>
          </div>

          {/* Turn Result Card */}
          {showTurnResult && recentNewEvents.length > 0 && (
            <div className="card" style={{
              marginBottom: '24px',
              border: '2px solid #22c55e',
              background: 'linear-gradient(135deg, #0a2a0a 0%, #0a0a0a 100%)',
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                <h3 style={{ margin: 0, color: '#22c55e' }}>{t('game.turn_result')}</h3>
                <button
                  onClick={() => setShowTurnResult(false)}
                  style={{
                    background: 'transparent',
                    border: '1px solid #333',
                    color: '#888',
                    padding: '4px 8px',
                    cursor: 'pointer',
                    borderRadius: '4px',
                    fontSize: '12px',
                  }}
                >
                  {t('common.close')}
                </button>
              </div>

              {/* Stat Changes */}
              {previousState && (
                <div style={{ marginBottom: '16px', padding: '12px', background: 'rgba(0,0,0,0.3)', borderRadius: '4px' }}>
                  <div style={{ fontSize: '12px', fontWeight: 600, marginBottom: '8px', color: '#888' }}>{t('game.stat_changes')}</div>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(120px, 1fr))', gap: '8px' }}>
                    {/* HP Change */}
                    {previousState.player.hp !== state.player.hp && (
                      <div style={{ fontSize: '13px' }}>
                        <span style={{ color: '#888' }}>HP:</span>{' '}
                        <span style={{ color: state.player.hp > previousState.player.hp ? '#22c55e' : '#ef4444' }}>
                          {previousState.player.hp} → {state.player.hp}
                        </span>
                      </div>
                    )}
                    {/* Essence Change */}
                    {previousState.player.essence !== state.player.essence && (
                      <div style={{ fontSize: '13px' }}>
                        <span style={{ color: '#888' }}>精气:</span>{' '}
                        <span style={{ color: state.player.essence > previousState.player.essence ? '#22c55e' : '#ef4444' }}>
                          {previousState.player.essence} → {state.player.essence}
                        </span>
                      </div>
                    )}
                    {/* Location Change */}
                    {previousState.player.location !== state.player.location && (
                      <div style={{ fontSize: '13px' }}>
                        <span style={{ color: '#888' }}>{t('common.location')}:</span>{' '}
                        <span style={{ color: '#f59e0b' }}>
                          {getLocationName(previousState.player.location, lang)} → {getLocationName(state.player.location, lang)}
                        </span>
                      </div>
                    )}
                    {/* Realm Change */}
                    {previousState.player.realm !== state.player.realm && (
                      <div style={{ fontSize: '13px' }}>
                        <span style={{ color: '#888' }}>{t('common.realm')}:</span>{' '}
                        <span style={{ color: '#c9a227' }}>
                          {getRealmName(previousState.player.realm, lang)} → {getRealmName(state.player.realm, lang)}
                        </span>
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Recent Events */}
              <div>
                <div style={{ fontSize: '12px', fontWeight: 600, marginBottom: '8px', color: '#888' }}>
                  {t('game.recent_events')} ({t('game.events_count')} {Math.min(recentNewEvents.length, 3)})
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  {recentNewEvents.slice(-3).reverse().map((event, idx) => (
                    <div
                      key={idx}
                      style={{
                        padding: '8px 12px',
                        background: 'rgba(34, 197, 94, 0.1)',
                        border: '1px solid rgba(34, 197, 94, 0.2)',
                        borderRadius: '4px',
                        fontSize: '13px',
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                        <span style={{ fontWeight: 500 }}>
                          {String(event.event_type || event.type || 'unknown')}
                        </span>
                        <span className="text-muted" style={{ fontSize: '11px' }}>
                          {t('common.turn')} {(event.turn as number | undefined) ?? '?'}
                        </span>
                      </div>
                      {event.description ? (
                        <div style={{ marginTop: '4px', color: '#aaa', fontSize: '12px' }}>
                          {String(event.description)}
                        </div>
                      ) : null}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* Action Options */}
          <div className="card">
            <h3 style={{ marginBottom: '16px' }}>{t('game.select_action')}</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <button
                className="btn btn-primary"
                style={{ justifyContent: 'flex-start', padding: '16px' }}
                onClick={() => onStep('move', { from: player.location, target: 'forest', turn: turn + 1 })}
              >
                <div style={{ flex: 1, textAlign: 'left' }}>
                  <div style={{ fontWeight: 600 }}>{t('game.explore_forest')}</div>
                  <div className="text-small text-muted">{t('game.explore_forest_desc')}</div>
                </div>
                <div className="text-small" style={{ color: '#22c55e' }}>
                  {t('game.explore_plus')}
                </div>
              </button>

              <button
                className="btn"
                style={{ justifyContent: 'flex-start', padding: '16px' }}
                onClick={() => onStep('move', { from: player.location, target: 'mountain', turn: turn + 1 })}
              >
                <div style={{ flex: 1, textAlign: 'left' }}>
                  <div style={{ fontWeight: 600 }}>{t('game.climb_mountain')}</div>
                  <div className="text-small text-muted">{t('game.climb_mountain_desc')}</div>
                </div>
                <div className="text-small" style={{ color: '#22c55e' }}>
                  {t('game.cultivation_plus')}
                </div>
              </button>

              <button
                className="btn"
                style={{ justifyContent: 'flex-start', padding: '16px' }}
                onClick={() => onStep('loot', { item_id: 'herb', quantity: 1, turn: turn + 1 })}
              >
                <div style={{ flex: 1, textAlign: 'left' }}>
                  <div style={{ fontWeight: 600 }}>{t('game.gather_spirit_herbs')}</div>
                  <div className="text-small text-muted">{t('game.gather_herbs_desc2')}</div>
                </div>
                <div className="text-small" style={{ color: '#22c55e' }}>
                  {t('game.herbs_plus')}
                </div>
              </button>

              <button
                className="btn"
                style={{ justifyContent: 'flex-start', padding: '16px' }}
                onClick={() => onStep('rest', { turn: turn + 1 })}
              >
                <div style={{ flex: 1, textAlign: 'left' }}>
                  <div style={{ fontWeight: 600 }}>{t('game.meditate')}</div>
                  <div className="text-small text-muted">{t('game.meditate_desc')}</div>
                </div>
                <div className="text-small" style={{ color: '#22c55e' }}>
                  {t('game.essence_plus')}
                </div>
              </button>

              <button
                className="btn"
                style={{ justifyContent: 'flex-start', padding: '16px' }}
                onClick={() => onStep('end_turn', { turn: turn + 1 })}
              >
                <div style={{ flex: 1, textAlign: 'left' }}>
                  <div style={{ fontWeight: 600 }}>{t('game.end_turn')}</div>
                  <div className="text-small text-muted">{t('game.end_turn_desc')}</div>
                </div>
              </button>
            </div>
          </div>

          {/* Event Log (collapsible) */}
          {showLog && (
            <div className="card" style={{ marginTop: '24px' }}>
              <h3 style={{ marginBottom: '16px' }}>{t('game.recent_events')}</h3>
              <div style={{ maxHeight: '300px', overflowY: 'auto', fontSize: '0.85rem' }}>
                {recentEvents.length === 0 ? (
                  <p className="text-muted">暂无事件</p>
                ) : (
                  recentEvents.map((event, i) => (
                    <div
                      key={i}
                      style={{
                        padding: '8px',
                        borderBottom: '1px solid #2a2a2a',
                        fontFamily: 'monospace',
                        fontSize: '0.75rem',
                        color: '#606060',
                      }}
                    >
                      {JSON.stringify(event, null, 2)}
                    </div>
                  ))
                )}
              </div>
            </div>
          )}
        </main>

        {/* Right: Status Panel */}
        <aside style={{
          width: '320px',
          borderLeft: '1px solid #2a2a2a',
          padding: '24px',
          background: '#0a0a0a',
          overflowY: 'auto',
        }}>
          <h2 style={{ marginBottom: '20px', fontSize: '1.1rem' }}>{t('game.status_panel')}</h2>

          {/* HP & Essence */}
          <div style={{ marginBottom: '24px' }}>
            <div style={{ marginBottom: '8px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.9rem' }}>
                <span>{t('game.life')}</span>
                <span>{player.hp / 1000}/{player.max_hp / 1000}</span>
              </div>
              <div style={{
                height: '8px',
                background: '#1a1a1a',
                borderRadius: '4px',
                marginTop: '4px',
                overflow: 'hidden',
              }}>
                <div style={{
                  width: `${(player.hp / player.max_hp) * 100}%`,
                  height: '100%',
                  background: '#ef4444',
                  transition: 'width 0.3s',
                }} />
              </div>
            </div>

            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.9rem' }}>
                <span>精气</span>
                <span>{player.essence / 1000}/{player.max_essence / 1000}</span>
              </div>
              <div style={{
                height: '8px',
                background: '#1a1a1a',
                borderRadius: '4px',
                marginTop: '4px',
                overflow: 'hidden',
              }}>
                <div style={{
                  width: `${(player.essence / player.max_essence) * 100}%`,
                  height: '100%',
                  background: '#8b5cf6',
                  transition: 'width 0.3s',
                }} />
              </div>
            </div>
          </div>

          {/* Karma */}
          <div style={{ marginBottom: '24px' }}>
            <h3 style={{ fontSize: '1rem', marginBottom: '12px' }}>{t('common.karma')}</h3>
            {karmaDisplay.map(({ key, value, percent }) => (
              <div key={key} style={{ marginBottom: '8px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem' }}>
                  <span className="text-muted">{getKarmaName(key, lang)}</span>
                  <span>{value / 10000}%</span>
                </div>
                <div style={{
                  height: '4px',
                  background: '#1a1a1a',
                  borderRadius: '2px',
                  marginTop: '2px',
                  overflow: 'hidden',
                }}>
                  <div style={{
                    width: `${percent}%`,
                    height: '100%',
                    background: `var(--color-karma-${key}, #606060)`,
                    transition: 'width 0.3s',
                  }} />
                </div>
              </div>
            ))}
          </div>

          {/* Inventory */}
          <div style={{ marginBottom: '24px' }}>
            <h3 style={{ fontSize: '1rem', marginBottom: '12px' }}>{t('game.backpack')}</h3>
            {Object.keys(player.inventory).length === 0 ? (
              <p className="text-muted text-small">{t('game.inventory_empty')}</p>
            ) : (
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                {Object.entries(player.inventory).map(([item, qty]) => (
                  <span
                    key={item}
                    style={{
                      padding: '4px 8px',
                      background: '#1a1a1a',
                      borderRadius: '4px',
                      fontSize: '0.85rem',
                    }}
                  >
                    {getItemName(item, lang)} x{qty}
                  </span>
                ))}
              </div>
            )}
          </div>

          {/* Toggle Log Button */}
          <button
            className="btn w-full"
            onClick={() => setShowLog(!showLog)}
            style={{ fontSize: '0.85rem' }}
          >
            {showLog ? t('game.hide_log') : t('game.show_log')}
          </button>
        </aside>
      </div>
    </div>
  )
}

export default GamePage
