import MenuItem from '@mui/material/MenuItem'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import type { OptionsResponse } from '../api/types.ts'
import { SectionLabel } from './SectionLabel.tsx'

interface Props {
  options: OptionsResponse
  taskType: string
  targetModel: string
  disabled: boolean
  onTaskType: (code: string) => void
  onTargetModel: (code: string) => void
}

export function ConfigurationSection({ options, taskType, targetModel, disabled, onTaskType, onTargetModel }: Props) {
  return (
    <section aria-labelledby="config-label">
      <SectionLabel id="config-label">Configuration</SectionLabel>
      <Stack direction="row" sx={{ gap: 1.5 }}>
        <TextField
          select
          fullWidth
          size="small"
          label="Task type"
          value={taskType}
          disabled={disabled}
          onChange={(e) => onTaskType(e.target.value)}
        >
          {options.task_types.map((t) => (
            <MenuItem key={t.code} value={t.code}>
              {t.label}
            </MenuItem>
          ))}
        </TextField>
        <TextField
          select
          fullWidth
          size="small"
          label="Target model"
          value={targetModel}
          disabled={disabled}
          onChange={(e) => onTargetModel(e.target.value)}
        >
          {options.target_models.map((m) => (
            <MenuItem key={m.code} value={m.code}>
              {m.label}
            </MenuItem>
          ))}
        </TextField>
      </Stack>
    </section>
  )
}
