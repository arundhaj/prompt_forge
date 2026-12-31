import { useCallback, useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router'
import { ApiError, describeError, isAbortError } from '../api/client.ts'
import { createPrompt, getPrompt, refinePromptById, updatePrompt } from '../api/endpoints.ts'
import type { Prompt } from '../api/types.ts'
import { useNotify } from '../notify/NotifyContext.ts'
import { useOptions } from '../options/OptionsContext.ts'
import { diffForm, emptyForm, formFromPrompt, isDirty } from './form.ts'
import type { PromptForm } from './form.ts'

function refineErrorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 409) return `${error.message}. Reload the prompt and try again.`
    if (error.status === 422) return `The request was rejected: ${error.message}`
  }
  return describeError(error)
}

export type LoadState = 'ready' | 'loading' | 'not-found' | 'error'
export type Busy = 'idle' | 'saving' | 'refining'

/**
 * Owns the Workbench state: the form, the output, and the save/refine flow.
 * `promptId` comes from the route; while it is undefined, a changed `resetKey` ("New prompt"
 * pressed again) wipes the form back to the defaults.
 */
export function useWorkbench(promptId: string | undefined, resetKey: unknown) {
  const options = useOptions()
  const navigate = useNavigate()
  const { notify, notifyError } = useNotify()

  const [form, setForm] = useState<PromptForm>(() => emptyForm(options))
  const [saved, setSaved] = useState<PromptForm | null>(null)
  const [id, setId] = useState<string | null>(null)
  const [versionCount, setVersionCount] = useState(0)
  const [output, setOutput] = useState('')
  const [loadState, setLoadState] = useState<LoadState>('ready')
  const [busy, setBusy] = useState<Busy>('idle')
  const [draftError, setDraftError] = useState<string | null>(null)
  // Once a version exists the textarea holds a revision instruction; the stored draft stays untouched.
  const [instruction, setInstructionState] = useState('')

  // The id whose data is currently in state; lets us skip a reload right after we created it.
  const loadedId = useRef<string | null>(null)
  // Bumped on every reset/load so results of in-flight requests for a previous prompt are dropped.
  const epoch = useRef(0)

  // Mirrors of the latest saved id / version number, readable right after applyPrompt in the same run.
  const promptIdRef = useRef('')
  const latestRef = useRef(0)

  const applyPrompt = useCallback((prompt: Prompt, includeOutput: boolean) => {
    const next = formFromPrompt(prompt)
    setForm(next)
    setSaved(next)
    setId(prompt.id)
    promptIdRef.current = prompt.id
    latestRef.current = prompt.latest_version?.n ?? 0
    setVersionCount(prompt.version_count)
    setInstructionState('')
    if (includeOutput) setOutput(prompt.latest_version?.content ?? '')
  }, [])

  useEffect(() => {
    // Right after the first save we already hold this prompt; don't reload or cancel the refine.
    if (promptId && loadedId.current === promptId) return

    epoch.current += 1
    setBusy('idle')
    setDraftError(null)

    if (!promptId) {
      loadedId.current = null
      setForm(emptyForm(options))
      setSaved(null)
      setId(null)
      setVersionCount(0)
      setInstructionState('')
      latestRef.current = 0
      promptIdRef.current = ''
      setOutput('')
      setLoadState('ready')
      return
    }

    const controller = new AbortController()
    setLoadState('loading')
    getPrompt(promptId, controller.signal)
      .then((prompt) => {
        loadedId.current = prompt.id
        applyPrompt(prompt, true)
        setLoadState('ready')
      })
      .catch((error: unknown) => {
        if (isAbortError(error)) return
        if (error instanceof ApiError && error.isNotFound) {
          setLoadState('not-found')
        } else {
          setLoadState('error')
          notifyError(error)
        }
      })
    return () => controller.abort()
  }, [promptId, resetKey, options, applyPrompt, notifyError])

  const update = useCallback(
    <K extends keyof PromptForm>(field: K, value: PromptForm[K]) => {
      setForm((prev) => ({ ...prev, [field]: value }))
      if (field === 'draft') setDraftError(null)
    },
    [],
  )

  const setInstruction = useCallback((value: string) => {
    setInstructionState(value)
    setDraftError(null)
  }, [])

  const refine = useCallback(async () => {
    if (busy !== 'idle') return

    const revising = versionCount > 0
    const draft = form.draft
    if (revising) {
      if (!instruction.trim()) {
        setDraftError('Enter an instruction to refine the prompt.')
        return
      }
      if (instruction.length > options.limits.max_instruction_chars) {
        setDraftError(
          `Instruction must be at most ${options.limits.max_instruction_chars.toLocaleString()} characters.`,
        )
        return
      }
    } else if (!draft.trim()) {
      setDraftError('Enter a draft to refine.')
      return
    } else if (draft.length > options.limits.max_draft_chars) {
      setDraftError(`Draft must be at most ${options.limits.max_draft_chars.toLocaleString()} characters.`)
      return
    }

    const run = epoch.current
    const stale = () => run !== epoch.current

    // 1. Save: create on the first refine, otherwise patch only what changed.
    setBusy('saving')
    try {
      if (!id) {
        const created = await createPrompt({
          title: form.title,
          task_type: form.taskType,
          target_model: form.targetModel,
          strategies: form.strategies,
          draft,
        })
        if (stale()) return
        loadedId.current = created.id
        applyPrompt(created, false)
        navigate(`/workbench/${created.id}`, { replace: true })
      } else if (saved) {
        const patch = diffForm(form, saved)
        // The draft is fixed once a version exists; never send it.
        if (revising) delete patch.draft
        if (Object.keys(patch).length > 0) {
          const updated = await updatePrompt(id, patch)
          if (stale()) return
          applyPrompt(updated, false)
        }
      }
    } catch (error) {
      if (!stale()) {
        setBusy('idle')
        notifyError(error)
      }
      return
    }

    // 2. Refine. A failure here keeps the saved prompt.
    setBusy('refining')
    try {
      // `applyPrompt` above may have just refreshed the base version, so read it from the ref.
      const version = await refinePromptById(
        promptIdRef.current,
        revising
          ? {
              mode: 'instruction',
              instruction,
              current_prompt: output,
              base_version: latestRef.current,
            }
          : { mode: 'draft', base_version: latestRef.current },
      )
      if (stale()) return
      setOutput(version.content)
      if (revising) setInstructionState('')
      latestRef.current = version.n
      setVersionCount((count) => Math.max(count + 1, version.n))
    } catch (error) {
      if (!stale()) {
        notify(`Prompt saved, but refining failed. ${refineErrorMessage(error)}`, 'error')
      }
    } finally {
      if (!stale()) setBusy('idle')
    }
  }, [busy, form, id, saved, options, versionCount, instruction, output, applyPrompt, navigate, notify, notifyError])

  const retryLoad = useCallback(() => {
    loadedId.current = null
    setLoadState('loading')
    if (!promptId) return
    getPrompt(promptId)
      .then((prompt) => {
        loadedId.current = prompt.id
        applyPrompt(prompt, true)
        setLoadState('ready')
      })
      .catch((error: unknown) => {
        setLoadState(error instanceof ApiError && error.isNotFound ? 'not-found' : 'error')
        notifyError(error)
      })
  }, [promptId, applyPrompt, notifyError])

  return {
    form,
    update,
    id,
    versionCount,
    output,
    setOutput,
    loadState,
    busy,
    draftError,
    instruction,
    setInstruction,
    dirty: isDirty(form, saved),
    isNew: id === null,
    refine,
    retryLoad,
  }
}
