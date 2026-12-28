import AppBar from '@mui/material/AppBar'
import Toolbar from '@mui/material/Toolbar'
import Typography from '@mui/material/Typography'
import HelloWorld from './pages/HelloWorld.tsx'

export default function App() {
  return (
    <>
      <AppBar position="static">
        <Toolbar>
          <Typography variant="h6" component="div">
            Prompt Forge
          </Typography>
        </Toolbar>
      </AppBar>
      <HelloWorld />
    </>
  )
}
