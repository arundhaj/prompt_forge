import '@fontsource/roboto/300.css'
import '@fontsource/roboto/400.css'
import '@fontsource/roboto/500.css'
import '@fontsource/roboto/700.css'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './App.tsx'
import { NotifyProvider } from './notify/NotifyProvider.tsx'
import { ColorModeProvider } from './theme/ColorModeProvider.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ColorModeProvider>
      <NotifyProvider>
        <App />
      </NotifyProvider>
    </ColorModeProvider>
  </StrictMode>,
)
