import LocalFireDepartmentIcon from '@mui/icons-material/LocalFireDepartment'
import Box from '@mui/material/Box'
import Divider from '@mui/material/Divider'
import Typography from '@mui/material/Typography'
import { useMatch } from 'react-router'

interface TopBarProps {
  onSlotRef: (node: HTMLElement | null) => void
}

export function TopBar({ onSlotRef }: TopBarProps) {
  const isLibrary = useMatch('/library')
  const isSettings = useMatch('/settings')
  const viewTitle = isLibrary ? 'Library' : isSettings ? 'Settings' : null

  return (
    <Box
      component="header"
      sx={{
        height: 64,
        flexShrink: 0,
        px: 2.5,
        gap: 1.5,
        display: 'flex',
        alignItems: 'center',
        bgcolor: 'background.default',
        borderBottom: 1,
        borderColor: 'divider',
      }}
    >
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, color: 'primary.main' }}>
        <LocalFireDepartmentIcon aria-hidden />
        <Typography component="span" sx={{ fontWeight: 700, whiteSpace: 'nowrap' }}>
          Prompt Forge
        </Typography>
      </Box>
      <Divider orientation="vertical" flexItem sx={{ my: 2.5 }} />
      {viewTitle && (
        <Typography component="h1" variant="subtitle1" sx={{ fontWeight: 600 }}>
          {viewTitle}
        </Typography>
      )}
      {/* Pages portal their own controls here (see useTopBarSlot). */}
      <Box ref={onSlotRef} sx={{ display: 'flex', alignItems: 'center', gap: 1.5, flex: 1, minWidth: 0 }} />
    </Box>
  )
}
