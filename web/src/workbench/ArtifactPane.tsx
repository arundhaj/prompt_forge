import BookmarkAddIcon from '@mui/icons-material/BookmarkAddOutlined'
import ContentCopyIcon from '@mui/icons-material/ContentCopy'
import DifferenceIcon from '@mui/icons-material/Difference'
import DownloadIcon from '@mui/icons-material/Download'
import EditIcon from '@mui/icons-material/Edit'
import VisibilityIcon from '@mui/icons-material/Visibility'
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import LinearProgress from '@mui/material/LinearProgress'
import Paper from '@mui/material/Paper'
import TextField from '@mui/material/TextField'
import ToggleButton from '@mui/material/ToggleButton'
import ToggleButtonGroup from '@mui/material/ToggleButtonGroup'
import Tooltip from '@mui/material/Tooltip'
import Typography from '@mui/material/Typography'
import { useState } from 'react'
import { monoFontFamily } from '../theme/theme.ts'
import { useNotify } from '../notify/NotifyContext.ts'
import { MarkdownPreview } from './MarkdownPreview.tsx'
import type { Busy } from './useWorkbench.ts'

interface Props {
  output: string
  busy: Busy
  onChange: (value: string) => void
}

type Mode = 'edit' | 'preview'

const estimateTokens = (chars: number) => Math.ceil(chars / 4)

export function ArtifactPane({ output, busy, onChange }: Props) {
  const { notify } = useNotify()
  const [mode, setMode] = useState<Mode>('edit')

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(output)
      notify('Copied to clipboard', 'success')
    } catch {
      notify('Could not copy to the clipboard', 'error')
    }
  }

  return (
    <Box component="section" aria-label="Prompt artifact" sx={{ flex: 1, minWidth: 0, minHeight: 0, p: { xs: 1.5, md: 2.5 }, display: 'flex' }}>
      <Paper
        variant="outlined"
        sx={(theme) => ({
          flex: 1,
          minHeight: 0,
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden',
          borderRadius: 2,
          borderColor: 'divider',
          bgcolor: theme.palette.m3.surfaceLowest,
        })}
      >
        {busy === 'refining' ? (
          <LinearProgress aria-label="Refining" />
        ) : (
          <Box sx={{ height: 4 }} />
        )}
        <Box sx={{ px: 2, py: 1, display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 1, flexWrap: 'wrap' }}>
          <ToggleButtonGroup
            exclusive
            size="small"
            value={mode}
            aria-label="Artifact view mode"
            onChange={(_, next: Mode | null) => next && setMode(next)}
          >
            <ToggleButton value="edit">
              <EditIcon fontSize="small" sx={{ mr: 0.5 }} /> Edit
            </ToggleButton>
            <ToggleButton value="preview">
              <VisibilityIcon fontSize="small" sx={{ mr: 0.5 }} /> Preview
            </ToggleButton>
            <Tooltip title="Diff is coming soon">
              <span>
                <ToggleButton value="diff" disabled>
                  <DifferenceIcon fontSize="small" sx={{ mr: 0.5 }} /> Diff
                </ToggleButton>
              </span>
            </Tooltip>
          </ToggleButtonGroup>
          <Typography variant="caption" color="text.secondary" sx={{ fontFamily: monoFontFamily }}>
            {output.length.toLocaleString()} chars · ~{estimateTokens(output.length).toLocaleString()} tokens
          </Typography>
        </Box>

        <Alert severity="info" icon={false} sx={{ mx: 2, mb: 1, py: 0 }}>
          Each refine is saved as a new version. Manual edits here are not saved yet and are lost when you leave this page.
        </Alert>

        <Box sx={{ flex: 1, minHeight: 0, px: 2, pb: 1, display: 'flex' }}>
          {mode === 'edit' ? (
            <TextField
              multiline
              fullWidth
              value={output}
              onChange={(e) => onChange(e.target.value)}
              placeholder="Your refined prompt appears here. Describe your prompt and press Refine, or type directly."
              slotProps={{
                htmlInput: { 'aria-label': 'Prompt artifact (live editable)', spellCheck: false },
                input: { sx: { alignItems: 'flex-start', height: '100%', overflow: 'auto', fontFamily: monoFontFamily, fontSize: 13 } },
              }}
              sx={{ height: '100%', '& .MuiInputBase-root': { height: '100%' } }}
            />
          ) : (
            <Box
              tabIndex={0}
              aria-label="Artifact preview"
              sx={{ flex: 1, overflow: 'auto', p: 1.5 }}
            >
              {output.trim() ? (
                <MarkdownPreview>{output}</MarkdownPreview>
              ) : (
                <Typography color="text.secondary">Nothing to preview yet.</Typography>
              )}
            </Box>
          )}
        </Box>

        <Box sx={{ px: 2, py: 1, borderTop: 1, borderColor: 'divider', display: 'flex', justifyContent: 'flex-end', gap: 1, flexWrap: 'wrap' }}>
          <Button size="small" startIcon={<ContentCopyIcon />} disabled={!output} onClick={copy} sx={{ height: 32 }}>
            Copy
          </Button>
          <Tooltip title="Download is coming soon">
            <span>
              <Button size="small" startIcon={<DownloadIcon />} disabled sx={{ height: 32 }}>
                Download
              </Button>
            </span>
          </Tooltip>
          <Tooltip title="Saving versions is coming soon">
            <span>
              <Button size="small" variant="outlined" startIcon={<BookmarkAddIcon />} disabled sx={{ height: 32 }}>
                Save version
              </Button>
            </span>
          </Tooltip>
        </Box>
      </Paper>
    </Box>
  )
}
