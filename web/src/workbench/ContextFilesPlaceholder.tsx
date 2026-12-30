import UploadFileIcon from '@mui/icons-material/UploadFile'
import Box from '@mui/material/Box'
import Chip from '@mui/material/Chip'
import Typography from '@mui/material/Typography'
import { useOptions } from '../options/OptionsContext.ts'
import { SectionLabel } from './SectionLabel.tsx'

/** Scaffold only: the files endpoints are not built yet. */
export function ContextFilesPlaceholder() {
  const { limits } = useOptions()
  const mb = Math.round(limits.max_file_bytes / 1_048_576)

  return (
    <section aria-labelledby="files-label">
      <SectionLabel id="files-label">Context files</SectionLabel>
      <Box
        aria-disabled
        sx={{
          p: 2,
          textAlign: 'center',
          border: '2px dashed',
          borderColor: 'divider',
          borderRadius: 3,
          opacity: 0.6,
        }}
      >
        <UploadFileIcon color="primary" aria-hidden />
        <Typography variant="body2" sx={{ fontWeight: 500 }}>
          Drop files here or click to browse
          <Chip label="Coming soon" size="small" sx={{ ml: 1 }} />
        </Typography>
        <Typography variant="caption" color="text.secondary">
          {limits.file_extensions.join(' ')} · up to {limits.max_files} files, {mb} MB each
        </Typography>
      </Box>
    </section>
  )
}
