import { request } from './client.ts'
import type {
  ListPromptsParams,
  OptionsResponse,
  Prompt,
  PromptCreate,
  PromptList,
  PromptUpdate,
  PromptVersion,
  RefineRequest,
} from './types.ts'

export const getOptions = (signal?: AbortSignal) =>
  request<OptionsResponse>('/options', { signal })

export const listPrompts = (params: ListPromptsParams, signal?: AbortSignal) =>
  request<PromptList>('/prompts', { query: { ...params }, signal })

export const getPrompt = (id: string, signal?: AbortSignal) =>
  request<Prompt>(`/prompts/${encodeURIComponent(id)}`, { signal })

export const createPrompt = (body: PromptCreate) =>
  request<Prompt>('/prompts', { method: 'POST', body })

export const updatePrompt = (id: string, body: PromptUpdate) =>
  request<Prompt>(`/prompts/${encodeURIComponent(id)}`, { method: 'PATCH', body })

export const deletePrompt = (id: string) =>
  request<void>(`/prompts/${encodeURIComponent(id)}`, { method: 'DELETE' })

export const refinePromptById = (id: string, body: RefineRequest) =>
  request<PromptVersion>(`/prompts/${encodeURIComponent(id)}/refine`, { method: 'POST', body })
