import Alert from '@mui/material/Alert'
import Snackbar from '@mui/material/Snackbar'
import { useCallback, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { describeError } from '../api/client.ts'
import { NotifyContext } from './NotifyContext.ts'
import type { Severity } from './NotifyContext.ts'

interface Message {
  key: number
  text: string
  severity: Severity
}

export function NotifyProvider({ children }: { children: ReactNode }) {
  const [message, setMessage] = useState<Message | null>(null)
  const [open, setOpen] = useState(false)

  const notify = useCallback((text: string, severity: Severity = 'info') => {
    setMessage({ key: Date.now(), text, severity })
    setOpen(true)
  }, [])
  const notifyError = useCallback((error: unknown) => notify(describeError(error), 'error'), [notify])
  const value = useMemo(() => ({ notify, notifyError }), [notify, notifyError])

  return (
    <NotifyContext value={value}>
      {children}
      <Snackbar
        key={message?.key}
        open={open}
        autoHideDuration={message?.severity === 'error' ? 8000 : 4000}
        onClose={(_, reason) => reason !== 'clickaway' && setOpen(false)}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      >
        <Alert
          severity={message?.severity ?? 'info'}
          variant="filled"
          onClose={() => setOpen(false)}
          sx={{ width: '100%' }}
        >
          {message?.text}
        </Alert>
      </Snackbar>
    </NotifyContext>
  )
}
