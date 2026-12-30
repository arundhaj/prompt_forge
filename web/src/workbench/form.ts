import type { OptionsResponse, Prompt, PromptUpdate } from '../api/types.ts'

export const DEFAULT_TITLE = 'Untitled prompt'

/** The editable fields of a prompt, expressed with option codes. */
export interface PromptForm {
  title: string
  taskType: string
  targetModel: string
  strategies: string[]
  draft: string
}

export function emptyForm(options: OptionsResponse): PromptForm {
  return {
    title: DEFAULT_TITLE,
    taskType: options.defaults.task_type ?? options.task_types[0]?.code ?? '',
    targetModel: options.defaults.target_model ?? options.target_models[0]?.code ?? '',
    strategies: [...options.defaults.strategies],
    draft: '',
  }
}

export function formFromPrompt(prompt: Prompt): PromptForm {
  return {
    title: prompt.title,
    taskType: prompt.task_type.code,
    targetModel: prompt.target_model.code,
    strategies: prompt.strategies.map((s) => s.code),
    draft: prompt.draft,
  }
}

const sameSet = (a: string[], b: string[]) =>
  a.length === b.length && [...a].sort().every((code, i) => code === [...b].sort()[i])

export function isDirty(form: PromptForm, saved: PromptForm | null): boolean {
  if (!saved) return true
  return (
    form.title !== saved.title ||
    form.taskType !== saved.taskType ||
    form.targetModel !== saved.targetModel ||
    form.draft !== saved.draft ||
    !sameSet(form.strategies, saved.strategies)
  )
}

/** Only the fields that differ from the saved copy. The API rejects a changed draft once a version exists. */
export function diffForm(form: PromptForm, saved: PromptForm): PromptUpdate {
  const patch: PromptUpdate = {}
  if (form.title !== saved.title) patch.title = form.title
  if (form.taskType !== saved.taskType) patch.task_type = form.taskType
  if (form.targetModel !== saved.targetModel) patch.target_model = form.targetModel
  if (!sameSet(form.strategies, saved.strategies)) patch.strategies = form.strategies
  if (form.draft !== saved.draft) patch.draft = form.draft
  return patch
}
