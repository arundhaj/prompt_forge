import { createContext, useContext } from 'react'

/** DOM node inside the top bar where a page may portal its own controls (e.g. the title field). */
export const TopBarSlotContext = createContext<HTMLElement | null>(null)

export const useTopBarSlot = () => useContext(TopBarSlotContext)
