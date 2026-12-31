import AutoAwesomeIcon from '@mui/icons-material/AutoAwesome'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Typography from '@mui/material/Typography'
import { useOptions } from '../options/OptionsContext.ts'
import type { PromptForm } from './form.ts'
import type { Busy } from './useWorkbench.ts'
import { ConfigurationSection } from './ConfigurationSection.tsx'
import { ContextFilesPlaceholder } from './ContextFilesPlaceholder.tsx'
import { DraftField } from './DraftField.tsx'
import { StrategyChips } from './StrategyChips.tsx'

interface Props {
  form: PromptForm
  busy: Busy
  /** True once a version exists: the textarea then takes a revision instruction. */
  revising: boolean
  instruction: string
  draftError: string | null
  onInstruction: (value: string) => void
  onChange: <K extends keyof PromptForm>(field: K, value: PromptForm[K]) => void
  onRefine: () => void
}

const refineLabel: Record<Busy, string> = { idle: 'Refine', saving: 'Saving…', refining: 'Refining…' }

export function StudioPane({ form, busy, revising, instruction, draftError, onInstruction, onChange, onRefine }: Props) {
  const options = useOptions()
  const working = busy !== 'idle'

  return (
    <Box
      component="section"
      aria-label="Input and context"
      sx={(theme) => ({
        width: { xs: '100%', md: '38%' },
        minWidth: { md: 340 },
        maxWidth: { md: 480 },
        flexShrink: 0,
        display: 'flex',
        flexDirection: 'column',
        minHeight: 0,
        bgcolor: theme.palette.m3.surfaceLow,
        borderRight: { md: 1 },
        borderColor: 'divider',
      })}
    >
      <Box sx={{ flex: 1, overflowY: 'auto', p: 2.5, display: 'flex', flexDirection: 'column', gap: 2.5 }}>
        <ConfigurationSection
          options={options}
          taskType={form.taskType}
          targetModel={form.targetModel}
          disabled={working}
          onTaskType={(v) => onChange('taskType', v)}
          onTargetModel={(v) => onChange('targetModel', v)}
        />
        <StrategyChips
          strategies={options.strategies}
          selected={form.strategies}
          disabled={working}
          onChange={(v) => onChange('strategies', v)}
        />
        <DraftField
          revising={revising}
          value={revising ? instruction : form.draft}
          originalDraft={form.draft}
          maxChars={revising ? options.limits.max_instruction_chars : options.limits.max_draft_chars}
          error={draftError}
          disabled={working}
          onChange={(v) => (revising ? onInstruction(v) : onChange('draft', v))}
        />
        <ContextFilesPlaceholder />
      </Box>
      <Box sx={{ p: 2, borderTop: 1, borderColor: 'divider' }}>
        <Button
          fullWidth
          variant="contained"
          disabled={working}
          onClick={onRefine}
          startIcon={<AutoAwesomeIcon />}
          sx={{ justifyContent: 'space-between', px: 2.5 }}
        >
          <span>{refineLabel[busy]}</span>
          <Typography component="span" variant="caption" aria-hidden sx={{ opacity: 0.8 }}>
            Ctrl/⌘ + Enter
          </Typography>
        </Button>
      </Box>
    </Box>
  )
}
