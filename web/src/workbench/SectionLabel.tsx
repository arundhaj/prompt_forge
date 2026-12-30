import Typography from '@mui/material/Typography'
import type { ReactNode } from 'react'

export function SectionLabel({ id, children }: { id?: string; children: ReactNode }) {
  return (
    <Typography
      id={id}
      variant="overline"
      component="div"
      sx={{ fontWeight: 700, letterSpacing: '.08em', color: 'text.secondary', mb: 1, lineHeight: 2 }}
    >
      {children}
    </Typography>
  )
}
