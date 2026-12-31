import DeleteIcon from '@mui/icons-material/DeleteOutlined'
import IconButton from '@mui/material/IconButton'
import Link from '@mui/material/Link'
import Paper from '@mui/material/Paper'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableContainer from '@mui/material/TableContainer'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import Typography from '@mui/material/Typography'
import { Link as RouterLink, useNavigate } from 'react-router'
import type { PromptSummary } from '../api/types.ts'

const NOT_REFINED = 'Not refined yet'

const dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' })

interface Props {
  items: PromptSummary[]
  onDelete: (prompt: PromptSummary) => void
}

export function PromptsTable({ items, onDelete }: Props) {
  const navigate = useNavigate()

  return (
    <TableContainer component={Paper} variant="outlined" sx={{ borderRadius: 3 }}>
      <Table size="medium">
        <caption style={{ position: 'absolute', left: -9999 }}>Saved prompts, most recently updated first</caption>
        <TableHead>
          <TableRow>
            <TableCell>Prompt</TableCell>
            <TableCell>Task</TableCell>
            <TableCell>Model</TableCell>
            <TableCell align="right">Versions</TableCell>
            <TableCell>Updated</TableCell>
            <TableCell align="right">
              <span style={{ position: 'absolute', left: -9999 }}>Actions</span>
            </TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {items.map((p) => (
            <TableRow key={p.id} hover sx={{ cursor: 'pointer' }} onClick={() => navigate(`/workbench/${p.id}`)}>
              <TableCell sx={{ maxWidth: 360 }}>
                <Link
                  component={RouterLink}
                  to={`/workbench/${p.id}`}
                  underline="hover"
                  color="text.primary"
                  sx={{ fontWeight: 600 }}
                  onClick={(e) => e.stopPropagation()}
                >
                  {p.title}
                </Link>
                {p.snippet && (
                  <Typography variant="body2" color="text.secondary" noWrap>
                    {p.snippet}
                  </Typography>
                )}
              </TableCell>
              <TableCell>{p.task_type?.label ?? NOT_REFINED}</TableCell>
              <TableCell>{p.target_model?.label ?? NOT_REFINED}</TableCell>
              <TableCell align="right">{p.version_count}</TableCell>
              <TableCell sx={{ whiteSpace: 'nowrap' }}>{dateFormat.format(new Date(p.updated_at))}</TableCell>
              <TableCell align="right">
                <IconButton
                  aria-label={`Delete ${p.title}`}
                  onClick={(e) => {
                    e.stopPropagation()
                    onDelete(p)
                  }}
                >
                  <DeleteIcon />
                </IconButton>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </TableContainer>
  )
}
