import { create } from 'zustand';

interface OCRJob {
  id: string;
  fileName: string;
  fileSize: number;
  fileUrl: string;
  totalPages: number;
  uploadedAt: string;
  language: string;
  selectedEngine: string | null;
  extractionStatus: 'idle' | 'processing' | 'completed' | 'error';
  extractionProgress: number;
  extractedText: string;
  confidence: number;
  pageTexts?: Record<number, string>;
  pageConfidences?: Record<number, number>;
  extractionTimeSec?: number;
  downloadUrls?: {
    default?: string;
    original?: string;
    translated?: string;
  };
}

interface AppStore {
  // Job management
  currentJob: OCRJob | null;
  jobs: OCRJob[];
  setCurrentJob: (job: OCRJob | null) => void;
  addJob: (job: OCRJob) => void;
  updateJob: (id: string, updates: Partial<OCRJob>) => void;
  
  // Settings
  selectedEngine: string | null;
  setSelectedEngine: (engine: string) => void;
  selectedLanguage: string;
  setSelectedLanguage: (language: string) => void;
  
  // UI state
  isLoading: boolean;
  setIsLoading: (loading: boolean) => void;
  darkMode: boolean;
  setDarkMode: (dark: boolean) => void;
  runtimeLogs: string[];
  addRuntimeLog: (line: string) => void;
  clearRuntimeLogs: () => void;
  wsConnected: boolean;
  setWsConnected: (connected: boolean) => void;
}

export const useAppStore = create<AppStore>((set) => ({
  currentJob: null,
  jobs: [],
  selectedEngine: null,
  selectedLanguage: 'en',
  isLoading: false,
  darkMode: false,
  runtimeLogs: [],
  wsConnected: false,
  
  setCurrentJob: (job) => set({ currentJob: job }),
  
  addJob: (job) => set((state) => ({
    jobs: [job, ...state.jobs],
    currentJob: job,
  })),
  
  updateJob: (id, updates) => set((state) => ({
    jobs: state.jobs.map((job) =>
      job.id === id ? { ...job, ...updates } : job
    ),
    currentJob:
      state.currentJob?.id === id
        ? { ...state.currentJob, ...updates }
        : state.currentJob,
  })),
  
  setSelectedEngine: (engine) => set({ selectedEngine: engine }),
  setSelectedLanguage: (language) => set({ selectedLanguage: language }),
  
  setIsLoading: (loading) => set({ isLoading: loading }),
  
  setDarkMode: (dark) => set({ darkMode: dark }),
  addRuntimeLog: (line) =>
    set((state) => ({
      runtimeLogs: [...state.runtimeLogs.slice(-199), line],
    })),
  clearRuntimeLogs: () => set({ runtimeLogs: [] }),
  setWsConnected: (connected) => set({ wsConnected: connected }),
}));
