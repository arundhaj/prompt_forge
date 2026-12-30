import { useNavigate } from 'react-router'

/** Navigation state that forces the Workbench to reset even if it is already at /workbench. */
export interface FreshState {
  fresh?: number
}

export function useNewPrompt() {
  const navigate = useNavigate()
  return () => navigate('/workbench', { state: { fresh: Date.now() } satisfies FreshState })
}
