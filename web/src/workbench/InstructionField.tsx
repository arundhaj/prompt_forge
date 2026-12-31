import TextField from '@mui/material/TextField'
import { SectionLabel } from './SectionLabel.tsx'

interface Props {
  value: string
  maxChars: number
  error: string | null
  /** True once a version exists: the text then describes how to change the refined prompt. */
  revising: boolean
  disabled: boolean
  onChange: (value: string) => void
}

export function InstructionField({ value, maxChars, error, revising, disabled, onChange }: Props) {
  const label = revising ? 'Refine prompt' : 'Draft prompt'
  const hint = revising
    ? 'Tell the model how to change the refined prompt, then press Refine.'
    : 'Rough is fine. Refine turns it into a structured prompt.'
  const placeholder = revising
    ? 'Describe how to change the refined prompt…'
    : 'Describe what you want the prompt to do…'

  return (
    <section>
      <SectionLabel>{label}</SectionLabel>
      <TextField
        multiline
        fullWidth
        minRows={revising ? 4 : 8}
        maxRows={16}
        value={value}
        disabled={disabled}
        error={Boolean(error)}
        placeholder={placeholder}
        onChange={(e) => onChange(e.target.value)}
        slotProps={{
          htmlInput: { 'aria-label': label, maxLength: maxChars },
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
