import { useState } from 'react'
import { api, type GameState, type ApiError } from './api/client'
import { useTranslation } from './i18n/translations'
import LandingPage from './pages/LandingPage'
import GamePage from './pages/GamePage'
import EndingPage from './pages/EndingPage'
import './index.css'

type Page = 'landing' | 'game' | 'ending'

function App() {
  const [page, setPage] = useState<Page>('landing')
  const [gameState, setGameState] = useState<GameState | null>(null)
  const [eventLog, setEventLog] = useState<Record<string, unknown>[]>([])
  const [stateHash, setStateHash] = useState<string>('')
  const [seed] = useState<number>(12345)
  const [turn, setTurn] = useState<number>(0)
  const [apiError, setApiError] = useState<ApiError | null>(null)
  const [recentNewEvents, setRecentNewEvents] = useState<Record<string, unknown>[]>([])
  const [previousState, setPreviousState] = useState<GameState | null>(null)
  const { lang, t, changeLanguage } = useTranslation()

  const handleNewGame = async (params?: { seed?: number; birth_datetime?: string; city?: string; timezone?: string; occupation?: string }) => {
    setApiError(null)
    const gameSeed = params?.seed || seed
    const result = await api.newGame(gameSeed, params?.birth_datetime, params?.city, params?.timezone, params?.occupation)
    if (result.error) {
      setApiError(result.error)
      return
    }
    const response = result.data!
    setGameState(response.state)
    setStateHash(response.state_hash)
    setEventLog([])
    setTurn(response.turn)
    setPage('game')
  }

  const handleStep = async (action: string, params: Record<string, unknown> = {}) => {
    setApiError(null)
    const result = await api.step(eventLog, action, { ...params, seed })
    if (result.error) {
      setApiError(result.error)
      return
    }
    const response = result.data!
    // Track previous state for comparison
    setPreviousState(gameState)
    setRecentNewEvents(response.new_events)
    setGameState(response.state)
    setStateHash(response.state_hash)
    setEventLog([...eventLog, ...response.new_events])
    setTurn(response.turn)

    // Check for game over conditions
    if (response.state.player.hp <= 0) {
      setPage('ending')
    }
  }

  const handleSave = async (slot: string) => {
    setApiError(null)
    const result = await api.save(eventLog, slot)
    if (result.error) {
      setApiError(result.error)
      return
    }
    // Save successful - could add a toast notification here
  }

  const handleLoad = async (slot: string) => {
    setApiError(null)
    const result = await api.load(slot)
    if (result.error) {
      setApiError(result.error)
      return
    }
    const response = result.data!
    setGameState(response.state)
    setStateHash(response.state_hash)
    setEventLog(response.new_events)
    setTurn(response.turn)
    setPage('game')
  }

  const handleReplayVerify = async () => {
    setApiError(null)
    const result = await api.replay(eventLog)
    if (result.error) {
      setApiError(result.error)
      return
    }
    const response = result.data!
    // Store replay result for display (could expand to show in UI)
    console.log('[Replay]', response.match ? 'PASS' : 'FAIL', response)
  }

  return (
    <div className="App">
      {/* API Error Banner */}
      {apiError && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          background: '#dc2626',
          color: 'white',
          padding: '12px 24px',
          zIndex: 9999,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          boxShadow: '0 4px 6px rgba(0,0,0,0.3)',
        }}>
          <div>
            <strong>{t('api.error')}:</strong> {apiError.message}
          </div>
          <button
            onClick={() => setApiError(null)}
            style={{
              background: 'transparent',
              border: '1px solid rgba(255,255,255,0.3)',
              color: 'white',
              padding: '4px 12px',
              cursor: 'pointer',
              borderRadius: '4px',
            }}
          >
            {t('common.close')}
          </button>
        </div>
      )}

      {page === 'landing' && (
        <LandingPage
          onNewGame={handleNewGame}
          onLoadGame={handleLoad}
          lang={lang}
          t={t}
          changeLanguage={changeLanguage}
        />
      )}

      {page === 'game' && gameState && (
        <GamePage
          state={gameState}
          eventLog={eventLog}
          stateHash={stateHash}
          turn={turn}
          onStep={handleStep}
          onSave={handleSave}
          onLoad={handleLoad}
          onReplayVerify={handleReplayVerify}
          onNewGame={handleNewGame}
          previousState={previousState}
          recentNewEvents={recentNewEvents}
          lang={lang}
          t={t}
          changeLanguage={changeLanguage}
        />
      )}

      {page === 'ending' && gameState && (
        <EndingPage
          state={gameState}
          stateHash={stateHash}
          onNewGame={handleNewGame}
          lang={lang}
          t={t}
        />
      )}
    </div>
  )
}

export default App
