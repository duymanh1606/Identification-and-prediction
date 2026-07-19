// lib/store.tsx
'use client';

import React, { createContext, useContext, useReducer, useCallback, useRef, ReactNode } from 'react';
import { TaskStatus, AnalysisResult, uploadVideo, getTaskStatus, getAnalysisResult } from './api';

// ─── Types ────────────────────────────────────────────────────────────────────
export type ActiveTab = 'uploader' | 'dashboard';

export interface AppState {
  activeTab: ActiveTab;
  selectedFile: File | null;
  taskId: string | null;
  taskStatus: TaskStatus;
  taskProgress: number;
  taskMessage: string;
  analysisResult: AnalysisResult | null;
  isUploading: boolean;
  isLoadingResult: boolean;
  error: string | null;
}

// ─── Actions ──────────────────────────────────────────────────────────────────
type Action =
  | { type: 'SET_TAB'; tab: ActiveTab }
  | { type: 'SET_FILE'; file: File | null }
  | { type: 'UPLOAD_START' }
  | { type: 'UPLOAD_SUCCESS'; taskId: string }
  | { type: 'UPLOAD_FAIL'; error: string }
  | { type: 'STATUS_UPDATE'; status: TaskStatus; progress: number; message: string }
  | { type: 'RESULT_LOADING' }
  | { type: 'RESULT_SUCCESS'; result: AnalysisResult }
  | { type: 'RESULT_FAIL'; error: string }
  | { type: 'RESET' };

// ─── Initial state ────────────────────────────────────────────────────────────
const initialState: AppState = {
  activeTab: 'uploader',
  selectedFile: null,
  taskId: null,
  taskStatus: 'idle',
  taskProgress: 0,
  taskMessage: '',
  analysisResult: null,
  isUploading: false,
  isLoadingResult: false,
  error: null,
};

// ─── Reducer ──────────────────────────────────────────────────────────────────
function reducer(state: AppState, action: Action): AppState {
  switch (action.type) {
    case 'SET_TAB':
      return { ...state, activeTab: action.tab };
    case 'SET_FILE':
      return { ...state, selectedFile: action.file, error: null };
    case 'UPLOAD_START':
      return { ...state, isUploading: true, error: null, taskStatus: 'idle' };
    case 'UPLOAD_SUCCESS':
      return { ...state, isUploading: false, taskId: action.taskId, taskStatus: 'pending', taskProgress: 0 };
    case 'UPLOAD_FAIL':
      return { ...state, isUploading: false, error: action.error };
    case 'STATUS_UPDATE':
      return { ...state, taskStatus: action.status, taskProgress: action.progress, taskMessage: action.message };
    case 'RESULT_LOADING':
      return { ...state, isLoadingResult: true };
    case 'RESULT_SUCCESS':
      return { ...state, isLoadingResult: false, analysisResult: action.result, activeTab: 'dashboard' };
    case 'RESULT_FAIL':
      return { ...state, isLoadingResult: false, error: action.error };
    case 'RESET':
      return { ...initialState };
    default:
      return state;
  }
}

// ─── Context ──────────────────────────────────────────────────────────────────
interface AppContextValue {
  state: AppState;
  dispatch: React.Dispatch<Action>;
  startAnalysis: () => Promise<void>;
  resetAll: () => void;
}

const AppContext = createContext<AppContextValue | null>(null);

export function AppProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(reducer, initialState);
  const pollingRef = useRef<NodeJS.Timeout | null>(null);

  const stopPolling = useCallback(() => {
    if (pollingRef.current) {
      clearInterval(pollingRef.current);
      pollingRef.current = null;
    }
  }, []);

  const startPolling = useCallback((taskId: string) => {
    stopPolling();
    pollingRef.current = setInterval(async () => {
      try {
        const statusRes = await getTaskStatus(taskId);
        dispatch({
          type: 'STATUS_UPDATE',
          status: statusRes.status,
          progress: statusRes.progress,
          message: statusRes.message,
        });

        if (statusRes.status === 'completed') {
          stopPolling();
          dispatch({ type: 'RESULT_LOADING' });
          try {
            const result = await getAnalysisResult(taskId);
            dispatch({ type: 'RESULT_SUCCESS', result });
          } catch {
            dispatch({ type: 'RESULT_FAIL', error: 'Không thể tải dữ liệu phân tích.' });
          }
        } else if (statusRes.status === 'failed') {
          stopPolling();
          dispatch({ type: 'STATUS_UPDATE', status: 'failed', progress: 0, message: 'Xử lý thất bại.' });
        }
      } catch {
        stopPolling();
        dispatch({ type: 'RESULT_FAIL', error: 'Mất kết nối với máy chủ.' });
      }
    }, 2000);
  }, [stopPolling]);

  const startAnalysis = useCallback(async () => {
    if (!state.selectedFile) return;
    dispatch({ type: 'UPLOAD_START' });
    try {
      const res = await uploadVideo(state.selectedFile);
      if (res.success) {
        dispatch({ type: 'UPLOAD_SUCCESS', taskId: res.task_id });
        startPolling(res.task_id);
      } else {
        dispatch({ type: 'UPLOAD_FAIL', error: 'Upload thất bại. Vui lòng thử lại.' });
      }
    } catch {
      dispatch({ type: 'UPLOAD_FAIL', error: 'Không thể kết nối đến máy chủ.' });
    }
  }, [state.selectedFile, startPolling]);

  const resetAll = useCallback(() => {
    stopPolling();
    dispatch({ type: 'RESET' });
  }, [stopPolling]);

  return (
    <AppContext.Provider value={{ state, dispatch, startAnalysis, resetAll }}>
      {children}
    </AppContext.Provider>
  );
}

export function useAppStore() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error('useAppStore must be used within AppProvider');
  return ctx;
}
