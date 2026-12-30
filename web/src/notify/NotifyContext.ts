import { createContext, useContext } from 'react'

export type Severity = 'error' | 'success' | 'info' | 'warning'

export interface NotifyValue {
  notify: (message: string, severity?: Severity) => void
  /** Convenience: show any thrown value as an error message. */
  notifyError: (error: unknown) => void
}

export const NotifyContext = createContext<NotifyValue | null>(null)

export function useNotify(): NotifyValue {
  const value = useContext(NotifyContext)
  if (!value) throw new Error('useNotify must be used inside NotifyProvider')
  return value
}
