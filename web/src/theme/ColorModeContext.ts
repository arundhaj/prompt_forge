import { createContext, useContext } from 'react'
import type { ColorMode } from './theme.ts'

export interface ColorModeValue {
  mode: ColorMode
  setMode: (mode: ColorMode) => void
  toggle: () => void
}

export const ColorModeContext = createContext<ColorModeValue | null>(null)

export function useColorMode(): ColorModeValue {
  const value = useContext(ColorModeContext)
  if (!value) throw new Error('useColorMode must be used inside ColorModeProvider')
  return value
}
