/**
 * Zustand stores for client-side state management.
 */

import { create } from "zustand";

// Editor state for Monaco editor content
interface EditorState {
  code: string;
  language: string;
  setCode: (code: string) => void;
  setLanguage: (language: string) => void;
  reset: () => void;
}

export const useEditorStore = create<EditorState>((set) => ({
  code: "",
  language: "python",
  setCode: (code) => set({ code }),
  setLanguage: (language) => set({ language }),
  reset: () => set({ code: "", language: "python" }),
}));

// Tutor panel state
interface TutorState {
  isOpen: boolean;
  conversationId: string | null;
  open: () => void;
  close: () => void;
  toggle: () => void;
  setConversationId: (id: string | null) => void;
}

export const useTutorStore = create<TutorState>((set) => ({
  isOpen: false,
  conversationId: null,
  open: () => set({ isOpen: true }),
  close: () => set({ isOpen: false }),
  toggle: () => set((state) => ({ isOpen: !state.isOpen })),
  setConversationId: (id) => set({ conversationId: id }),
}));
