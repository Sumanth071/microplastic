import React, { createContext, useContext, useState } from 'react'
import type { AppMode } from '../types'

interface ModeContextValue {
  mode: AppMode
  setMode: (m: AppMode) => void
  isDemo: boolean
}

const ModeContext = createContext<ModeContextValue | null>(null)

export function ModeProvider({ children }: { children: React.ReactNode }) {
  const [mode, setModeState] = useState<AppMode>(() => {
    const saved = localStorage.getItem('mp_app_mode')
    return saved === 'live' ? 'live' : 'demo'
  })

  const setMode = (m: AppMode) => {
    localStorage.setItem('mp_app_mode', m)
    setModeState(m)
  }

  return (
    <ModeContext.Provider value={{ mode, setMode, isDemo: mode === 'demo' }}>
      {children}
    </ModeContext.Provider>
  )
}

export function useMode() {
  const ctx = useContext(ModeContext)
  if (!ctx) throw new Error('useMode must be used inside ModeProvider')
  return ctx
}
