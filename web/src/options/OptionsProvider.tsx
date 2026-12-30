import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import CircularProgress from '@mui/material/CircularProgress'
import { useCallback, useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { describeError, isAbortError } from '../api/client.ts'
import { getOptions } from '../api/endpoints.ts'
import type { OptionsResponse } from '../api/types.ts'
import { OptionsContext } from './OptionsContext.ts'

/** Loads GET /options once and keeps it in memory for the app's lifetime. */
export function OptionsProvider({ children }: { children: ReactNode }) {
  const [options, setOptions] = useState<OptionsResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    getOptions(controller.signal)
      .then((data) => {
        setOptions(data)
        setError(null)
      })
      .catch((e: unknown) => {
        if (!isAbortError(e)) setError(describeError(e))
      })
    return () => controller.abort()
  }, [attempt])

  const retry = useCallback(() => {
    setError(null)
    setAttempt((n) => n + 1)
  }, [])

  if (options) return <OptionsContext value={options}>{children}</OptionsContext>

  return (
    <Box sx={{ p: 4, display: 'grid', placeItems: 'center', flex: 1 }}>
      {error ? (
        <Alert
          severity="error"
          action={
            <Button color="inherit" size="small" onClick={retry}>
              Retry
            </Button>
          }
        >
          Could not load options. {error}
        </Alert>
      ) : (
        <CircularProgress aria-label="Loading options" />
      )}
    </Box>
  )
}
