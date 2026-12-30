import { BrowserRouter, Navigate, Route, Routes } from 'react-router'
import { AppShell } from './layout/AppShell.tsx'
import { LibraryPage } from './pages/LibraryPage.tsx'
import { SettingsPage } from './pages/SettingsPage.tsx'
import { WorkbenchPage } from './pages/WorkbenchPage.tsx'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppShell />}>
          <Route index element={<Navigate to="/workbench" replace />} />
          <Route path="workbench" element={<WorkbenchPage />} />
          <Route path="workbench/:promptId" element={<WorkbenchPage />} />
          <Route path="library" element={<LibraryPage />} />
          <Route path="settings" element={<SettingsPage />} />
          <Route path="*" element={<Navigate to="/workbench" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
