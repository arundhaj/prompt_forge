import DoneIcon from '@mui/icons-material/Done'
import Chip from '@mui/material/Chip'
import Stack from '@mui/material/Stack'
import type { OptionItem } from '../api/types.ts'
import { SectionLabel } from './SectionLabel.tsx'

interface Props {
  strategies: OptionItem[]
  selected: string[]
  disabled: boolean
  onChange: (codes: string[]) => void
}

export function StrategyChips({ strategies, selected, disabled, onChange }: Props) {
  const toggle = (code: string) =>
    onChange(selected.includes(code) ? selected.filter((c) => c !== code) : [...selected, code])

  return (
    <section aria-labelledby="strategies-label">
      <SectionLabel id="strategies-label">Refinement strategies</SectionLabel>
      <Stack direction="row" sx={{ flexWrap: 'wrap', gap: 1 }} role="group" aria-labelledby="strategies-label">
        {strategies.map((s) => {
          const on = selected.includes(s.code)
          return (
            <Chip
              key={s.code}
              label={s.label}
              clickable
              disabled={disabled}
              color={on ? 'primary' : 'default'}
              variant={on ? 'filled' : 'outlined'}
              icon={on ? <DoneIcon /> : undefined}
              aria-pressed={on}
              onClick={() => toggle(s.code)}
              sx={(theme) =>
                on
                  ? {
                      bgcolor: theme.palette.m3.secondaryContainer,
                      color: theme.palette.m3.onSecondaryContainer,
                      '&:hover': { bgcolor: theme.palette.m3.secondaryContainer },
                      '& .MuiChip-icon': { color: 'inherit' },
                    }
                  : {}
              }
            />
          )
        })}
      </Stack>
    </section>
  )
}
