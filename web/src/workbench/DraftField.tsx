import TextField from '@mui/material/TextField'
import { SectionLabel } from './SectionLabel.tsx'

interface Props {
  value: string
  maxChars: number
  error: string | null
  locked: boolean
  disabled: boolean
  onChange: (value: string) => void
}

export function DraftField({ value, maxChars, error, locked, disabled, onChange }: Props) {
  const hint = locked
    ? 'The draft is fixed once a version exists.'
    : 'Rough is fine. Refine turns it into a structured prompt.'

  return (
    <section>
      <SectionLabel>Draft prompt</SectionLabel>
      <TextField
        multiline
        fullWidth
        minRows={8}
        maxRows={16}
        value={value}
        disabled={disabled || locked}
        error={Boolean(error)}
        placeholder="Describe what you want the prompt to do, or paste a rough draft..."
        onChange={(e) => onChange(e.target.value)}
        slotProps={{
          htmlInput: { 'aria-label': 'Draft prompt', maxLength: maxChars },
          formHelperText: { component: 'div' },
        }}
        helperText={
          <span style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
            <span>{error ?? hint}</span>
            <span style={{ fontFamily: 'monospace', whiteSpace: 'nowrap' }}>
              {value.length.toLocaleString()} / {maxChars.toLocaleString()}
            </span>
          </span>
        }
      />
    </section>
  )
}
