// Shapes mirror the backend's Pydantic models (api/src/api/controllers/).

export interface OptionItem {
  code: string
  label: string
}

export interface TargetModelItem extends OptionItem {
  provider: string
}

export interface OptionsResponse {
  task_types: OptionItem[]
  target_models: TargetModelItem[]
  strategies: OptionItem[]
  defaults: {
    task_type: string | null
    target_model: string | null
    strategies: string[]
  }
  limits: {
    max_instruction_chars: number
    max_title_chars: number
    max_note_chars: number
    max_content_chars: number
    max_files: number
    max_file_bytes: number
    file_extensions: string[]
  }
}

export interface ContextFile {
  id: string
  name: string
  size: number
  type: string
  created_at: string
}

export interface PromptVersion {
  n: number
  source: string
  summary: string
  task_type: OptionItem
  target_model: OptionItem
  strategies: OptionItem[]
  restored_from: number | null
  char_count: number
  created_at: string
  content: string
}

export interface Prompt {
  id: string
  title: string
  /** The latest version's values; null until the first refine. */
  task_type: OptionItem | null
  target_model: OptionItem | null
  strategies: OptionItem[]
  files: ContextFile[]
  latest_version: PromptVersion | null
  version_count: number
  created_at: string
  updated_at: string
}

export interface PromptSummary {
  id: string
  title: string
  task_type: OptionItem | null
  target_model: OptionItem | null
  version_count: number
  snippet: string
  updated_at: string
}

export interface PromptList {
  items: PromptSummary[]
  total: number
  next_cursor: string | null
}

export interface PromptCreate {
  title?: string
  strategies?: string[]
}

/** Partial update: omitted fields stay unchanged; null is rejected by the API. */
export type PromptUpdate = PromptCreate

export interface ListPromptsParams {
  q?: string
  task_type?: string
  limit?: number
  cursor?: string
}

/** Body of POST /prompts/{id}/refine. Without versions the prompt is generated from `instruction`; with versions it is revised. */
export interface RefineRequest {
  instruction: string
  /** Option codes chosen for this refine; the API falls back to the latest version, then the defaults. */
  task_type?: string | null
  target_model?: string | null
  /** Refined prompt text to revise (the output currently shown); sent only when versions exist. */
  current_prompt?: string | null
  /** Latest version number the client has seen; the API answers 409 if it is no longer the latest. */
  base_version?: number | null
}
