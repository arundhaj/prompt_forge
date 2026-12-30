import Button from '@mui/material/Button'
import Dialog from '@mui/material/Dialog'
import DialogActions from '@mui/material/DialogActions'
import DialogContent from '@mui/material/DialogContent'
import DialogContentText from '@mui/material/DialogContentText'
import DialogTitle from '@mui/material/DialogTitle'
import { useState } from 'react'
import type { PromptSummary } from '../api/types.ts'

interface Props {
  prompt: PromptSummary | null
  onClose: () => void
  onConfirm: (prompt: PromptSummary) => Promise<boolean>
}

export function DeletePromptDialog({ prompt, onClose, onConfirm }: Props) {
  const [deleting, setDeleting] = useState(false)

  const confirm = async () => {
    if (!prompt) return
    setDeleting(true)
    const ok = await onConfirm(prompt)
    setDeleting(false)
    if (ok) onClose()
  }

  return (
    <Dialog
      open={prompt !== null}
      onClose={deleting ? undefined : onClose}
      role="alertdialog"
      aria-labelledby="delete-title"
      aria-describedby="delete-body"
    >
      <DialogTitle id="delete-title">Delete prompt?</DialogTitle>
      <DialogContent>
        <DialogContentText id="delete-body">
          "{prompt?.title}" and its versions will be removed from the Library.
        </DialogContentText>
      </DialogContent>
      <DialogActions sx={{ p: 3, pt: 1 }}>
        <Button onClick={onClose} disabled={deleting}>
          Cancel
        </Button>
        <Button color="error" variant="contained" onClick={confirm} disabled={deleting} autoFocus>
          {deleting ? 'Deleting…' : 'Delete'}
        </Button>
      </DialogActions>
    </Dialog>
  )
}
