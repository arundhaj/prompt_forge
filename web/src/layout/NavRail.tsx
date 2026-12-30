import AddIcon from '@mui/icons-material/Add'
import AutoFixHighIcon from '@mui/icons-material/AutoFixHigh'
import DarkModeIcon from '@mui/icons-material/DarkModeOutlined'
import FolderCopyIcon from '@mui/icons-material/FolderCopyOutlined'
import LightModeIcon from '@mui/icons-material/LightModeOutlined'
import TuneIcon from '@mui/icons-material/Tune'
import Box from '@mui/material/Box'
import ButtonBase from '@mui/material/ButtonBase'
import Fab from '@mui/material/Fab'
import IconButton from '@mui/material/IconButton'
import Typography from '@mui/material/Typography'
import { NavLink } from 'react-router'
import type { ReactElement } from 'react'
import { useColorMode } from '../theme/ColorModeContext.ts'
import { useNewPrompt } from './useNewPrompt.ts'

const items: { to: string; label: string; icon: ReactElement }[] = [
  { to: '/workbench', label: 'Workbench', icon: <AutoFixHighIcon /> },
  { to: '/library', label: 'Library', icon: <FolderCopyIcon /> },
  { to: '/settings', label: 'Settings', icon: <TuneIcon /> },
]

export function NavRail() {
  const newPrompt = useNewPrompt()
  const { mode, toggle } = useColorMode()

  return (
    <Box
      component="nav"
      aria-label="Primary"
      sx={(theme) => ({
        width: 80,
        flexShrink: 0,
        py: 2,
        gap: 1.5,
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        bgcolor: theme.palette.m3.surfaceContainer,
        borderRight: 1,
        borderColor: 'divider',
      })}
    >
      <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 0.5, mb: 1 }}>
        <Fab
          aria-label="New prompt"
          title="New prompt"
          onClick={newPrompt}
          sx={(theme) => ({
            borderRadius: '16px',
            boxShadow: 'none',
            bgcolor: theme.palette.m3.primaryContainer,
            color: theme.palette.m3.onPrimaryContainer,
            '&:hover': { bgcolor: theme.palette.m3.primaryContainer, filter: 'brightness(.96)' },
          })}
        >
          <AddIcon />
        </Fab>
        <Typography variant="caption" color="text.secondary" aria-hidden>
          New prompt
        </Typography>
      </Box>

      <Box component="ul" sx={{ listStyle: 'none', m: 0, p: 0, width: '100%', flex: 1 }}>
        {items.map((item) => (
          <li key={item.to}>
            <ButtonBase
              component={NavLink}
              to={item.to}
              disableRipple
              sx={(theme) => ({
                width: '100%',
                py: 0.5,
                mb: 1.5,
                flexDirection: 'column',
                gap: 0.5,
                color: 'text.secondary',
                '& .pill': {
                  width: 56,
                  height: 32,
                  borderRadius: 999,
                  display: 'grid',
                  placeItems: 'center',
                },
                '&:hover .pill': { bgcolor: theme.palette.m3.surfaceHighest },
                '&.active': { color: 'text.primary', fontWeight: 600 },
                '&.active .pill': {
                  bgcolor: theme.palette.m3.secondaryContainer,
                  color: theme.palette.m3.onSecondaryContainer,
                },
                '&.Mui-focusVisible .pill': { outline: 2, outlineColor: 'primary.main' },
              })}
            >
              <span className="pill">{item.icon}</span>
              <Typography variant="caption" sx={{ fontWeight: 'inherit' }}>
                {item.label}
              </Typography>
            </ButtonBase>
          </li>
        ))}
      </Box>

      <IconButton
        onClick={toggle}
        aria-label={mode === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}
        title="Toggle light / dark theme"
      >
        {mode === 'dark' ? <LightModeIcon /> : <DarkModeIcon />}
      </IconButton>
    </Box>
  )
}
