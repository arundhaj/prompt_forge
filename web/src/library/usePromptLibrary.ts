import { useCallback, useEffect, useRef, useState } from 'react'
import { ApiError, isAbortError } from '../api/client.ts'
import { deletePrompt, listPrompts } from '../api/endpoints.ts'
import type { PromptSummary } from '../api/types.ts'
import { useNotify } from '../notify/NotifyContext.ts'
import { useDebouncedValue } from './useDebouncedValue.ts'

const PAGE_SIZE = 20

export function usePromptLibrary() {
  const { notify, notifyError } = useNotify()
  const [search, setSearch] = useState('')
  const [taskType, setTaskType] = useState('')
  const q = useDebouncedValue(search.trim(), 300)

  const [items, setItems] = useState<PromptSummary[]>([])
  const [total, setTotal] = useState(0)
  const [nextCursor, setNextCursor] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [loadingMore, setLoadingMore] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [reloadCount, setReloadCount] = useState(0)
  const moreController = useRef<AbortController | null>(null)

  // First page, re-fetched whenever the filters change.
  useEffect(() => {
    const controller = new AbortController()
    moreController.current?.abort()
    setLoading(true)
    setError(null)
    listPrompts({ q, task_type: taskType, limit: PAGE_SIZE }, controller.signal)
      .then((page) => {
        setItems(page.items)
        setTotal(page.total)
        setNextCursor(page.next_cursor)
        setLoading(false)
      })
      .catch((e: unknown) => {
        if (isAbortError(e)) return
        setError(e instanceof Error ? e.message : 'Could not load prompts')
        notifyError(e)
        setLoading(false)
      })
    return () => controller.abort()
  }, [q, taskType, reloadCount, notifyError])

  const loadMore = useCallback(async () => {
    if (!nextCursor || loadingMore) return
    const controller = new AbortController()
    moreController.current = controller
    setLoadingMore(true)
    try {
      const page = await listPrompts({ q, task_type: taskType, limit: PAGE_SIZE, cursor: nextCursor }, controller.signal)
      setItems((prev) => [...prev, ...page.items.filter((p) => !prev.some((x) => x.id === p.id))])
      setTotal(page.total)
      setNextCursor(page.next_cursor)
    } catch (e) {
      if (!isAbortError(e)) notifyError(e)
    } finally {
      setLoadingMore(false)
    }
  }, [nextCursor, loadingMore, q, taskType, notifyError])

  /** Deletes a prompt; a 404 means it is already gone, so the row is removed either way. */
  const remove = useCallback(
    async (prompt: PromptSummary): Promise<boolean> => {
      try {
        await deletePrompt(prompt.id)
      } catch (e) {
        if (!(e instanceof ApiError && e.isNotFound)) {
          notifyError(e)
          return false
        }
      }
      setItems((prev) => prev.filter((p) => p.id !== prompt.id))
      setTotal((n) => Math.max(0, n - 1))
      notify(`Deleted "${prompt.title}"`, 'success')
      return true
    },
    [notify, notifyError],
  )

  return {
    search,
    setSearch,
    taskType,
    setTaskType,
    items,
    total,
    hasMore: nextCursor !== null,
    loading,
    loadingMore,
    error,
    loadMore,
    remove,
    reload: () => setReloadCount((n) => n + 1),
    filtered: q !== '' || taskType !== '',
  }
}
