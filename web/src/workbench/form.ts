import type { OptionsResponse, Prompt, PromptUpdate } from '../api/types.ts'

export const DEFAULT_TITLE = 'Untitled prompt'

/**
 * The editable fields of a prompt, expressed with option codes. `taskType` and `targetModel` are
 * per-refine settings: they are sent with Refine, never saved on the prompt.
 */
export interface PromptForm {
  title: string
  taskType: string
  targetModel: string
  strategies: string[]
}

export function emptyForm(options: OptionsResponse): PromptForm {
  return {
    title: DEFAULT_TITLE,
    taskType: options.defaults.task_type ?? options.task_types[0]?.code ?? '',
    targetModel: options.defaults.target_model ?? options.target_models[0]?.code ?? '',
    strategies: [...options.defaults.strategies],
  }
}

export function formFromPrompt(prompt: Prompt, options: OptionsResponse): PromptForm {
  const defaults = emptyForm(options)
  return {
    title: prompt.title,
    taskType: prompt.task_type?.code ?? defaults.taskType,
    targetModel: prompt.target_model?.code ?? defaults.targetModel,
    strategies: prompt.strategies.map((s) => s.code),
  }
}

const sameSet = (a: string[], b: string[]) =>
  a.length === b.length && [...a].sort().every((code, i) => code === [...b].sort()[i])

export function isDirty(form: PromptForm, saved: PromptForm | null): boolean {
  if (!saved) return true
  return (
    form.title !== saved.title ||
    !sameSet(form.strategies, saved.strategies)
  )
}

/** Only the saved fields that differ from the saved copy (the pickers are not saved). */
export function diffForm(form: PromptForm, saved: PromptForm): PromptUpdate {
  const patch: PromptUpdate = {}
  if (form.title !== saved.title) patch.title = form.title
  if (!sameSet(form.strategies, saved.strategies)) patch.strategies = form.strategies
  return patch
}
