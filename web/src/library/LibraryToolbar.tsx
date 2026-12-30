import SearchIcon from '@mui/icons-material/Search'
import InputAdornment from '@mui/material/InputAdornment'
import MenuItem from '@mui/material/MenuItem'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import type { OptionItem } from '../api/types.ts'

interface Props {
  search: string
  taskType: string
  taskTypes: OptionItem[]
  onSearch: (value: string) => void
  onTaskType: (code: string) => void
}

export function LibraryToolbar({ search, taskType, taskTypes, onSearch, onTaskType }: Props) {
  return (
    <Stack direction={{ xs: 'column', sm: 'row' }} sx={{ gap: 1.5 }}>
      <TextField
        size="small"
        type="search"
        value={search}
        onChange={(e) => onSearch(e.target.value)}
        placeholder="Search by title, task, model or content"
        autoComplete="off"
        sx={{ flex: 1, maxWidth: 480 }}
        slotProps={{
          htmlInput: { 'aria-label': 'Search prompts' },
          input: {
            startAdornment: (
              <InputAdornment position="start">
                <SearchIcon fontSize="small" />
              </InputAdornment>
            ),
          },
        }}
      />
      <TextField
        select
        size="small"
        label="Task"
        value={taskType}
        onChange={(e) => onTaskType(e.target.value)}
        sx={{ minWidth: 200 }}
        slotProps={{ select: { displayEmpty: true }, inputLabel: { shrink: true } }}
      >
        <MenuItem value="">All tasks</MenuItem>
        {taskTypes.map((t) => (
          <MenuItem key={t.code} value={t.code}>
            {t.label}
          </MenuItem>
        ))}
      </TextField>
    </Stack>
  )
}
