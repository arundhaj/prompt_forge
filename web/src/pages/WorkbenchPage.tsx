import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import CircularProgress from '@mui/material/CircularProgress'
import { useEffect } from 'react'
import { createPortal } from 'react-dom'
import { useLocation, useParams } from 'react-router'
import type { FreshState } from '../layout/useNewPrompt.ts'
import { useTopBarSlot } from '../layout/TopBarSlot.ts'
import { useOptions } from '../options/OptionsContext.ts'
import { ArtifactPane } from '../workbench/ArtifactPane.tsx'
import { PromptNotFound } from '../workbench/PromptNotFound.tsx'
import { StudioPane } from '../workbench/StudioPane.tsx'
import { useWorkbench } from '../workbench/useWorkbench.ts'
import { WorkbenchHeader } from '../workbench/WorkbenchHeader.tsx'

export function WorkbenchPage() {
  const { promptId } = useParams()
  const location = useLocation()
  const options = useOptions()
  const slot = useTopBarSlot()

  // Only meaningful for a new prompt; see useWorkbench.
  const resetKey = promptId ? undefined : (location.state as FreshState | null)?.fresh
  const wb = useWorkbench(promptId, resetKey)
  const { refine } = wb

  // Ctrl/Cmd+Enter anywhere on the page triggers Refine.
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
        event.preventDefault()
        void refine()
      }
    }
    document.addEventListener('keydown', onKeyDown)
    return () => document.removeEventListener('keydown', onKeyDown)
  }, [refine])

  if (wb.loadState === 'not-found') return <PromptNotFound />
  if (wb.loadState === 'loading') {
    return (
      <Box sx={{ flex: 1, display: 'grid', placeItems: 'center' }}>
        <CircularProgress aria-label="Loading prompt" />
      </Box>
    )
  }
  if (wb.loadState === 'error') {
    return (
      <Box sx={{ p: 4 }}>
        <Alert
          severity="error"
          action={
            <Button color="inherit" size="small" onClick={wb.retryLoad}>
              Retry
            </Button>
          }
        >
          Could not load this prompt.
        </Alert>
      </Box>
    )
  }

  return (
    <>
      {slot &&
        createPortal(
          <WorkbenchHeader
            title={wb.form.title}
            maxTitleChars={options.limits.max_title_chars}
            isNew={wb.isNew}
            dirty={wb.dirty}
            disabled={wb.busy !== 'idle'}
            onTitleChange={(v) => wb.update('title', v)}
          />,
          slot,
        )}
      <Box sx={{ flex: 1, minHeight: 0, display: 'flex', flexDirection: { xs: 'column', md: 'row' }, overflow: { xs: 'auto', md: 'hidden' } }}>
        <StudioPane
          form={wb.form}
          busy={wb.busy}
          revising={wb.versionCount > 0}
          instruction={wb.instruction}
          instructionError={wb.instructionError}
          onInstruction={wb.setInstruction}
          onChange={wb.update}
          onRefine={refine}
        />
        <ArtifactPane output={wb.output} busy={wb.busy} onChange={wb.setOutput} />
      </Box>
    </>
  )
}
