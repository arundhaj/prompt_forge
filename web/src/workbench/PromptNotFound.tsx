import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Typography from '@mui/material/Typography'
import { Link as RouterLink } from 'react-router'

export function PromptNotFound() {
  return (
    <Box sx={{ flex: 1, display: 'grid', placeItems: 'center', p: 4, textAlign: 'center' }}>
      <Box>
        <Typography variant="h5" component="h2" sx={{ fontWeight: 700 }}>
          Prompt not found
        </Typography>
        <Typography color="text.secondary" sx={{ mt: 1, mb: 3 }}>
          It may have been deleted, or the link is wrong.
        </Typography>
        <Button variant="contained" component={RouterLink} to="/library">
          Go to Library
        </Button>
      </Box>
    </Box>
  )
}
