import Box from '@mui/material/Box'
import FormControlLabel from '@mui/material/FormControlLabel'
import Paper from '@mui/material/Paper'
import Switch from '@mui/material/Switch'
import Typography from '@mui/material/Typography'
import { useColorMode } from '../theme/ColorModeContext.ts'

export function SettingsPage() {
  const { mode, setMode } = useColorMode()

  return (
    <Box sx={{ flex: 1, overflow: 'auto', p: 3 }}>
      <Box sx={{ maxWidth: 720, mx: 'auto', display: 'flex', flexDirection: 'column', gap: 2 }}>
        <Box>
          <Typography variant="h5" component="h2" sx={{ fontWeight: 700 }}>
            Settings
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Only the theme is configurable for now.
          </Typography>
        </Box>
        <Paper variant="outlined" sx={{ p: 2.5, display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <Box>
            <Typography sx={{ fontWeight: 600 }} id="dark-theme-label">
              Dark theme
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Same M3 tonal palette, dark scheme. Saved in this browser.
            </Typography>
          </Box>
          <FormControlLabel
            label=""
            sx={{ m: 0 }}
            control={
              <Switch
                checked={mode === 'dark'}
                onChange={(e) => setMode(e.target.checked ? 'dark' : 'light')}
                slotProps={{ input: { 'aria-labelledby': 'dark-theme-label' } }}
              />
            }
          />
        </Paper>
        <Paper variant="outlined" sx={{ p: 2.5, display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <Box>
            <Typography sx={{ fontWeight: 600 }}>Token estimate</Typography>
            <Typography variant="body2" color="text.secondary">
              Approximate: characters / 4. The real count depends on the target model's tokenizer.
            </Typography>
          </Box>
          <Typography variant="caption" sx={{ fontFamily: 'monospace' }}>
            chars / 4
          </Typography>
        </Paper>
      </Box>
    </Box>
  )
}
