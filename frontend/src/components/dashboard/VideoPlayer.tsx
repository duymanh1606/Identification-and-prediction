// components/dashboard/VideoPlayer.tsx
'use client';

import { useRef, useState, useEffect } from 'react';
import { Play, Pause, RotateCcw, Volume2, VolumeX, Maximize2, Film } from 'lucide-react';
import clsx from 'clsx';

interface VideoPlayerProps {
  src: string;
}

export default function VideoPlayer({ src }: VideoPlayerProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [isMuted, setIsMuted] = useState(true);
  const [progress, setProgress] = useState(0);
  const [duration, setDuration] = useState(0);
  const [currentTime, setCurrentTime] = useState(0);
  const [isLoaded, setIsLoaded] = useState(false);
  const [isHovered, setIsHovered] = useState(false);

  const formatTime = (s: number) => {
    const m = Math.floor(s / 60);
    const sec = Math.floor(s % 60);
    return `${String(m).padStart(2, '0')}:${String(sec).padStart(2, '0')}`;
  };

  useEffect(() => {
    const video = videoRef.current;
    if (!video) return;

    const onTimeUpdate = () => {
      setCurrentTime(video.currentTime);
      setProgress(video.duration ? (video.currentTime / video.duration) * 100 : 0);
    };
    const onLoaded = () => {
      setDuration(video.duration);
      setIsLoaded(true);
    };
    const onEnded = () => setIsPlaying(false);

    video.addEventListener('timeupdate', onTimeUpdate);
    video.addEventListener('loadedmetadata', onLoaded);
    video.addEventListener('ended', onEnded);
    return () => {
      video.removeEventListener('timeupdate', onTimeUpdate);
      video.removeEventListener('loadedmetadata', onLoaded);
      video.removeEventListener('ended', onEnded);
    };
  }, [src]);

  const handlePlay = () => {
    const v = videoRef.current;
    if (!v) return;
    if (isPlaying) { v.pause(); setIsPlaying(false); }
    else { v.play(); setIsPlaying(true); }
  };

  const handleReset = () => {
    const v = videoRef.current;
    if (!v) return;
    v.currentTime = 0;
    v.pause();
    setIsPlaying(false);
    setProgress(0);
  };

  const handleMute = () => {
    const v = videoRef.current;
    if (!v) return;
    v.muted = !isMuted;
    setIsMuted(!isMuted);
  };

  const handleSeek = (e: React.MouseEvent<HTMLDivElement>) => {
    const v = videoRef.current;
    if (!v || !isLoaded) return;
    const rect = e.currentTarget.getBoundingClientRect();
    const ratio = (e.clientX - rect.left) / rect.width;
    v.currentTime = ratio * v.duration;
  };

  const handleFullscreen = () => {
    const v = videoRef.current;
    if (!v) return;
    if (document.fullscreenElement) document.exitFullscreen();
    else v.requestFullscreen?.();
  };

  return (
    <div className="glass-card overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3"
        style={{ borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
        <div className="flex items-center gap-2">
          <Film className="w-4 h-4 text-cyan-500" />
          <span className="text-xs font-semibold text-slate-300" style={{ fontFamily: 'var(--font-display)', letterSpacing: '0.05em' }}>
            VIDEO KẾT QUẢ
          </span>
        </div>
        <div className="flex items-center gap-1.5 px-2 py-0.5 rounded-full"
          style={{ background: 'rgba(16,185,129,0.1)', border: '1px solid rgba(16,185,129,0.25)' }}>
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
          <span className="text-[10px] text-emerald-500 font-mono">AI PROCESSED</span>
        </div>
      </div>

      {/* Video area */}
      <div
        className="relative bg-black group"
        style={{ aspectRatio: '16/9' }}
        onMouseEnter={() => setIsHovered(true)}
        onMouseLeave={() => setIsHovered(false)}
      >
        <video
          ref={videoRef}
          src={src}
          className="w-full h-full object-contain"
          muted={isMuted}
          playsInline
          preload="metadata"
        />

        {/* Overlay for click to play */}
        {!isPlaying && isLoaded && (
          <div
            onClick={handlePlay}
            className="absolute inset-0 flex items-center justify-center cursor-pointer bg-black/20 transition-opacity"
          >
            <div className="w-16 h-16 rounded-full flex items-center justify-center transition-all hover:scale-110"
              style={{
                background: 'rgba(0,245,255,0.15)',
                border: '2px solid rgba(0,245,255,0.5)',
                backdropFilter: 'blur(4px)',
              }}>
              <Play className="w-7 h-7 text-cyan-300 ml-1" />
            </div>
          </div>
        )}

        {/* Bounding box decoration (visual hint that AI processed) */}
        <div className={clsx(
          'absolute top-3 left-3 transition-opacity duration-300',
          isHovered ? 'opacity-100' : 'opacity-0'
        )}>
          <div className="px-2 py-1 rounded text-[9px] font-mono text-cyan-400"
            style={{ background: 'rgba(0,245,255,0.1)', border: '1px solid rgba(0,245,255,0.25)' }}>
            YOLOv8 Detection
          </div>
        </div>
      </div>

      {/* Controls */}
      <div className="px-4 py-3 space-y-3">
        {/* Seek bar */}
        <div className="flex items-center gap-2">
          <span className="text-[10px] font-mono text-slate-600 w-8 text-right">{formatTime(currentTime)}</span>
          <div
            className="flex-1 h-1.5 rounded-full cursor-pointer relative overflow-hidden"
            style={{ background: 'rgba(255,255,255,0.07)' }}
            onClick={handleSeek}
          >
            <div className="absolute left-0 top-0 h-full rounded-full transition-all duration-100"
              style={{
                width: `${progress}%`,
                background: 'linear-gradient(90deg, #00f5ff, #0080ff)',
              }} />
          </div>
          <span className="text-[10px] font-mono text-slate-600 w-8">{formatTime(duration)}</span>
        </div>

        {/* Buttons */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            {/* Play/Pause */}
            <button
              onClick={handlePlay}
              disabled={!isLoaded}
              className={clsx(
                'flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold transition-all',
                isLoaded
                  ? 'btn-primary'
                  : 'bg-white/5 text-slate-600 cursor-not-allowed'
              )}
              style={isLoaded ? { fontFamily: 'var(--font-display)', letterSpacing: '0.05em' } : {}}
            >
              {isPlaying ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
              {isPlaying ? 'Tạm dừng' : 'Phát'}
            </button>

            {/* Reset */}
            <button
              onClick={handleReset}
              disabled={!isLoaded}
              className={clsx(
                'w-9 h-9 rounded-xl flex items-center justify-center transition-all',
                isLoaded
                  ? 'text-slate-500 hover:text-slate-300 hover:bg-white/8'
                  : 'text-slate-700 cursor-not-allowed'
              )}
            >
              <RotateCcw className="w-4 h-4" />
            </button>
          </div>

          <div className="flex items-center gap-2">
            {/* Mute */}
            <button
              onClick={handleMute}
              className="w-9 h-9 rounded-xl flex items-center justify-center text-slate-500 hover:text-slate-300 hover:bg-white/8 transition-all"
            >
              {isMuted ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
            </button>

            {/* Fullscreen */}
            <button
              onClick={handleFullscreen}
              className="w-9 h-9 rounded-xl flex items-center justify-center text-slate-500 hover:text-slate-300 hover:bg-white/8 transition-all"
            >
              <Maximize2 className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
