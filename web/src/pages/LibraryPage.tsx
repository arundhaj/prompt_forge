import AddIcon from '@mui/icons-material/Add'
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import CircularProgress from '@mui/material/CircularProgress'
import Typography from '@mui/material/Typography'
import { useState } from 'react'
import type { PromptSummary } from '../api/types.ts'
import { useNewPrompt } from '../layout/useNewPrompt.ts'
import { DeletePromptDialog } from '../library/DeletePromptDialog.tsx'
import { LibraryToolbar } from '../library/LibraryToolbar.tsx'
import { PromptsTable } from '../library/PromptsTable.tsx'
import { usePromptLibrary } from '../library/usePromptLibrary.ts'
import { useOptions } from '../options/OptionsContext.ts'

export function LibraryPage() {
  const options = useOptions()
  const newPrompt = useNewPrompt()
  const lib = usePromptLibrary()
  const [toDelete, setToDelete] = useState<PromptSummary | null>(null)

  return (
    <Box sx={{ flex: 1, overflow: 'auto', p: 3 }}>
      <Box sx={{ maxWidth: 1100, mx: 'auto', display: 'flex', flexDirection: 'column', gap: 2 }}>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 2 }}>
          <Box>
            <Typography variant="h5" component="h2" sx={{ fontWeight: 700 }}>
              Library
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Previous prompts. Select one to open it in the Workbench.
            </Typography>
          </Box>
          <Button variant="contained" startIcon={<AddIcon />} onClick={newPrompt}>
            New prompt
          </Button>
        </Box>

        <LibraryToolbar
          search={lib.search}
          taskType={lib.taskType}
          taskTypes={options.task_types}
          onSearch={lib.setSearch}
          onTaskType={lib.setTaskType}
        />

        <Typography variant="body2" color="text.secondary" role="status">
          {lib.loading ? 'Loading…' : `${lib.total} ${lib.total === 1 ? 'prompt' : 'prompts'}${lib.filtered ? ' match' : ''}`}
        </Typography>

        {lib.error && !lib.loading && (
          <Alert
            severity="error"
            action={
              <Button color="inherit" size="small" onClick={lib.reload}>
                Retry
              </Button>
            }
          >
            Could not load the Library. {lib.error}
          </Alert>
        )}

        {lib.loading ? (
          <Box sx={{ display: 'grid', placeItems: 'center', p: 6 }}>
            <CircularProgress aria-label="Loading prompts" />
          </Box>
        ) : lib.items.length > 0 ? (
          <PromptsTable items={lib.items} onDelete={setToDelete} />
        ) : (
          !lib.error && (
            <Typography color="text.secondary" sx={{ textAlign: 'center', p: 6 }}>
              {lib.filtered ? 'No prompts match your filters.' : 'No prompts yet. Create one with New prompt.'}
            </Typography>
          )
        )}

        {lib.hasMore && !lib.loading && (
          <Box sx={{ textAlign: 'center' }}>
            <Button variant="outlined" onClick={lib.loadMore} disabled={lib.loadingMore}>
              {lib.loadingMore ? 'Loading…' : 'Load more'}
            </Button>
          </Box>
        )}
      </Box>

      <DeletePromptDialog prompt={toDelete} onClose={() => setToDelete(null)} onConfirm={lib.remove} />
    </Box>
  )
}
