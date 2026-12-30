import HistoryIcon from '@mui/icons-material/History'
import Box from '@mui/material/Box'
import Chip from '@mui/material/Chip'
import IconButton from '@mui/material/IconButton'
import InputBase from '@mui/material/InputBase'
import Tooltip from '@mui/material/Tooltip'

interface Props {
  title: string
  maxTitleChars: number
  isNew: boolean
  dirty: boolean
  disabled: boolean
  onTitleChange: (title: string) => void
}

/** Rendered into the top bar: title field, save status, and the (scaffolded) history button. */
export function WorkbenchHeader({ title, maxTitleChars, isNew, dirty, disabled, onTitleChange }: Props) {
  const status = isNew ? 'Not saved yet' : dirty ? 'Unsaved changes' : 'Saved'

  return (
    <>
      <InputBase
        value={title}
        disabled={disabled}
        onChange={(e) => onTitleChange(e.target.value)}
        onBlur={() => !title.trim() && onTitleChange('Untitled prompt')}
        inputProps={{ 'aria-label': 'Prompt title', maxLength: maxTitleChars }}
        sx={(theme) => ({
          flex: 1,
          maxWidth: 320,
          px: 1,
          fontSize: 15,
          fontWeight: 600,
          borderRadius: 2,
          border: 1,
          borderColor: 'transparent',
          '&:hover': { bgcolor: theme.palette.m3.surfaceLow },
          '&.Mui-focused': { bgcolor: theme.palette.m3.surfaceLowest, borderColor: 'primary.main' },
        })}
      />
      <Chip
        role="status"
        size="small"
        label={status}
        variant={dirty || isNew ? 'filled' : 'outlined'}
        sx={(theme) =>
          dirty && !isNew
            ? { bgcolor: theme.palette.m3.warningContainer, color: theme.palette.m3.onWarningContainer }
            : {}
        }
      />
      <Box sx={{ ml: 'auto' }}>
        <Tooltip title="Version history is coming soon">
          <span>
            <IconButton disabled aria-label="Version history (coming soon)">
              <HistoryIcon />
            </IconButton>
          </span>
        </Tooltip>
      </Box>
    </>
  )
}
