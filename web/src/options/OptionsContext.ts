import { createContext, useContext } from 'react'
import type { OptionsResponse } from '../api/types.ts'

export const OptionsContext = createContext<OptionsResponse | null>(null)

/** Options are guaranteed loaded: OptionsProvider renders children only once they are. */
export function useOptions(): OptionsResponse {
  const value = useContext(OptionsContext)
  if (!value) throw new Error('useOptions must be used inside OptionsProvider')
  return value
}
