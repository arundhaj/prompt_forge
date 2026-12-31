import Accordion from '@mui/material/Accordion'
import AccordionDetails from '@mui/material/AccordionDetails'
import AccordionSummary from '@mui/material/AccordionSummary'
import Typography from '@mui/material/Typography'
import TextField from '@mui/material/TextField'
import ExpandMoreIcon from '@mui/icons-material/ExpandMore'
import { SectionLabel } from './SectionLabel.tsx'

interface Props {
  /** Draft text, or the revision instruction once a version exists. */
  value: string
  /** The stored draft; shown read-only when `revising`. */
  originalDraft: string
  maxChars: number
  error: string | null
  /** True once a version exists: the textarea takes an instruction and the draft is fixed. */
  revising: boolean
  disabled: boolean
  onChange: (value: string) => void
}

export function DraftField({ value, originalDraft, maxChars, error, revising, disabled, onChange }: Props) {
  const label = revising ? 'Refine prompt' : 'Draft prompt'
  const hint = revising
    ? 'Tell the model how to change the refined prompt, then press Refine.'
    : 'Rough is fine. Refine turns it into a structured prompt.'
  const placeholder = revising
    ? 'Describe how to change the refined prompt…'
    : 'Describe what you want the prompt to do, or paste a rough draft...'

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
      {revising && (
        <Accordion disableGutters variant="outlined" sx={{ mt: 1.5 }}>
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography variant="body2">Original draft</Typography>
          </AccordionSummary>
          <AccordionDetails>
            <Typography variant="body2" color="text.secondary" sx={{ whiteSpace: 'pre-wrap' }}>
              {originalDraft}
            </Typography>
          </AccordionDetails>
        </Accordion>
      )}
    </section>
  )
}
