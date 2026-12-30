import Box from '@mui/material/Box'
import Link from '@mui/material/Link'
import { useState } from 'react'
import { Outlet } from 'react-router'
import { OptionsProvider } from '../options/OptionsProvider.tsx'
import { NavRail } from './NavRail.tsx'
import { TopBar } from './TopBar.tsx'
import { TopBarSlotContext } from './TopBarSlot.ts'

export function AppShell() {
  const [slot, setSlot] = useState<HTMLElement | null>(null)

  return (
    <Box sx={{ display: 'flex', height: '100dvh', width: '100%', overflow: 'hidden' }}>
      <Link
        href="#main"
        sx={{
          position: 'absolute',
          left: 8,
          top: -48,
          zIndex: 'tooltip',
          px: 2,
          py: 1,
          borderRadius: 999,
          bgcolor: 'primary.main',
          color: 'primary.contrastText',
          '&:focus': { top: 8 },
        }}
      >
        Skip to content
      </Link>
      <NavRail />
      <Box sx={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column' }}>
        <TopBar onSlotRef={setSlot} />
        <Box
          component="main"
          id="main"
          tabIndex={-1}
          sx={{ flex: 1, minHeight: 0, display: 'flex', flexDirection: 'column', outline: 'none' }}
        >
          <TopBarSlotContext value={slot}>
            <OptionsProvider>
              <Outlet />
            </OptionsProvider>
          </TopBarSlotContext>
        </Box>
      </Box>
    </Box>
  )
}
