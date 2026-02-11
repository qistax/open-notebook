import { create } from 'zustand'
import { persist } from 'zustand/middleware'

interface SidebarState {
  isCollapsed: boolean
  isExpertMode: boolean
  toggleCollapse: () => void
  setCollapsed: (collapsed: boolean) => void
  toggleExpertMode: () => void
  setExpertMode: (expert: boolean) => void
}

export const useSidebarStore = create<SidebarState>()(
  persist(
    (set) => ({
      isCollapsed: false,
      isExpertMode: false,
      toggleCollapse: () => set((state) => ({ isCollapsed: !state.isCollapsed })),
      setCollapsed: (collapsed) => set({ isCollapsed: collapsed }),
      toggleExpertMode: () => set((state) => ({ isExpertMode: !state.isExpertMode })),
      setExpertMode: (expert) => set({ isExpertMode: expert }),
    }),
    {
      name: 'sidebar-storage',
    }
  )
)