import { create } from "zustand";

/**
 * État d'interface partagé entre la coquille de l'application,
 * la barre latérale et le mode scène.
 */
interface UiState {
  isPresentation: boolean;
  setPresentation: (value: boolean) => void;
  togglePresentation: () => void;
}

export const useUiStore = create<UiState>((set) => ({
  isPresentation: false,
  setPresentation: (isPresentation) => set({ isPresentation }),
  togglePresentation: () => set((state) => ({ isPresentation: !state.isPresentation })),
}));
