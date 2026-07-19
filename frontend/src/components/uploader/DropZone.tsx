// components/uploader/DropZone.tsx
'use client';

import { useCallback, useState, useRef } from 'react';
import { Upload, FileVideo, X, CheckCircle, AlertCircle, Zap } from 'lucide-react';
import { useAppStore } from '@/lib/store';
import clsx from 'clsx';

const ACCEPTED_FORMATS = ['.mp4', '.avi', '.mov', '.mkv'];
const MAX_SIZE_MB = 500;
const MAX_SIZE_BYTES = MAX_SIZE_MB * 1024 * 1024;

function formatFileSize(bytes: number): string {
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function DropZone() {
  const { state, dispatch, startAnalysis } = useAppStore();
  const [isDragOver, setIsDragOver] = useState(false);
  const [validationError, setValidationError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const validateFile = (file: File): string | null => {
    const ext = '.' + file.name.split('.').pop()?.toLowerCase();
    if (!ACCEPTED_FORMATS.includes(ext)) {
      return `Định dạng không hỗ trợ. Chỉ chấp nhận: ${ACCEPTED_FORMATS.join(', ')}`;
    }
    if (file.size > MAX_SIZE_BYTES) {
      return `File quá lớn. Kích thước tối đa: ${MAX_SIZE_MB}MB`;
    }
    return null;
  };

  const handleFile = useCallback((file: File) => {
    setValidationError(null);
    const err = validateFile(file);
    if (err) {
      setValidationError(err);
      return;
    }
    dispatch({ type: 'SET_FILE', file });
  }, [dispatch]);

  const onDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(false);
    const file = e.dataTransfer.files[0];
    if (file) handleFile(file);
  }, [handleFile]);

  const onDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(true);
  }, []);

  const onDragLeave = useCallback(() => {
    setIsDragOver(false);
  }, []);

  const onInputChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) handleFile(file);
  }, [handleFile]);

  const clearFile = () => {
    dispatch({ type: 'SET_FILE', file: null });
    setValidationError(null);
    if (inputRef.current) inputRef.current.value = '';
  };

  const canUpload = !!state.selectedFile && !state.isUploading && state.taskStatus === 'idle';
  const isProcessing = state.isUploading || ['pending','counting','predicting'].includes(state.taskStatus);

  return (
    <div className="space-y-5">
      {/* Drop Zone Area */}
      <div
        onDrop={onDrop}
        onDragOver={onDragOver}
        onDragLeave={onDragLeave}
        onClick={() => !state.selectedFile && !isProcessing && inputRef.current?.click()}
        className={clsx(
          'relative rounded-2xl transition-all duration-300 cursor-pointer overflow-hidden',
          isDragOver ? 'dropzone-active scale-[1.01]' : '',
          state.selectedFile ? 'cursor-default' : 'hover:border-cyan-500/40',
          isProcessing ? 'cursor-not-allowed opacity-60' : ''
        )}
        style={{
          border: `2px dashed ${isDragOver ? 'rgba(0,245,255,0.6)' : state.selectedFile ? 'rgba(0,245,255,0.3)' : 'rgba(255,255,255,0.1)'}`,
          background: isDragOver
            ? 'rgba(0,245,255,0.05)'
            : state.selectedFile
            ? 'rgba(0,245,255,0.03)'
            : 'rgba(13,21,38,0.4)',
          minHeight: '220px',
        }}
      >
        {/* Background grid effect */}
        <div className="absolute inset-0 opacity-30"
          style={{
            backgroundImage: 'linear-gradient(rgba(0,245,255,0.03) 1px, transparent 1px), linear-gradient(90deg, rgba(0,245,255,0.03) 1px, transparent 1px)',
            backgroundSize: '30px 30px',
          }} />

        <input
          ref={inputRef}
          type="file"
          accept={ACCEPTED_FORMATS.join(',')}
          onChange={onInputChange}
          className="hidden"
          disabled={isProcessing}
        />

        <div className="relative z-10 flex flex-col items-center justify-center p-10 text-center min-h-[220px]">
          {!state.selectedFile ? (
            <>
              {/* Upload icon with glow */}
              <div className="relative mb-5">
                <div className={clsx(
                  'w-20 h-20 rounded-2xl flex items-center justify-center transition-all duration-300',
                  isDragOver ? 'scale-110' : ''
                )}
                  style={{
                    background: isDragOver
                      ? 'linear-gradient(135deg, rgba(0,245,255,0.2), rgba(0,128,255,0.15))'
                      : 'linear-gradient(135deg, rgba(255,255,255,0.06), rgba(255,255,255,0.03))',
                    border: `1px solid ${isDragOver ? 'rgba(0,245,255,0.4)' : 'rgba(255,255,255,0.08)'}`,
                    boxShadow: isDragOver ? '0 0 40px rgba(0,245,255,0.2)' : 'none',
                  }}>
                  <Upload className={clsx(
                    'w-9 h-9 transition-all duration-300',
                    isDragOver ? 'text-cyan-300 animate-bounce' : 'text-slate-500'
                  )} />
                </div>
                {isDragOver && (
                  <div className="absolute inset-0 rounded-2xl animate-ping opacity-20"
                    style={{ background: 'rgba(0,245,255,0.3)' }} />
                )}
              </div>

              <h3 className="text-base font-semibold text-slate-300 mb-1">
                {isDragOver ? 'Thả file vào đây!' : 'Kéo thả video vào đây'}
              </h3>
              <p className="text-sm text-slate-600 mb-4">hoặc nhấn để chọn tệp từ máy tính</p>

              <div className="flex items-center gap-2 flex-wrap justify-center">
                {ACCEPTED_FORMATS.map(f => (
                  <span key={f} className="px-2 py-0.5 rounded text-[10px] font-mono text-slate-500"
                    style={{ background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.07)' }}>
                    {f.toUpperCase()}
                  </span>
                ))}
                <span className="text-[10px] text-slate-600">· Tối đa {MAX_SIZE_MB}MB</span>
              </div>
            </>
          ) : (
            /* File selected state */
            <div className="w-full animate-fade-in-up">
              <div className="flex items-center justify-between p-4 rounded-xl mb-3"
                style={{ background: 'rgba(0,245,255,0.06)', border: '1px solid rgba(0,245,255,0.2)' }}>
                <div className="flex items-center gap-4">
                  <div className="w-12 h-12 rounded-xl flex items-center justify-center"
                    style={{ background: 'linear-gradient(135deg, rgba(0,245,255,0.15), rgba(0,128,255,0.1))' }}>
                    <FileVideo className="w-6 h-6 text-cyan-400" />
                  </div>
                  <div className="text-left">
                    <p className="text-sm font-medium text-slate-200 truncate max-w-[280px]">
                      {state.selectedFile.name}
                    </p>
                    <p className="text-xs text-slate-500 font-mono mt-0.5">
                      {formatFileSize(state.selectedFile.size)} · {state.selectedFile.type || 'video/mp4'}
                    </p>
                  </div>
                </div>
                {!isProcessing && (
                  <button onClick={(e) => { e.stopPropagation(); clearFile(); }}
                    className="w-8 h-8 rounded-lg flex items-center justify-center text-slate-500 hover:text-red-400 hover:bg-red-500/10 transition-all">
                    <X className="w-4 h-4" />
                  </button>
                )}
              </div>

              <div className="flex items-center gap-2 justify-center">
                <CheckCircle className="w-4 h-4 text-emerald-500" />
                <span className="text-xs text-emerald-500">File hợp lệ, sẵn sàng phân tích</span>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Validation error */}
      {validationError && (
        <div className="flex items-center gap-2 p-3 rounded-xl animate-fade-in-up"
          style={{ background: 'rgba(239,68,68,0.08)', border: '1px solid rgba(239,68,68,0.25)' }}>
          <AlertCircle className="w-4 h-4 text-red-400 flex-shrink-0" />
          <p className="text-xs text-red-400">{validationError}</p>
        </div>
      )}

      {/* API error */}
      {state.error && (
        <div className="flex items-center gap-2 p-3 rounded-xl animate-fade-in-up"
          style={{ background: 'rgba(239,68,68,0.08)', border: '1px solid rgba(239,68,68,0.25)' }}>
          <AlertCircle className="w-4 h-4 text-red-400 flex-shrink-0" />
          <p className="text-xs text-red-400">{state.error}</p>
        </div>
      )}

      {/* Start analysis button */}
      <button
        onClick={startAnalysis}
        disabled={!canUpload}
        className={clsx(
          'w-full py-4 rounded-xl font-semibold text-sm flex items-center justify-center gap-2.5 transition-all duration-300',
          canUpload
            ? 'btn-primary cursor-pointer'
            : 'cursor-not-allowed opacity-40 text-slate-600 border border-white/10'
        )}
        style={canUpload ? { fontFamily: 'var(--font-display)', letterSpacing: '0.08em' } : {}}
      >
        {state.isUploading ? (
          <>
            <span className="w-4 h-4 border-2 border-cyan-400/30 border-t-cyan-400 rounded-full animate-spin" />
            <span>Đang tải lên...</span>
          </>
        ) : (
          <>
            <Zap className="w-4 h-4" />
            <span>BẮT ĐẦU PHÂN TÍCH</span>
          </>
        )}
      </button>
    </div>
  );
}
