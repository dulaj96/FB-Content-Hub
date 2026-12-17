import React, { useState, useEffect, useRef, useMemo } from 'react';
import { 
  Cpu, Gamepad2, Cat, Film, BookOpen, Code2, GraduationCap, 
  HeartHandshake, Sparkles, Download, Copy, Check, ExternalLink, 
  RefreshCw, Layers, Calendar, Clock, Trash2, Video
} from 'lucide-react';

const API_BASE = 'http://localhost:8001';

const ICON_MAP = {
  Cpu, Gamepad2, Cat, Film, BookOpen, Code2, GraduationCap, HeartHandshake
};

export default function App() {
  const [pages, setPages] = useState([]);
  const [selectedPage, setSelectedPage] = useState('all');
  const [posts, setPosts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [generatingId, setGeneratingId] = useState(null);
  const [generatingVideo, setGeneratingVideo] = useState(false);
  const [showDubModal, setShowDubModal] = useState(false);
  const [dubUrl, setDubUrl] = useState('');
  const [dubFile, setDubFile] = useState(null);
  const [dubFilePreviewUrl, setDubFilePreviewUrl] = useState(null);
  const [dubCropWatermarks, setDubCropWatermarks] = useState(true);
  const [dubCropTop, setDubCropTop] = useState(0);
  const [dubCropBottom, setDubCropBottom] = useState(0);
  const [dubCropSides, setDubCropSides] = useState(5);
  const [dubVoiceVol, setDubVoiceVol] = useState(150);
  const [dubBgmVol, setDubBgmVol] = useState(15);
  const [dubbingVideo, setDubbingVideo] = useState(false);
  const [dubProgress, setDubProgress] = useState({ percent: 0, stage: '' });
  const [dubScriptData, setDubScriptData] = useState(null);
  const [generatingDubScript, setGeneratingDubScript] = useState(false);
  const [lastDubDraft, setLastDubDraft] = useState(null);
  const [showAlevelModal, setShowAlevelModal] = useState(false);
  const [alevelUrl, setAlevelUrl] = useState('');
  const [alevelFile, setAlevelFile] = useState(null);
  const [alevelHook, setAlevelHook] = useState('');
  const [alevelSir, setAlevelSir] = useState('');
  const [alevelRendering, setAlevelRendering] = useState(false);
  const [alevelPreviewUrl, setAlevelPreviewUrl] = useState('');
  const [alevelCropTop, setAlevelCropTop] = useState(0);
  const [alevelCropBottom, setAlevelCropBottom] = useState(0);
  const [alevelCropSides, setAlevelCropSides] = useState(5);
  const [showVideoEditor, setShowVideoEditor] = useState(false);
  const [editorClips, setEditorClips] = useState([]);
  const [editorAudio, setEditorAudio] = useState(null);
  const [editorBgm, setEditorBgm] = useState('auto');
  const [editorBgmVol, setEditorBgmVol] = useState(20);
  const [editorWm, setEditorWm] = useState('LANKAN DIARY');
  const [editorAspect, setEditorAspect] = useState('9:16');
  const [editorRendering, setEditorRendering] = useState(false);
  const [editorOutputUrl, setEditorOutputUrl] = useState('');
  const [editorActiveIdx, setEditorActiveIdx] = useState(0);
  const [editorMuteOriginal, setEditorMuteOriginal] = useState(true);
  const editorAudioRef = useRef(null);
  const editorClipUrls = useMemo(() => editorClips.map(c => URL.createObjectURL(c)), [editorClips]);
  const editorAudioUrl = useMemo(() => (editorAudio ? URL.createObjectURL(editorAudio) : ''), [editorAudio]);
  const [cutRanges, setCutRanges] = useState([]);
  const [wmBlurBox, setWmBlurBox] = useState(null);
  const [cutDraft, setCutDraft] = useState({ start: '0', end: '3' });
  const [dubVideoDuration, setDubVideoDuration] = useState(18);
  const [fetchingScript, setFetchingScript] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [recordedBlob, setRecordedBlob] = useState(null);
  const [recordedUrl, setRecordedUrl] = useState(null);
  const [mediaRecorderObj, setMediaRecorderObj] = useState(null);
  const [dubActiveSegIdx, setDubActiveSegIdx] = useState(0);
  const [coverGeneratingId, setCoverGeneratingId] = useState(null);
  const [showCampusReelModal, setShowCampusReelModal] = useState(false);
  const [campusScriptData, setCampusScriptData] = useState(null);
  const [campusFetching, setCampusFetching] = useState(false);
  const [campusRendering, setCampusRendering] = useState(false);
  const [campusScreenshots, setCampusScreenshots] = useState([]);
  const [campusTopicHint, setCampusTopicHint] = useState('');
  const [deletingId, setDeletingId] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);
  const [copiedKey, setCopiedKey] = useState(null);

  useEffect(() => {
    fetch(`${API_BASE}/api/pages`)
      .then(async res => {
        const data = await res.json().catch(() => null);
        if (!res.ok || !Array.isArray(data)) {
          throw new Error(data?.detail || `Backend API not found on port 8001 (HTTP ${res.status})`);
        }
        setPages(data);
      })
      .catch(err => {
        console.error(err);
        setPages([]);
        setErrorMsg(`FB Content Hub Backend (port 8001) connect වෙන්න බැරි වුණා: ${err.message}`);
      });

    loadPosts('all');
  }, []);

  const loadPosts = (pageId) => {
    setLoading(true);
    fetch(`${API_BASE}/api/posts?page_id=${pageId}`)
      .then(async res => {
        const data = await res.json().catch(() => []);
        if (!res.ok || !Array.isArray(data)) {
          setPosts([]);
        } else {
          setPosts(data);
        }
        setLoading(false);
      })
      .catch(() => {
        setPosts([]);
        setLoading(false);
      });
  };

  const handlePageSelect = (pageId) => {
    setSelectedPage(pageId);
    loadPosts(pageId);
  };

  const handleGenerate = async (pageId) => {
    setGeneratingId(pageId);
    setErrorMsg(null);
    try {
      const res = await fetch(`${API_BASE}/api/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ page_id: pageId })
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data?.detail || `Server error (${res.status})`);
      }
      // If viewing all or currently on the page that generated the post, prepend it
      if (selectedPage === 'all' || selectedPage === pageId) {
        setPosts(prev => [data, ...prev]);
      } else {
        // If user generated from a channel card while viewing another channel, switch to it
        setSelectedPage(pageId);
        loadPosts(pageId);
      }
    } catch (err) {
      setErrorMsg(`Generation failed: ${err.message || err}`);
    } finally {
      setGeneratingId(null);
    }
  };

  const handleGenerateVideo = async (pageId) => {
    setGeneratingVideo(true);
    setErrorMsg(null);
    try {
      const res = await fetch(`${API_BASE}/api/generate-video`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ page_id: pageId })
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data?.detail || `Server error (${res.status})`);
      }
      if (selectedPage === 'all' || selectedPage === pageId) {
        setPosts(prev => [data, ...prev]);
      } else {
        setSelectedPage(pageId);
        loadPosts(pageId);
      }
    } catch (err) {
      setErrorMsg(`Video Reel generation failed: ${err.message || err}`);
    } finally {
      setGeneratingVideo(false);
    }
  };

  const handleGenerateDubScript = async () => {
    if (!dubUrl.trim() && !dubFile) return;
    setFetchingScript(true);
    setErrorMsg(null);
    setDubScriptData(null);
    setRecordedBlob(null);
    setRecordedUrl(null);
    try {
      const formData = new FormData();
      formData.append('url', dubUrl.trim());
      if (dubFile) formData.append('file', dubFile);
      const res = await fetch(`${API_BASE}/api/dub-script`, { method: 'POST', body: formData });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `Server responded ${res.status}`);
      setDubScriptData(data);
      if (!dubFilePreviewUrl && data?.preview_url) {
        setDubFilePreviewUrl(data.preview_url);
      }
    } catch (err) {
      setErrorMsg(`Script generation failed: ${err.message}`);
    } finally {
      setFetchingScript(false);
    }
  };

  const handleStartRecording = async () => {
    setErrorMsg(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mr = new MediaRecorder(stream);
      const chunks = [];
      mr.ondataavailable = (ev) => {
        if (ev.data.size > 0) chunks.push(ev.data);
      };
      mr.onstop = () => {
        const blob = new Blob(chunks, { type: 'audio/webm' });
        setRecordedBlob(blob);
        setRecordedUrl(URL.createObjectURL(blob));
        stream.getTracks().forEach((t) => t.stop());
      };
      mr.start();
      setMediaRecorderObj(mr);
      setIsRecording(true);
      setDubActiveSegIdx(0);
      const vid = document.getElementById('dub-preview-video');
      if (vid) {
        vid.playbackRate = 0.75;
        vid.currentTime = 0;
        vid.play().catch(() => {});
      }
    } catch (err) {
      setErrorMsg(`Microphone access denied: ${err.message}`);
    }
  };

  const handleStopRecording = () => {
    if (mediaRecorderObj && isRecording) {
      mediaRecorderObj.stop();
      setIsRecording(false);
      const vid = document.getElementById('dub-preview-video');
      if (vid) vid.pause();
    }
  };

  const handleRenderCustomVoice = async () => {
    if (!dubScriptData || !recordedBlob) return;
    const jobId = `dub_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`;
    setDubbingVideo(true);
    setDubProgress({ percent: 8, stage: 'Uploading your recorded voice...' });
    setErrorMsg(null);

    const pollTimer = setInterval(async () => {
      try {
        const pr = await fetch(`${API_BASE}/api/dub-progress/${jobId}`);
        if (pr.ok) {
          const pd = await pr.json();
          if (typeof pd.percent === 'number') {
            setDubProgress({ percent: pd.percent, stage: pd.stage || '' });
          }
        }
      } catch {
        // ignore
      }
    }, 1000);

    try {
      const formData = new FormData();
      formData.append('session_dir', dubScriptData.session_dir);
      formData.append('segments_json', JSON.stringify(dubScriptData.segments));
      formData.append('cut_ranges_json', JSON.stringify(cutRanges));
      formData.append('wm_blur_json', JSON.stringify(wmBlurBox));
      formData.append('page_id', selectedPage || 'sinhala-stories');
      formData.append('caption', dubScriptData.caption || '');
      formData.append('hashtags_json', JSON.stringify(dubScriptData.hashtags || []));
      formData.append('video_url', dubScriptData.video_url || '');
      formData.append('crop_top', String(dubCropTop / 100));
      formData.append('crop_bottom', String(dubCropBottom / 100));
      formData.append('crop_sides', String(dubCropSides / 100));
      formData.append('voice_vol', String(dubVoiceVol / 100));
      formData.append('bgm_vol', String(dubBgmVol / 100));
      formData.append('job_id', jobId);
      formData.append('audio', recordedBlob, 'voice.webm');

      const res = await fetch(`${API_BASE}/api/dub-render-custom`, { method: 'POST', body: formData });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `Server responded ${res.status}`);
      setDubProgress({ percent: 100, stage: 'Completed!' });
      setPosts((prev) => [data, ...prev.filter((p) => p.id !== data.id)]);
      setShowDubModal(false);
      setLastDubDraft({
        dubScriptData,
        cutRanges,
        dubCropTop,
        dubCropBottom,
        dubCropSides,
        dubVoiceVol,
        dubBgmVol,
        recordedBlob,
        recordedUrl,
        dubFilePreviewUrl,
      });
      setDubScriptData(null);
      setRecordedBlob(null);
      setRecordedUrl(null);
      setDubUrl('');
      setDubFile(null);
    } catch (err) {
      setErrorMsg(`Custom voice dubbing failed: ${err.message}`);
    } finally {
      clearInterval(pollTimer);
      setDubbingVideo(false);
    }
  };

  const handleDubVideo = async (e) => {
    e.preventDefault();
    if (!dubUrl.trim() && !dubFile) return;
    const jobId = `dub_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`;
    setDubbingVideo(true);
    setDubProgress({ percent: 3, stage: 'Starting dubbing pipeline...' });
    setErrorMsg(null);

    const pollTimer = setInterval(async () => {
      try {
        const pr = await fetch(`${API_BASE}/api/dub-progress/${jobId}`);
        if (pr.ok) {
          const pd = await pr.json();
          if (typeof pd.percent === 'number') {
            setDubProgress({ percent: pd.percent, stage: pd.stage || '' });
          }
        }
      } catch {
        // ignore transient poll errors
      }
    }, 1000);

    try {
      const formData = new FormData();
      formData.append('page_id', 'sinhala-stories');
      formData.append('url', dubUrl.trim());
      formData.append('crop_watermarks', dubCropWatermarks ? 'true' : 'false');
      formData.append('crop_top', String(dubCropTop / 100));
      formData.append('crop_bottom', String(dubCropBottom / 100));
      formData.append('crop_sides', String(dubCropSides / 100));
      formData.append('voice_vol', String(dubVoiceVol / 100));
      formData.append('bgm_vol', String(dubBgmVol / 100));
      formData.append('job_id', jobId);
      if (dubFile) {
        formData.append('file', dubFile);
      }
      const res = await fetch(`${API_BASE}/api/dub-video`, {
        method: 'POST',
        body: formData,
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || `Server responded ${res.status}`);
      }
      setDubProgress({ percent: 100, stage: 'Completed!' });
      setPosts((prev) => [data, ...prev.filter((p) => p.id !== data.id)]);
      setShowDubModal(false);
      setDubUrl('');
      setDubFile(null);
    } catch (err) {
      setErrorMsg(`Video dubbing failed: ${err.message}`);
    } finally {
      clearInterval(pollTimer);
      setDubbingVideo(false);
    }
  };

  const handleGenerateCampusScript = async () => {
    setCampusFetching(true);
    setErrorMsg(null);
    setCampusScriptData(null);
    setRecordedBlob(null);
    setRecordedUrl(null);
    try {
      let res;
      if (campusScreenshots.length > 0) {
        const fd = new FormData();
        fd.append('topic_hint', campusTopicHint);
        campusScreenshots.forEach((f) => fd.append('files', f));
        res = await fetch(`${API_BASE}/api/campus-reel-from-screenshots`, { method: 'POST', body: fd });
      } else {
        res = await fetch(`${API_BASE}/api/campus-reel-script`, { method: 'POST' });
      }
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `Server responded ${res.status}`);
      setCampusScriptData(data);
    } catch (err) {
      setErrorMsg(`Campus script failed: ${err.message}`);
    } finally {
      setCampusFetching(false);
    }
  };

  const handleRenderCampusReel = async () => {
    if (!campusScriptData || !recordedBlob) return;
    setCampusRendering(true);
    setErrorMsg(null);
    try {
      const formData = new FormData();
      formData.append('session_dir', campusScriptData.session_dir);
      formData.append('segments_json', JSON.stringify(campusScriptData.segments));
      formData.append('caption', campusScriptData.caption || '');
      formData.append('hashtags_json', JSON.stringify(campusScriptData.hashtags || []));
      formData.append('source_title', campusScriptData.source_title || '');
      formData.append('source_url', campusScriptData.source_url || '');
      formData.append('voice_vol', String(dubVoiceVol / 100));
      formData.append('bgm_vol', String(dubBgmVol / 100));
      formData.append('audio', recordedBlob, 'campus_voice.webm');

      const res = await fetch(`${API_BASE}/api/campus-reel-render`, { method: 'POST', body: formData });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `Server responded ${res.status}`);
      setPosts((prev) => [data, ...prev.filter((p) => p.id !== data.id)]);
      setShowCampusReelModal(false);
      setCampusScriptData(null);
      setRecordedBlob(null);
      setRecordedUrl(null);
    } catch (err) {
      setErrorMsg(`Campus reel render failed: ${err.message}`);
    } finally {
      setCampusRendering(false);
    }
  };

  const handleGenerateCover = async (postId) => {
    setCoverGeneratingId(postId);
    setErrorMsg(null);
    try {
      const res = await fetch(`${API_BASE}/api/generate-cover`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ post_id: postId }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `Server responded ${res.status}`);
      setPosts((prev) => prev.map((p) => (p.id === postId ? { ...p, cover_url: data.cover_url } : p)));
    } catch (err) {
      setErrorMsg(`Cover generation failed: ${err.message}`);
    } finally {
      setCoverGeneratingId(null);
    }
  };

  const handleDelete = async (postId) => {
    setDeletingId(postId);
    setErrorMsg(null);
    try {
      const res = await fetch(`${API_BASE}/api/posts/${encodeURIComponent(postId)}`, {
        method: 'DELETE',
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data?.detail || `Delete failed (${res.status})`);
      }
      setPosts(prev => prev.filter(p => p.id !== postId));
    } catch (err) {
      setErrorMsg(`Delete failed: ${err.message || err}`);
    } finally {
      setDeletingId(null);
    }
  };

  const copyToClipboard = (text, key) => {
    navigator.clipboard.writeText(text);
    setCopiedKey(key);
    setTimeout(() => setCopiedKey(null), 2000);
  };

  const displayedPosts = (selectedPage === 'all' 
    ? posts 
    : posts.filter(p => p.page_id === selectedPage)
  ).slice().sort((a, b) => (b.created_ts || 0) - (a.created_ts || 0));

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 font-sans">
      {/* Top Navbar */}
      <header className="border-b border-slate-800/80 bg-slate-900/60 backdrop-blur-md sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 h-18 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-cyan-500 to-blue-600 flex items-center justify-between p-2 shadow-lg shadow-cyan-500/20">
              <Sparkles className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-tight bg-gradient-to-r from-white via-slate-200 to-slate-400 bg-clip-text text-transparent">
                FB Content Hub
              </h1>
              <p className="text-xs text-slate-400">High-Organic Reach Scheduler & Post Hub</p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setShowVideoEditor(true)}
              className="flex items-center gap-2 px-4 py-2 rounded-lg bg-gradient-to-r from-fuchsia-600 to-rose-600 hover:from-fuchsia-500 hover:to-rose-500 text-white font-semibold text-sm transition-all shadow-md shadow-fuchsia-600/30"
            >
              <span>🎬</span>
              Video Editor
            </button>
            <a 
              href="https://business.facebook.com/latest/composer" 
              target="_blank" 
              rel="noreferrer"
              className="flex items-center gap-2 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white font-medium text-sm transition-all shadow-md shadow-blue-600/30"
            >
              <ExternalLink className="w-4 h-4" />
              Meta Business Suite
            </a>
          </div>
        </div>
      </header>

      {/* Main Content Area */}
      <main className="max-w-7xl mx-auto px-6 py-8">
        
        {/* Page Filter Tabs */}
        <section className="mb-8">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold tracking-wider text-slate-400 uppercase flex items-center gap-2">
              <Layers className="w-4 h-4 text-cyan-400" />
              Your Facebook Channels ({pages.length})
            </h2>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-3">
            <button
              onClick={() => handlePageSelect('all')}
              className={`p-3 rounded-xl border text-left transition-all ${
                selectedPage === 'all' 
                  ? 'bg-slate-800 border-cyan-500 shadow-md shadow-cyan-500/10' 
                  : 'bg-slate-900/40 border-slate-800 hover:border-slate-700'
              }`}
            >
              <div className="w-7 h-7 rounded-lg bg-slate-800 flex items-center justify-center mb-2 text-slate-300">
                <Layers className="w-4 h-4" />
              </div>
              <div className="font-semibold text-xs text-white">All Pages</div>
              <div className="text-[10px] text-slate-400">Overview</div>
            </button>

            {pages.map(page => {
              const IconComp = ICON_MAP[page.icon] || Cpu;
              return (
                <div
                  key={page.id}
                  role="button"
                  tabIndex={0}
                  onClick={() => handlePageSelect(page.id)}
                  onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') handlePageSelect(page.id); }}
                  className={`p-3 rounded-xl border text-left transition-all relative group cursor-pointer ${
                    selectedPage === page.id 
                      ? 'bg-slate-800 border-cyan-500 shadow-md shadow-cyan-500/10' 
                      : 'bg-slate-900/40 border-slate-800 hover:border-slate-700'
                  }`}
                >
                  <div className={`w-7 h-7 rounded-lg bg-gradient-to-tr ${page.color} flex items-center justify-center mb-2 text-white shadow-sm`}>
                    <IconComp className="w-4 h-4" />
                  </div>
                  <div className="font-semibold text-xs text-white truncate">{page.name}</div>
                  <div className="text-[10px] text-slate-400 truncate">{page.language}</div>

                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      handleGenerate(page.id);
                    }}
                    disabled={generatingId !== null}
                    title="Generate Fresh AI Post Now"
                    className="absolute top-2 right-2 w-6 h-6 rounded-md bg-slate-800 hover:bg-cyan-500/20 text-slate-400 hover:text-cyan-400 flex items-center justify-center transition-all opacity-0 group-hover:opacity-100 disabled:opacity-40"
                  >
                    <RefreshCw className={`w-3 h-3 ${generatingId === page.id ? 'animate-spin text-cyan-400' : ''}`} />
                  </button>
                </div>
              );
            })}
          </div>
        </section>

        {/* Live Generation Status / Error Banners */}
        {(generatingId || generatingVideo) && (
          <div className="mb-6 p-4 rounded-xl bg-cyan-500/10 border border-cyan-500/30 flex items-center gap-3 text-cyan-300 text-sm">
            <RefreshCw className="w-4 h-4 animate-spin shrink-0" />
            <span>
              {generatingVideo ? (
                <>
                  Creating <strong className="text-white">Lankan Diary Video Reel (9:16)</strong> with real photos, Sinhala female voiceover & subtitles... (usually takes 45–90 seconds)
                </>
              ) : (
                <>
                  Fetching latest live article, writing AI post & rendering fresh card for{' '}
                  <strong className="text-white">{pages.find(p => p.id === generatingId)?.name || generatingId}</strong>...
                  (usually takes 10–30 seconds)
                </>
              )}
            </span>
          </div>
        )}

        {errorMsg && (
          <div className="mb-6 p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 flex items-center justify-between gap-3 text-rose-300 text-sm">
            <span>{errorMsg}</span>
            <button onClick={() => setErrorMsg(null)} className="text-xs text-rose-200 hover:text-white underline">
              Dismiss
            </button>
          </div>
        )}

        {/* Selected Channel Quick Action Banner */}
        {selectedPage !== 'all' && (
          <div className="mb-8 p-4 rounded-xl bg-gradient-to-r from-slate-900 via-slate-800/80 to-slate-900 border border-slate-800 flex items-center justify-between">
            <div>
              <span className="text-xs text-cyan-400 font-semibold uppercase tracking-wider">Channel Focus</span>
              <h3 className="text-lg font-bold text-white">
                {pages.find(p => p.id === selectedPage)?.name}
              </h3>
            </div>
            <div className="flex items-center gap-3 flex-wrap">
              {selectedPage === 'campus-hub' && (
                <button
                  onClick={() => { setShowCampusReelModal(true); setErrorMsg(null); }}
                  disabled={generatingId !== null}
                  className="flex items-center gap-2 px-5 py-2.5 rounded-lg bg-gradient-to-r from-emerald-500 to-teal-600 hover:from-emerald-400 hover:to-teal-500 text-white font-semibold text-sm shadow-lg shadow-emerald-500/25 transition-all disabled:opacity-50"
                >
                  <Video className="w-4 h-4" />
                  Create Campus Reel (My Voice)
                </button>
              )}
              {selectedPage === 'a-level-lk' && (
                <button
                  onClick={() => setShowAlevelModal(true)}
                  className="flex items-center gap-2 px-5 py-2.5 rounded-lg bg-gradient-to-r from-amber-500 to-rose-600 hover:from-amber-400 hover:to-rose-500 text-white font-semibold text-sm shadow-lg shadow-rose-500/25 transition-all"
                >
                  <span>🎓</span>
                  Create A/L Clip
                </button>
              )}
              {(selectedPage === 'sinhala-stories' || selectedPage === 'dulaj-tech') && (
                <>
                  <button
                    onClick={() => setShowDubModal(true)}
                    disabled={generatingId !== null || generatingVideo || dubbingVideo}
                    className="flex items-center gap-2 px-5 py-2.5 rounded-lg bg-gradient-to-r from-violet-600 to-fuchsia-600 hover:from-violet-500 hover:to-fuchsia-500 text-white font-semibold text-sm shadow-lg shadow-violet-500/25 transition-all disabled:opacity-50"
                  >
                    <Video className="w-4 h-4" />
                    Dub Video (URL / MP4)
                  </button>
                  {lastDubDraft && (
                    <button
                      type="button"
                      onClick={() => {
                        setDubScriptData(lastDubDraft.dubScriptData);
                        setCutRanges(lastDubDraft.cutRanges || []);
                        setDubCropTop(lastDubDraft.dubCropTop);
                        setDubCropBottom(lastDubDraft.dubCropBottom);
                        setDubCropSides(lastDubDraft.dubCropSides);
                        setDubVoiceVol(lastDubDraft.dubVoiceVol);
                        setDubBgmVol(lastDubDraft.dubBgmVol);
                        setRecordedBlob(lastDubDraft.recordedBlob);
                        setRecordedUrl(lastDubDraft.recordedUrl);
                        setDubFilePreviewUrl(lastDubDraft.dubFilePreviewUrl);
                        setShowDubModal(true);
                      }}
                      className="flex items-center gap-2 px-4 py-2.5 rounded-lg bg-amber-500/20 hover:bg-amber-500/30 text-amber-300 border border-amber-500/40 font-semibold text-sm transition-all"
                    >
                      <span>✏️</span>
                      Edit Last Dub
                    </button>
                  )}
                  <button
                    onClick={() => handleGenerateVideo(selectedPage)}
                    disabled={generatingId !== null || generatingVideo || dubbingVideo}
                    className="flex items-center gap-2 px-5 py-2.5 rounded-lg bg-gradient-to-r from-pink-500 to-rose-600 hover:from-pink-400 hover:to-rose-500 text-white font-semibold text-sm shadow-lg shadow-rose-500/25 transition-all disabled:opacity-50"
                  >
                    <Video className={`w-4 h-4 ${generatingVideo ? 'animate-pulse' : ''}`} />
                    {generatingVideo ? 'Rendering Video Reel...' : 'Generate Video Reel'}
                  </button>
                </>
              )}
              {selectedPage !== 'a-level-lk' && (
                <button
                  onClick={() => handleGenerate(selectedPage)}
                  disabled={generatingId !== null || generatingVideo}
                  className="flex items-center gap-2 px-5 py-2.5 rounded-lg bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-white font-semibold text-sm shadow-lg shadow-cyan-500/25 transition-all disabled:opacity-50"
                >
                  <RefreshCw className={`w-4 h-4 ${generatingId === selectedPage ? 'animate-spin' : ''}`} />
                  {generatingId === selectedPage ? 'Generating Live Post...' : 'Generate Fresh Post'}
                </button>
              )}
            </div>
          </div>
        )}

        {/* Generated Posts Feed Grid */}
        <section>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold tracking-wider text-slate-400 uppercase flex items-center gap-2">
              <Calendar className="w-4 h-4 text-cyan-400" />
              Generated Posts Ready to Publish ({displayedPosts.length})
            </h2>
          </div>

          {loading ? (
            <div className="py-20 text-center text-slate-500 flex flex-col items-center gap-3">
              <RefreshCw className="w-8 h-8 animate-spin text-cyan-500" />
              <p>Loading posts...</p>
            </div>
          ) : displayedPosts.length === 0 ? (
            <div className="py-20 text-center rounded-2xl border border-dashed border-slate-800 bg-slate-900/20">
              <p className="text-slate-400 mb-4">No generated posts yet for this channel.</p>
              <button 
                onClick={() => handleGenerate(selectedPage === 'all' ? 'tech-news' : selectedPage)}
                className="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-cyan-400 text-sm font-semibold transition-all inline-flex items-center gap-2"
              >
                <Sparkles className="w-4 h-4" />
                Generate First Post
              </button>
            </div>
          ) : (
            <div key={selectedPage} className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {displayedPosts.map((post, idx) => (
                <div 
                  key={`${post.id}_${idx}`}
                  className={`rounded-2xl border bg-slate-900/60 overflow-hidden flex flex-col transition-all shadow-xl shadow-black/40 group ${
                    idx === 0 ? 'border-cyan-500/60 ring-1 ring-cyan-500/20' : 'border-slate-800 hover:border-slate-700'
                  }`}
                >
                  {/* Card Header */}
                  <div className="p-4 border-b border-slate-800/80 flex items-center justify-between gap-2 bg-slate-900/80">
                    <div className="flex items-center gap-2 min-w-0">
                      <div className={`w-6 h-6 shrink-0 rounded-md bg-gradient-to-tr ${post.color || 'from-cyan-500 to-blue-500'} flex items-center justify-center text-white text-xs`}>
                        <Sparkles className="w-3.5 h-3.5" />
                      </div>
                      <span className="font-semibold text-sm text-slate-200 truncate">{post.page_name}</span>
                      {idx === 0 && (
                        <span className="shrink-0 px-1.5 py-0.5 rounded bg-cyan-500/20 border border-cyan-500/40 text-cyan-300 text-[10px] font-bold uppercase tracking-wider">
                          Latest
                        </span>
                      )}
                    </div>
                    <div className="shrink-0 flex items-center gap-1 px-2 py-1 rounded-md bg-slate-800/90 border border-slate-700/70 text-[11px] font-medium text-cyan-300">
                      <Clock className="w-3 h-3 text-cyan-400" />
                      <span>{post.created_at}</span>
                    </div>
                  </div>

                  {/* Media Preview Container (Video Reel or Image Card) */}
                  {post.video_url ? (
                    <div className="relative aspect-[9/16] max-h-[520px] bg-black overflow-hidden">
                      <video
                        src={post.video_url}
                        controls
                        playsInline
                        preload="metadata"
                        className="w-full h-full object-contain bg-black"
                      />
                      <div className="absolute top-3 left-3 pointer-events-none flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-rose-600/90 text-white text-[10px] font-bold uppercase tracking-wider shadow-lg">
                        <Video className="w-3 h-3" />
                        Video Reel {post.duration_sec ? `• ${Math.round(post.duration_sec)}s` : ''}
                      </div>
                    </div>
                  ) : post.image_url ? (
                    <div className="relative aspect-[4/5] bg-slate-950 overflow-hidden group/img">
                      <img 
                        src={post.image_url} 
                        alt="Post Image" 
                        className="w-full h-full object-cover transition-transform duration-500 group-hover/img:scale-105"
                      />
                      <div className="absolute inset-0 bg-gradient-to-t from-slate-950/80 via-transparent to-transparent opacity-0 group-hover/img:opacity-100 transition-opacity flex items-end p-4">
                        <a 
                          href={post.image_url} 
                          download={`post_${post.page_id}.png`}
                          target="_blank"
                          rel="noreferrer"
                          className="w-full py-2.5 px-4 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-bold text-xs flex items-center justify-center gap-2 transition-all shadow-lg"
                        >
                          <Download className="w-4 h-4" />
                          Download High-Res Image (1080x1350)
                        </a>
                      </div>
                    </div>
                  ) : (
                    <div className="aspect-[4/5] bg-slate-950/50 flex items-center justify-center text-slate-600 text-xs">
                      No Media Generated
                    </div>
                  )}

                  {/* Caption & First Comment */}
                  <div className="p-5 flex-1 flex flex-col justify-between gap-4">
                    <div>
                      <div className="flex items-center justify-between mb-1.5">
                        <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Post Caption</span>
                        <button
                          onClick={() => copyToClipboard(post.caption, `cap_${post.id}`)}
                          className="text-xs text-cyan-400 hover:text-cyan-300 flex items-center gap-1 transition-colors"
                        >
                          {copiedKey === `cap_${post.id}` ? (
                            <><Check className="w-3 h-3 text-emerald-400" /> Copied!</>
                          ) : (
                            <><Copy className="w-3 h-3" /> Copy Caption</>
                          )}
                        </button>
                      </div>
                      <p className="text-xs text-slate-300 leading-relaxed whitespace-pre-line line-clamp-4 hover:line-clamp-none transition-all cursor-pointer">
                        {post.caption}
                      </p>
                    </div>

                    {post.first_comment && (
                      <div className="p-3 rounded-xl bg-slate-950/70 border border-slate-800/80">
                        <div className="flex items-center justify-between mb-1">
                          <span className="text-[10px] font-bold text-amber-400 uppercase tracking-wider">First Comment Link</span>
                          <button
                            onClick={() => copyToClipboard(post.first_comment, `comm_${post.id}`)}
                            className="text-[11px] text-slate-400 hover:text-white flex items-center gap-1"
                          >
                            {copiedKey === `comm_${post.id}` ? (
                              <><Check className="w-3 h-3 text-emerald-400" /> Copied</>
                            ) : (
                              <><Copy className="w-3 h-3" /> Copy</>
                            )}
                          </button>
                        </div>
                        <p className="text-[11px] text-slate-400 line-clamp-2">
                          {post.first_comment}
                        </p>
                      </div>
                    )}

                    {/* Bottom Action Footer */}
                    <div className="pt-2 border-t border-slate-800/80 flex items-center gap-2">
                      {post.video_url ? (
                        <>
                          <a 
                            href={post.video_url} 
                            download={`lankan_diary_reel_${post.id}.mp4`}
                            target="_blank"
                            rel="noreferrer"
                            className="flex-1 py-2.5 px-3 rounded-lg bg-pink-500/15 hover:bg-pink-500/25 text-pink-300 border border-pink-500/40 font-semibold text-xs flex items-center justify-center gap-2 transition-all shadow-sm"
                          >
                            <Download className="w-3.5 h-3.5" />
                            Download Video (MP4)
                          </a>
                          <button
                            onClick={() => handleGenerateCover(post.id)}
                            disabled={coverGeneratingId === post.id}
                            className="py-2.5 px-3 rounded-lg bg-amber-600/90 hover:bg-amber-500 disabled:opacity-50 text-xs font-semibold text-white transition-colors"
                          >
                            {coverGeneratingId === post.id ? 'Creating...' : '🖼️ Cover'}
                          </button>
                          {post.cover_url && (
                            <a
                              href={post.cover_url}
                              download={`cover_${post.id}.png`}
                              target="_blank"
                              rel="noreferrer"
                              className="py-2.5 px-3 rounded-lg bg-emerald-600/90 hover:bg-emerald-500 text-xs font-semibold text-white flex items-center gap-1 transition-colors"
                            >
                              <Download className="w-3.5 h-3.5" />
                              Cover
                            </a>
                          )}
                        </>
                      ) : post.image_url ? (
                        <a 
                          href={post.image_url} 
                          download={`post_${post.page_id}.png`}
                          target="_blank"
                          rel="noreferrer"
                          className="flex-1 py-2.5 px-3 rounded-lg bg-cyan-500/10 hover:bg-cyan-500/20 text-cyan-400 border border-cyan-500/30 font-semibold text-xs flex items-center justify-center gap-2 transition-all shadow-sm"
                        >
                          <Download className="w-3.5 h-3.5" />
                          Download Post Image
                        </a>
                      ) : null}
                      <button
                        onClick={() => handleDelete(post.id)}
                        disabled={deletingId === post.id}
                        title="Delete post & image from disk (same topic won't regenerate)"
                        className="py-2.5 px-3 rounded-lg bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 hover:text-rose-300 border border-rose-500/30 font-semibold text-xs flex items-center justify-center gap-1.5 transition-all disabled:opacity-50"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                        {deletingId === post.id ? '...' : 'Delete'}
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

      </main>
      {/* Video Dubbing Modal */}
      {showDubModal && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-700 rounded-2xl max-w-5xl w-full max-h-[92vh] overflow-y-auto p-6 shadow-2xl">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-bold text-white flex items-center gap-2">
                <Video className="w-5 h-5 text-fuchsia-400" />
                Sinhala Video Dubber (Lanka Buzz Style)
              </h3>
              <button
                onClick={() => !dubbingVideo && setShowDubModal(false)}
                className="text-slate-400 hover:text-white text-sm"
              >
                ✕
              </button>
            </div>
            <form onSubmit={handleDubVideo} className="grid grid-cols-1 md:grid-cols-2 gap-6 items-stretch">
              <div className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1.5">
                  Viral Video URL (TikTok / YouTube Shorts / IG / FB)
                </label>
                <input
                  type="url"
                  value={dubUrl}
                  onChange={(e) => setDubUrl(e.target.value)}
                  placeholder="https://www.tiktok.com/@.../video/..."
                  className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-fuchsia-500"
                />
              </div>
              <div className="text-center text-xs text-slate-500 font-semibold">— OR —</div>
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1.5">
                  Upload Local MP4 Video
                </label>
                <input
                  type="file"
                  accept="video/mp4,video/*"
                  onChange={(e) => {
                    const f = e.target.files?.[0] || null;
                    setDubFile(f);
                    setDubFilePreviewUrl(f ? URL.createObjectURL(f) : null);
                  }}
                  className="w-full text-xs text-slate-300 file:mr-3 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-slate-800 file:text-fuchsia-300 hover:file:bg-slate-700"
                />
              </div>
              <label className="flex items-center gap-2.5 text-xs text-slate-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={dubCropWatermarks}
                  onChange={(e) => setDubCropWatermarks(e.target.checked)}
                  className="rounded border-slate-600 text-fuchsia-500 focus:ring-0"
                />
                Auto-crop corner logos / TikTok watermarks
              </label>
              {dubFilePreviewUrl && (
                <div className="flex flex-col items-center gap-1.5">
                  <span className="text-[11px] text-slate-400">
                    Live Crop Preview (shaded area will be removed):
                  </span>
                  <div className="relative w-36 h-64 bg-black rounded-xl overflow-hidden border border-slate-700">
                    <video
                      id="dub-preview-video"
                      src={dubFilePreviewUrl}
                      autoPlay
                      loop
                      muted
                      playsInline
                      onLoadedMetadata={(e) => {
                        const d = e.currentTarget.duration;
                        if (d && !isNaN(d)) {
                          setDubVideoDuration(d);
                          setCutDraft({ start: '0', end: Math.min(3, d).toFixed(1) });
                        }
                      }}
                      onTimeUpdate={(e) => {
                        const t = e.currentTarget.currentTime;
                        const hit = cutRanges.find(c => t >= c.start && t < c.end);
                        if (hit) {
                          e.currentTarget.currentTime = hit.end;
                          return;
                        }
                        if (!dubScriptData?.segments?.length) return;
                        const d = e.currentTarget.duration || 30;
                        const idx = Math.min(
                          dubScriptData.segments.length - 1,
                          Math.floor((e.currentTarget.currentTime / d) * dubScriptData.segments.length)
                        );
                        setDubActiveSegIdx(idx);
                      }}
                      className="w-full h-full object-cover"
                    />
                    {dubCropTop > 0 && (
                      <div
                        className="absolute top-0 left-0 right-0 bg-rose-600/55 border-b-2 border-rose-400 pointer-events-none"
                        style={{ height: `${dubCropTop}%` }}
                      />
                    )}
                    {dubCropBottom > 0 && (
                      <div
                        className="absolute bottom-0 left-0 right-0 bg-rose-600/55 border-t-2 border-rose-400 pointer-events-none"
                        style={{ height: `${dubCropBottom}%` }}
                      />
                    )}
                    {dubCropSides > 0 && (
                      <>
                        <div
                          className="absolute top-0 bottom-0 left-0 bg-rose-600/55 border-r-2 border-rose-400 pointer-events-none"
                          style={{ width: `${dubCropSides}%` }}
                        />
                        <div
                          className="absolute top-0 bottom-0 right-0 bg-rose-600/55 border-l-2 border-rose-400 pointer-events-none"
                          style={{ width: `${dubCropSides}%` }}
                        />
                      </>
                    )}
                    {wmBlurBox && (
                      <div
                        onMouseDown={(e) => {
                          e.preventDefault();
                          const parent = e.currentTarget.parentElement.getBoundingClientRect();
                          const startX = e.clientX;
                          const startY = e.clientY;
                          const orig = { ...wmBlurBox };
                          const onMove = (ev) => {
                            const dx = ((ev.clientX - startX) / parent.width) * 100;
                            const dy = ((ev.clientY - startY) / parent.height) * 100;
                            setWmBlurBox(b => ({
                              ...b,
                              x: Math.round(Math.max(0, Math.min(100 - b.w, orig.x + dx))),
                              y: Math.round(Math.max(0, Math.min(100 - b.h, orig.y + dy))),
                            }));
                          };
                          const onUp = () => {
                            window.removeEventListener('mousemove', onMove);
                            window.removeEventListener('mouseup', onUp);
                          };
                          window.addEventListener('mousemove', onMove);
                          window.addEventListener('mouseup', onUp);
                        }}
                        className="absolute border-2 border-dashed border-amber-400 bg-amber-400/25 backdrop-blur-sm cursor-move select-none z-20"
                        style={{
                          left: `${wmBlurBox.x}%`,
                          top: `${wmBlurBox.y}%`,
                          width: `${wmBlurBox.w}%`,
                          height: `${wmBlurBox.h}%`,
                        }}
                      >
                        <div
                          onMouseDown={(e) => {
                            e.stopPropagation();
                            e.preventDefault();
                            const parent = e.currentTarget.parentElement.parentElement.getBoundingClientRect();
                            const startX = e.clientX;
                            const startY = e.clientY;
                            const orig = { ...wmBlurBox };
                            const onMove = (ev) => {
                              const dw = ((ev.clientX - startX) / parent.width) * 100;
                              const dh = ((ev.clientY - startY) / parent.height) * 100;
                              setWmBlurBox(b => ({
                                ...b,
                                w: Math.round(Math.max(8, Math.min(100 - b.x, orig.w + dw))),
                                h: Math.round(Math.max(5, Math.min(100 - b.y, orig.h + dh))),
                              }));
                            };
                            const onUp = () => {
                              window.removeEventListener('mousemove', onMove);
                              window.removeEventListener('mouseup', onUp);
                            };
                            window.addEventListener('mousemove', onMove);
                            window.addEventListener('mouseup', onUp);
                          }}
                          title="Drag to resize"
                          className="absolute -bottom-1.5 -right-1.5 w-3.5 h-3.5 bg-amber-400 border border-black rounded-sm cursor-nwse-resize"
                        />
                      </div>
                    )}
                  </div>
                  <button
                    type="button"
                    onClick={() => setWmBlurBox(prev => prev ? null : { x: 8, y: 8, w: 32, h: 10 })}
                    className={`px-3 py-1 rounded-lg text-[11px] font-bold border transition-colors ${
                      wmBlurBox
                        ? 'bg-amber-500/25 text-amber-300 border-amber-500/50'
                        : 'bg-slate-800 hover:bg-slate-700 text-slate-300 border-slate-700'
                    }`}
                  >
                    {wmBlurBox ? '🫥 Watermark Blur Box: ON (Click to Remove)' : '🫥 Blur Existing Watermark'}
                  </button>
                  {wmBlurBox && (
                    <div className="w-full grid grid-cols-2 gap-x-3 gap-y-1 bg-slate-950/90 p-2.5 rounded-lg border border-amber-500/30 text-[11px]">
                      <label className="text-slate-300">X: {wmBlurBox.x}%
                        <input type="range" min="0" max="85" value={wmBlurBox.x} onChange={(e) => setWmBlurBox(b => ({ ...b, x: Number(e.target.value) }))} className="w-full accent-amber-400" />
                      </label>
                      <label className="text-slate-300">Y: {wmBlurBox.y}%
                        <input type="range" min="0" max="85" value={wmBlurBox.y} onChange={(e) => setWmBlurBox(b => ({ ...b, y: Number(e.target.value) }))} className="w-full accent-amber-400" />
                      </label>
                      <label className="text-slate-300">Width: {wmBlurBox.w}%
                        <input type="range" min="10" max="80" value={wmBlurBox.w} onChange={(e) => setWmBlurBox(b => ({ ...b, w: Number(e.target.value) }))} className="w-full accent-amber-400" />
                      </label>
                      <label className="text-slate-300">Height: {wmBlurBox.h}%
                        <input type="range" min="5" max="40" value={wmBlurBox.h} onChange={(e) => setWmBlurBox(b => ({ ...b, h: Number(e.target.value) }))} className="w-full accent-amber-400" />
                      </label>
                    </div>
                  )}
                </div>
              )}

              {dubScriptData && dubFilePreviewUrl && (
                <div className="bg-slate-900/95 border border-amber-500/35 rounded-xl p-3 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-amber-400">
                      ✂️ Visual Timeline Cut (ඕනෑම තැනක් Drag කරලා කපන්න)
                    </span>
                    {cutRanges.length > 0 && (
                      <div className="flex items-center gap-2">
                        <button
                          type="button"
                          onClick={() => setCutRanges(prev => prev.slice(0, -1))}
                          className="text-[11px] px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-amber-300 font-semibold"
                        >
                          ↩️ Undo
                        </button>
                        <button
                          type="button"
                          onClick={() => setCutRanges([])}
                          className="text-[11px] text-slate-400 hover:text-rose-400"
                        >
                          Clear All
                        </button>
                      </div>
                    )}
                  </div>

                  {/* Visual timeline bar */}
                  <div className="relative h-6 bg-slate-950 rounded-md border border-slate-700 overflow-hidden select-none">
                    {cutRanges.map((c, ci) => {
                      const leftPct = Math.max(0, Math.min(100, (c.start / dubVideoDuration) * 100));
                      const widthPct = Math.max(0, Math.min(100 - leftPct, ((c.end - c.start) / dubVideoDuration) * 100));
                      return (
                        <div
                          key={ci}
                          style={{ left: `${leftPct}%`, width: `${widthPct}%` }}
                          className="absolute top-0 bottom-0 bg-rose-600/60 border-x border-rose-400"
                        />
                      );
                    })}
                    {(() => {
                      const s = Math.max(0, parseFloat(cutDraft.start) || 0);
                      const e = Math.min(dubVideoDuration, parseFloat(cutDraft.end) || 0);
                      const leftPct = (s / dubVideoDuration) * 100;
                      const widthPct = Math.max(0, ((e - s) / dubVideoDuration) * 100);
                      return (
                        <div
                          style={{ left: `${leftPct}%`, width: `${widthPct}%` }}
                          className="absolute top-0 bottom-0 bg-amber-400/40 border-x-2 border-amber-400"
                        />
                      );
                    })()}
                  </div>

                  {/* Separate non-overlapping Start & End sliders */}
                  <div className="space-y-1.5 text-[11px]">
                    <div className="flex items-center gap-2">
                      <span className="w-12 text-emerald-400 font-mono">Start: {Number(cutDraft.start).toFixed(1)}s</span>
                      <input
                        type="range"
                        min="0"
                        max={dubVideoDuration}
                        step="0.1"
                        value={cutDraft.start}
                        onChange={(e) => {
                          const val = Math.min(parseFloat(e.target.value), parseFloat(cutDraft.end) - 0.2);
                          const clamped = Math.max(0, val).toFixed(1);
                          setCutDraft(d => ({ ...d, start: clamped }));
                          const v = document.querySelector('#dub-preview-video');
                          if (v) { v.pause(); v.currentTime = parseFloat(clamped); }
                        }}
                        className="flex-1 accent-emerald-400 cursor-pointer"
                      />
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="w-12 text-amber-400 font-mono">End: {Number(cutDraft.end).toFixed(1)}s</span>
                      <input
                        type="range"
                        min="0"
                        max={dubVideoDuration}
                        step="0.1"
                        value={cutDraft.end}
                        onChange={(e) => {
                          const val = Math.max(parseFloat(e.target.value), parseFloat(cutDraft.start) + 0.2);
                          const clamped = Math.min(dubVideoDuration, val).toFixed(1);
                          setCutDraft(d => ({ ...d, end: clamped }));
                          const v = document.querySelector('#dub-preview-video');
                          if (v) { v.pause(); v.currentTime = parseFloat(clamped); }
                        }}
                        className="flex-1 accent-amber-400 cursor-pointer"
                      />
                    </div>
                  </div>

                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[11px] text-slate-400 font-mono">
                      Total: {dubVideoDuration.toFixed(1)}s
                    </span>
                    <button
                      type="button"
                      onClick={() => {
                        const s = parseFloat(cutDraft.start);
                        const e = parseFloat(cutDraft.end);
                        if (!isNaN(s) && !isNaN(e) && e > s) {
                          setCutRanges(prev => [...prev, { start: s, end: e }]);
                        }
                      }}
                      className="px-3 py-1 rounded-lg bg-amber-500 hover:bg-amber-400 text-black text-xs font-bold"
                    >
                      ✂️ Cut This Part ({Number(cutDraft.start).toFixed(1)}s–{Number(cutDraft.end).toFixed(1)}s)
                    </button>
                  </div>

                  {cutRanges.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {cutRanges.map((c, ci) => (
                        <span
                          key={ci}
                          className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-[11px] font-semibold bg-rose-500/20 text-rose-300 border border-rose-500/35"
                        >
                          ✂️ {c.start}s – {c.end}s
                          <button
                            type="button"
                            onClick={() => setCutRanges(prev => prev.filter((_, idx) => idx !== ci))}
                            className="hover:text-white font-bold"
                          >
                            ×
                          </button>
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              )}
              <div className="grid grid-cols-3 gap-2.5 bg-slate-950/70 border border-slate-800 rounded-xl p-3">
                <div>
                  <div className="flex justify-between text-[11px] text-slate-400 mb-1">
                    <span>Crop Top</span>
                    <span className="text-fuchsia-300 font-semibold">{dubCropTop}%</span>
                  </div>
                  <input
                    type="range"
                    min="0"
                    max="60"
                    value={dubCropTop}
                    onChange={(e) => setDubCropTop(Number(e.target.value))}
                    className="w-full accent-fuchsia-500"
                  />
                </div>
                <div>
                  <div className="flex justify-between text-[11px] text-slate-400 mb-1">
                    <span>Crop Bottom</span>
                    <span className="text-fuchsia-300 font-semibold">{dubCropBottom}%</span>
                  </div>
                  <input
                    type="range"
                    min="0"
                    max="60"
                    value={dubCropBottom}
                    onChange={(e) => setDubCropBottom(Number(e.target.value))}
                    className="w-full accent-fuchsia-500"
                  />
                </div>
                <div>
                  <div className="flex justify-between text-[11px] text-slate-400 mb-1">
                    <span>Crop Sides</span>
                    <span className="text-fuchsia-300 font-semibold">{dubCropSides}%</span>
                  </div>
                  <input
                    type="range"
                    min="0"
                    max="25"
                    value={dubCropSides}
                    onChange={(e) => setDubCropSides(Number(e.target.value))}
                    className="w-full accent-fuchsia-500"
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-2.5 bg-slate-950/70 border border-slate-800 rounded-xl p-3">
                <div>
                  <div className="flex justify-between text-[11px] text-slate-400 mb-1">
                    <span>🎙️ Voice Volume</span>
                    <span className="text-emerald-300 font-semibold">{dubVoiceVol}%</span>
                  </div>
                  <input
                    type="range"
                    min="50"
                    max="250"
                    value={dubVoiceVol}
                    onChange={(e) => setDubVoiceVol(Number(e.target.value))}
                    className="w-full accent-emerald-500"
                  />
                </div>
                <div>
                  <div className="flex justify-between text-[11px] text-slate-400 mb-1">
                    <span>🎶 Music Volume</span>
                    <span className="text-cyan-300 font-semibold">{dubBgmVol}%</span>
                  </div>
                  <input
                    type="range"
                    min="0"
                    max="40"
                    value={dubBgmVol}
                    onChange={(e) => setDubBgmVol(Number(e.target.value))}
                    className="w-full accent-cyan-500"
                  />
                </div>
              </div>
              </div>
              <div className="space-y-4">
                {!dubScriptData && !dubbingVideo && (
                  <div className="bg-slate-950/60 border border-slate-800/80 rounded-xl p-6 text-center space-y-2.5 h-[360px] flex flex-col items-center justify-center">
                    <div className="w-12 h-12 rounded-2xl bg-fuchsia-500/15 border border-fuchsia-500/30 flex items-center justify-center text-fuchsia-400">
                      <Video className="w-6 h-6" />
                    </div>
                    <h4 className="text-sm font-bold text-white">Studio Dubbing Workspace</h4>
                    <p className="text-xs text-slate-400 max-w-xs leading-relaxed">
                      1. Paste a viral URL or upload an MP4 on the left.<br />
                      2. Adjust crop sliders if needed.<br />
                      3. Click <span className="text-emerald-400 font-semibold">Record My Voice</span> to get your Sinhala script, or <span className="text-fuchsia-400 font-semibold">Auto AI Voice</span>.
                    </p>
                  </div>
                )}
                {errorMsg && (
                <div className="bg-red-950/80 border border-red-500/50 text-red-200 text-xs rounded-xl p-3">
                  {errorMsg}
                </div>
              )}
              {dubbingVideo && (
                <div className="bg-slate-950/90 border border-fuchsia-500/40 rounded-xl p-3.5 space-y-2">
                  <div className="flex items-center justify-between text-xs">
                    <span className="text-fuchsia-300 font-medium truncate pr-2">
                      {dubProgress.stage || 'Processing...'}
                    </span>
                    <span className="text-white font-bold tabular-nums">
                      {dubProgress.percent}%
                    </span>
                  </div>
                  <div className="w-full h-2.5 bg-slate-800 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-violet-500 via-fuchsia-500 to-pink-500 transition-all duration-500 ease-out"
                      style={{ width: `${Math.max(3, dubProgress.percent)}%` }}
                    />
                  </div>
                </div>
              )}


              {dubScriptData && (
                <div className="bg-slate-950/90 border border-emerald-500/35 rounded-xl p-4 space-y-3 flex-1 flex flex-col min-h-0">
                  <div className="flex items-center justify-between border-b border-slate-800 pb-2.5">
                    <span className="text-xs font-bold text-emerald-400 uppercase tracking-wider">
                      📜 Sinhala Dubbing Script ({dubScriptData.segments?.length || 0} Segments)
                    </span>
                    <button
                      type="button"
                      disabled={generatingDubScript || isRecording || dubbingVideo}
                      onClick={async () => {
                        if (!dubScriptData?.session_dir) return;
                        setGeneratingDubScript(true);
                        try {
                          const fd = new FormData();
                          fd.append('session_dir', dubScriptData.session_dir);
                          const r = await fetch(`${API_BASE}/api/dub-regenerate-script`, { method: 'POST', body: fd });
                          if (!r.ok) throw new Error(await r.text());
                          const nd = await r.json();
                          setDubScriptData(nd);
                        } catch (err) {
                          alert('Regenerate script failed: ' + err.message);
                        } finally {
                          setGeneratingDubScript(false);
                        }
                      }}
                      className="px-2.5 py-1 rounded-lg text-[11px] font-bold bg-emerald-500/15 hover:bg-emerald-500/30 text-emerald-300 border border-emerald-500/35 disabled:opacity-50"
                    >
                      {generatingDubScript ? '⏳ Analyzing...' : '🔄 Regenerate Script'}
                    </button>
                  </div>
                  <div className="space-y-2 text-sm text-white leading-relaxed flex-1 overflow-y-auto pr-1 min-h-[240px]">
                    {(dubScriptData.segments || []).map((seg, idx) => (
                        <div
                          key={idx}
                          className="flex items-start justify-between gap-2 px-3.5 py-2.5 rounded-lg border bg-slate-900/90 border-slate-800/90 text-slate-300"
                        >
                          <p className="flex-1">
                            <span className="text-emerald-400 font-bold mr-2">{idx + 1}.</span>
                            {seg.start !== undefined && seg.end !== undefined && (
                              <span className="text-[11px] text-slate-400 font-mono mr-2">
                                [{Number(seg.start).toFixed(1)}s–{Number(seg.end).toFixed(1)}s]
                              </span>
                            )}
                            {seg.narration}
                          </p>
                          {(dubScriptData.segments?.length || 0) > 1 && !isRecording && !dubbingVideo && (
                            <button
                              type="button"
                              title="Remove this clip"
                              onClick={() => {
                                setDubScriptData(prev => ({
                                  ...prev,
                                  segments: prev.segments.filter((_, i) => i !== idx)
                                }));
                              }}
                              className="shrink-0 px-2 py-1 rounded-md text-xs font-semibold bg-rose-500/15 hover:bg-rose-500/30 text-rose-400 border border-rose-500/30 transition-colors"
                            >
                              🗑️
                            </button>
                          )}
                        </div>
                    ))}
                  </div>
                  <div className="flex flex-wrap items-center gap-2.5 pt-2 border-t border-slate-800">
                    {!isRecording ? (
                      <button
                        type="button"
                        onClick={handleStartRecording}
                        disabled={dubbingVideo}
                        className="px-4 py-2 rounded-xl text-xs font-bold bg-rose-600 hover:bg-rose-500 text-white"
                      >
                        🎙️ {recordedBlob ? 'Re-Record My Voice' : 'Record My Voice'}
                      </button>
                    ) : (
                      <button
                        type="button"
                        onClick={handleStopRecording}
                        className="px-4 py-2 rounded-xl text-xs font-bold bg-amber-500 hover:bg-amber-400 text-black animate-pulse"
                      >
                        ⏹️ Stop Recording
                      </button>
                    )}
                    {recordedUrl && !isRecording && (
                      <>
                        <audio controls src={recordedUrl} className="h-8 max-w-[200px]" />
                        <button
                          type="button"
                          onClick={handleRenderCustomVoice}
                          disabled={dubbingVideo}
                          className="px-4 py-2 rounded-xl text-xs font-bold bg-gradient-to-r from-emerald-500 to-teal-600 hover:from-emerald-400 hover:to-teal-500 disabled:opacity-50 text-white shadow-lg"
                        >
                          {dubbingVideo ? 'Rendering...' : '🎬 Render Video with My Voice'}
                        </button>
                      </>
                    )}
                  </div>
                </div>
              )}


              <div className="flex flex-wrap justify-end gap-2 pt-2">
                <button
                  type="button"
                  disabled={dubbingVideo || fetchingScript}
                  onClick={() => { setShowDubModal(false); setDubScriptData(null); }}
                  className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-300 hover:bg-slate-800"
                >
                  Cancel
                </button>
                {!dubScriptData ? (
                  <>
                    <button
                      type="button"
                      onClick={handleGenerateDubScript}
                      disabled={dubbingVideo || fetchingScript || (!dubUrl.trim() && !dubFile)}
                      className="px-4 py-2 rounded-xl text-xs font-bold bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white shadow-lg"
                    >
                      {fetchingScript ? 'Writing Script...' : '🎙️ Record My Voice'}
                    </button>
                    <button
                      type="submit"
                      disabled={dubbingVideo || fetchingScript || (!dubUrl.trim() && !dubFile)}
                      className="px-5 py-2 rounded-xl text-xs font-bold bg-gradient-to-r from-violet-600 to-fuchsia-600 hover:from-violet-500 hover:to-fuchsia-500 disabled:opacity-50 text-white shadow-lg"
                    >
                      {dubbingVideo ? 'Dubbing & Rendering...' : 'Auto AI Voice'}
                    </button>
                  </>
                ) : (
                  <button
                    type="button"
                    onClick={handleRenderCustomVoice}
                    disabled={dubbingVideo || isRecording || !recordedBlob}
                    className="px-5 py-2 rounded-xl text-xs font-bold bg-gradient-to-r from-emerald-500 to-teal-600 hover:from-emerald-400 hover:to-teal-500 disabled:opacity-50 text-white shadow-lg"
                  >
                    {dubbingVideo ? 'Rendering Video...' : '🎬 Render Video with My Voice'}
                  </button>
                )}
              </div>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Campus Reel Studio Modal */}
      {showCampusReelModal && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-700 rounded-2xl max-w-2xl w-full max-h-[90vh] overflow-y-auto p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-lg font-bold text-white flex items-center gap-2">
                <Video className="w-5 h-5 text-emerald-400" />
                Campus Reel Studio (My Voice)
              </h3>
              <button onClick={() => setShowCampusReelModal(false)} className="text-slate-400 hover:text-white text-sm">✕</button>
            </div>
            {errorMsg && (
              <div className="bg-red-950/80 border border-red-500/50 text-red-200 text-xs rounded-xl p-3">{errorMsg}</div>
            )}
            {!campusScriptData ? (
              <div className="space-y-4 py-2">
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1.5">
                    📸 Upload Screenshots (Optional — ordered 1, 2, 3...)
                  </label>
                  <input
                    type="file"
                    multiple
                    accept="image/*"
                    onChange={(e) => {
                      const added = Array.from(e.target.files || []);
                      if (added.length) {
                        setCampusScreenshots((prev) => [...prev, ...added]);
                      }
                      e.target.value = '';
                    }}
                    className="w-full text-xs text-slate-300 file:mr-3 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-slate-800 file:text-emerald-300 hover:file:bg-slate-700"
                  />
                  {campusScreenshots.length > 0 && (
                    <div className="mt-2 space-y-1.5 max-h-40 overflow-y-auto pr-1">
                      <p className="text-[11px] text-emerald-400">
                        ✓ {campusScreenshots.length} screenshot(s) — use ⬆️/⬇️ to set exact order:
                      </p>
                      {campusScreenshots.map((file, idx) => (
                        <div key={idx} className="flex items-center justify-between bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1.5 text-xs">
                          <div className="flex items-center gap-2 min-w-0 pr-2">
                            <span className="text-emerald-400 font-bold">{idx + 1}.</span>
                            <img src={URL.createObjectURL(file)} alt="" className="w-7 h-7 object-cover rounded border border-slate-700 shrink-0" />
                            <span className="text-slate-200 truncate">{file.name}</span>
                          </div>
                          <div className="flex items-center gap-1 shrink-0">
                            <button
                              type="button"
                              disabled={idx === 0}
                              onClick={() => {
                                const arr = [...campusScreenshots];
                                [arr[idx - 1], arr[idx]] = [arr[idx], arr[idx - 1]];
                                setCampusScreenshots(arr);
                              }}
                              className="px-1.5 py-0.5 rounded bg-slate-800 hover:bg-slate-700 disabled:opacity-30 text-[11px]"
                            >
                              ⬆️
                            </button>
                            <button
                              type="button"
                              disabled={idx === campusScreenshots.length - 1}
                              onClick={() => {
                                const arr = [...campusScreenshots];
                                [arr[idx + 1], arr[idx]] = [arr[idx], arr[idx + 1]];
                                setCampusScreenshots(arr);
                              }}
                              className="px-1.5 py-0.5 rounded bg-slate-800 hover:bg-slate-700 disabled:opacity-30 text-[11px]"
                            >
                              ⬇️
                            </button>
                            <button
                              type="button"
                              onClick={() => setCampusScreenshots(campusScreenshots.filter((_, j) => j !== idx))}
                              className="px-1.5 py-0.5 rounded bg-rose-900/60 hover:bg-rose-700 text-rose-200 text-[11px]"
                            >
                              ✕
                            </button>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
                {campusScreenshots.length > 0 && (
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1.5">
                      Topic / Tool Name (Optional)
                    </label>
                    <input
                      type="text"
                      value={campusTopicHint}
                      onChange={(e) => setCampusTopicHint(e.target.value)}
                      placeholder="e.g. Napkin AI, NotebookLM..."
                      className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3.5 py-2 text-xs text-white"
                    />
                  </div>
                )}
                <div className="text-center pt-2">
                  <button
                    onClick={handleGenerateCampusScript}
                    disabled={campusFetching}
                    className="px-6 py-3 rounded-xl text-sm font-bold bg-gradient-to-r from-emerald-500 to-teal-600 hover:from-emerald-400 hover:to-teal-500 disabled:opacity-50 text-white shadow-lg"
                  >
                    {campusFetching
                      ? 'Analyzing Screenshots & Writing Script...'
                      : campusScreenshots.length > 0
                        ? `✨ Generate Uni Gang LK Script (${campusScreenshots.length} Screenshots)`
                        : '✨ Auto-Pick Topic & Generate Script'}
                  </button>
                </div>
              </div>
            ) : (
              <div className="space-y-4">
                <div className="text-xs font-bold text-emerald-400">
                  📌 Topic: {campusScriptData.source_title}
                </div>
                <div className="space-y-2 text-sm text-white max-h-60 overflow-y-auto pr-1">
                  {campusScriptData.segments.map((seg, idx) => (
                    <div key={idx} className="bg-slate-950 px-3.5 py-2.5 rounded-lg border border-slate-800 flex items-start justify-between gap-2">
                      <p className="flex-1">
                        <span className="text-emerald-400 font-bold mr-2">{idx + 1}.</span>
                        {seg.narration}
                      </p>
                      <label className={`shrink-0 cursor-pointer px-2.5 py-1 rounded-md text-[11px] font-bold border transition-colors ${
                        seg.hasCustomSS
                          ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40'
                          : 'bg-slate-800 hover:bg-slate-700 text-sky-300 border-slate-700'
                      }`}>
                        {seg.hasCustomSS ? '✅ SS Ready' : '🖼️ Upload SS'}
                        <input
                          type="file"
                          accept="image/*"
                          className="hidden"
                          onChange={async (e) => {
                            const f = e.target.files?.[0];
                            if (!f || !campusScriptData?.session_dir) return;
                            const fd = new FormData();
                            fd.append('session_dir', campusScriptData.session_dir);
                            fd.append('seg_index', String(idx));
                            fd.append('image', f);
                            try {
                              const r = await fetch(`${API_BASE}/api/campus-reel-upload-slide`, { method: 'POST', body: fd });
                              if (r.ok) {
                                setCampusScriptData(prev => ({
                                  ...prev,
                                  segments: prev.segments.map((s, si) => si === idx ? { ...s, hasCustomSS: true } : s)
                                }));
                              }
                            } catch (err) {
                              console.error(err);
                            }
                          }}
                        />
                      </label>
                    </div>
                  ))}
                </div>
                <div className="flex flex-wrap items-center gap-2.5 pt-2 border-t border-slate-800">
                  {!isRecording ? (
                    <button
                      type="button"
                      onClick={handleStartRecording}
                      disabled={campusRendering}
                      className="px-4 py-2 rounded-xl text-xs font-bold bg-rose-600 hover:bg-rose-500 text-white"
                    >
                      🎙️ {recordedBlob ? 'Re-Record My Voice' : 'Record My Voice'}
                    </button>
                  ) : (
                    <button
                      type="button"
                      onClick={handleStopRecording}
                      className="px-4 py-2 rounded-xl text-xs font-bold bg-amber-500 hover:bg-amber-400 text-black animate-pulse"
                    >
                      ⏹️ Stop Recording
                    </button>
                  )}
                  {recordedUrl && !isRecording && (
                    <>
                      <audio controls src={recordedUrl} className="h-8 max-w-[200px]" />
                      <button
                        type="button"
                        onClick={handleRenderCampusReel}
                        disabled={campusRendering}
                        className="px-5 py-2 rounded-xl text-xs font-bold bg-gradient-to-r from-emerald-500 to-teal-600 hover:from-emerald-400 hover:to-teal-500 disabled:opacity-50 text-white shadow-lg"
                      >
                        {campusRendering ? 'Rendering Campus Reel...' : '🎬 Render Campus Reel'}
                      </button>
                    </>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      )}
      {showAlevelModal && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-amber-500/35 rounded-2xl w-full max-w-lg p-6 space-y-4 shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-base font-bold text-amber-400">🎓 A Level LK — Tuition Clip Studio</h3>
              <button onClick={() => setShowAlevelModal(false)} className="text-slate-400 hover:text-white text-lg">✕</button>
            </div>
            <div className="space-y-3 text-sm">
              <div>
                <label className="block text-xs text-slate-400 mb-1">Video URL (YouTube / TikTok / FB)</label>
                <input
                  type="text"
                  value={alevelUrl}
                  onChange={(e) => setAlevelUrl(e.target.value)}
                  placeholder="https://..."
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-white"
                />
              </div>
              <div>
                <label className="block text-xs text-slate-400 mb-1">OR Upload Local MP4</label>
                <input
                  type="file"
                  accept="video/*"
                  onChange={(e) => {
                    const f = e.target.files?.[0] || null;
                    setAlevelFile(f);
                    setAlevelPreviewUrl(f ? URL.createObjectURL(f) : '');
                  }}
                  className="w-full text-xs text-slate-300"
                />
              </div>
              <div className="flex flex-col items-center gap-2 bg-slate-950/80 p-3 rounded-xl border border-slate-800">
                {alevelPreviewUrl && (
                  <div className="relative w-32 h-56 bg-black rounded-lg overflow-hidden border border-slate-700">
                    <video src={alevelPreviewUrl} autoPlay loop muted playsInline className="w-full h-full object-cover" />
                    {alevelCropTop > 0 && <div className="absolute top-0 left-0 right-0 bg-rose-600/55 border-b-2 border-rose-400 pointer-events-none" style={{ height: `${alevelCropTop}%` }} />}
                    {alevelCropBottom > 0 && <div className="absolute bottom-0 left-0 right-0 bg-rose-600/55 border-t-2 border-rose-400 pointer-events-none" style={{ height: `${alevelCropBottom}%` }} />}
                    {alevelCropSides > 0 && (
                      <>
                        <div className="absolute top-0 bottom-0 left-0 bg-rose-600/55 border-r-2 border-rose-400 pointer-events-none" style={{ width: `${alevelCropSides}%` }} />
                        <div className="absolute top-0 bottom-0 right-0 bg-rose-600/55 border-l-2 border-rose-400 pointer-events-none" style={{ width: `${alevelCropSides}%` }} />
                      </>
                    )}
                  </div>
                )}
                <div className="w-full grid grid-cols-3 gap-2 text-[11px]">
                  <label className="text-slate-300">Top {alevelCropTop}%
                    <input type="range" min="0" max="40" value={alevelCropTop} onChange={(e) => setAlevelCropTop(Number(e.target.value))} className="w-full accent-rose-500" />
                  </label>
                  <label className="text-slate-300">Bottom {alevelCropBottom}%
                    <input type="range" min="0" max="40" value={alevelCropBottom} onChange={(e) => setAlevelCropBottom(Number(e.target.value))} className="w-full accent-rose-500" />
                  </label>
                  <label className="text-slate-300">Sides {alevelCropSides}%
                    <input type="range" min="0" max="30" value={alevelCropSides} onChange={(e) => setAlevelCropSides(Number(e.target.value))} className="w-full accent-rose-500" />
                  </label>
                </div>
              </div>
              <div>
                <label className="block text-xs text-slate-400 mb-1">Hook Title (Sinhala Caption)</label>
                <input
                  type="text"
                  value={alevelHook}
                  onChange={(e) => setAlevelHook(e.target.value)}
                  placeholder="උදා: A/L Physics ලකුණු 20ක් වැඩි කරගන්න සුපිරිම ක්‍රමය! 🔥"
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-white"
                />
              </div>
              <div>
                <label className="block text-xs text-slate-400 mb-1">Tuition Sir Name (Credit)</label>
                <input
                  type="text"
                  value={alevelSir}
                  onChange={(e) => setAlevelSir(e.target.value)}
                  placeholder="උදා: Amith Pussella Sir"
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-white"
                />
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2 border-t border-slate-800">
              <button
                type="button"
                onClick={() => setShowAlevelModal(false)}
                className="px-4 py-2 rounded-lg text-xs font-semibold text-slate-300 hover:bg-slate-800"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={alevelRendering || (!alevelUrl.trim() && !alevelFile)}
                onClick={async () => {
                  setAlevelRendering(true);
                  try {
                    const fd = new FormData();
                    fd.append('video_url', alevelUrl);
                    fd.append('hook_title', alevelHook);
                    fd.append('sir_name', alevelSir);
                    fd.append('crop_top', String(alevelCropTop / 100));
                    fd.append('crop_bottom', String(alevelCropBottom / 100));
                    fd.append('crop_sides', String(alevelCropSides / 100));
                    if (alevelFile) fd.append('video_file', alevelFile);
                    const res = await fetch(`${API_BASE}/api/alevel-render`, { method: 'POST', body: fd });
                    if (!res.ok) throw new Error(await res.text());
                    await fetchPosts();
                    setShowAlevelModal(false);
                    setAlevelUrl('');
                    setAlevelFile(null);
                    setAlevelHook('');
                    setAlevelSir('');
                  } catch (err) {
                    alert('A Level LK render failed: ' + err.message);
                  } finally {
                    setAlevelRendering(false);
                  }
                }}
                className="px-5 py-2 rounded-lg text-xs font-bold bg-gradient-to-r from-amber-500 to-rose-600 text-white disabled:opacity-50"
              >
                {alevelRendering ? 'Rendering...' : '🎬 Render A/L Reel'}
              </button>
            </div>
          </div>
        </div>
      )}
      {showVideoEditor && (
        <div className="fixed inset-0 z-50 bg-[#0b0d14] text-white flex flex-col overflow-hidden">
          {/* InShot Top Bar */}
          <div className="h-14 px-4 border-b border-slate-800 bg-[#121521] flex items-center justify-between shrink-0">
            <button
              type="button"
              onClick={() => setShowVideoEditor(false)}
              className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-bold text-slate-200 flex items-center gap-1.5"
            >
              ← Back
            </button>
            <div className="flex items-center gap-2">
              <span className="text-sm font-bold text-fuchsia-400 mr-2">🎬 InShot Studio</span>
              {['9:16', '1:1', '16:9'].map(ar => (
                <button
                  key={ar}
                  type="button"
                  onClick={() => setEditorAspect(ar)}
                  className={`px-2.5 py-1 rounded-md text-xs font-bold border ${
                    editorAspect === ar
                      ? 'bg-fuchsia-600 border-fuchsia-400 text-white'
                      : 'bg-slate-900 border-slate-700 text-slate-400 hover:text-white'
                  }`}
                >
                  {ar}
                </button>
              ))}
            </div>
            <button
              type="button"
              disabled={editorRendering || editorClips.length === 0}
              onClick={async () => {
                setEditorRendering(true);
                setEditorOutputUrl('');
                try {
                  const fd = new FormData();
                  editorClips.forEach(c => fd.append('clips', c));
                  if (editorAudio) fd.append('audio_file', editorAudio);
                  fd.append('bgm_mode', editorBgm);
                  fd.append('bgm_vol', String(editorBgmVol / 100));
                  fd.append('watermark_text', editorWm);
                  fd.append('aspect', editorAspect);
                  fd.append('mute_original', editorMuteOriginal ? 'true' : 'false');
                  const r = await fetch(`${API_BASE}/api/video-editor/render`, { method: 'POST', body: fd });
                  if (!r.ok) throw new Error(await r.text());
                  const d = await r.json();
                  setEditorOutputUrl(d.video_url);
                  try {
                    const vr = await fetch(d.video_url);
                    const vb = await vr.blob();
                    const bu = URL.createObjectURL(vb);
                    const a = document.createElement('a');
                    a.href = bu;
                    a.download = `edited_reel_${Date.now()}.mp4`;
                    document.body.appendChild(a);
                    a.click();
                    a.remove();
                    URL.revokeObjectURL(bu);
                  } catch {}
                } catch (err) {
                  alert('Video Editor failed: ' + err.message);
                } finally {
                  setEditorRendering(false);
                }
              }}
              className="px-4 py-1.5 rounded-lg text-xs font-bold bg-gradient-to-r from-fuchsia-600 to-rose-600 hover:from-fuchsia-500 hover:to-rose-500 text-white disabled:opacity-50"
            >
              {editorRendering ? '⏳ Exporting...' : '💾 Export'}
            </button>
          </div>

          {/* Center Preview Canvas */}
          <div className="flex-1 bg-[#07090f] flex items-center justify-center p-4 relative overflow-hidden">
            {editorOutputUrl ? (
              <div className="flex flex-col items-center gap-3 h-full justify-center">
                <video src={editorOutputUrl} controls autoPlay className="max-h-[48vh] rounded-xl border border-emerald-500/50 shadow-2xl bg-black" />
                <button
                  type="button"
                  onClick={async () => {
                    try {
                      const vr = await fetch(editorOutputUrl);
                      const vb = await vr.blob();
                      const bu = URL.createObjectURL(vb);
                      const a = document.createElement('a');
                      a.href = bu;
                      a.download = `edited_reel_${Date.now()}.mp4`;
                      document.body.appendChild(a);
                      a.click();
                      a.remove();
                      URL.revokeObjectURL(bu);
                    } catch {
                      window.open(editorOutputUrl, '_blank');
                    }
                  }}
                  className="px-4 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold"
                >
                  ⬇️ Download Final Video
                </button>
              </div>
            ) : editorClips.length > 0 ? (
              <div className="relative flex flex-col items-center justify-center h-full gap-2">
                <div className="flex items-center gap-2 text-[11px] text-slate-300">
                  <span className="px-2 py-0.5 rounded bg-slate-800 border border-slate-700">
                    Clip {Math.min(editorActiveIdx, editorClips.length - 1) + 1} / {editorClips.length}
                  </span>
                  {editorClips.length > 1 && (
                    <button
                      type="button"
                      onClick={() => setEditorActiveIdx(0)}
                      className="px-2 py-0.5 rounded bg-fuchsia-600/80 hover:bg-fuchsia-500 text-white font-semibold"
                    >
                      ⏮️ Play All from Start
                    </button>
                  )}
                </div>
                <div className="relative flex items-center justify-center">
                  <video
                    src={editorClipUrls[Math.min(editorActiveIdx, editorClips.length - 1)]}
                    controls
                    autoPlay
                    muted={editorMuteOriginal}
                    onPlay={() => {
                      if (editorAudioRef.current && editorAudioUrl) {
                        editorAudioRef.current.play().catch(() => {});
                      }
                    }}
                    onPause={() => {
                      if (editorAudioRef.current) {
                        editorAudioRef.current.pause();
                      }
                    }}
                    onEnded={() => {
                      if (editorActiveIdx < editorClips.length - 1) {
                        setEditorActiveIdx(editorActiveIdx + 1);
                      } else if (editorAudioRef.current) {
                        editorAudioRef.current.pause();
                        editorAudioRef.current.currentTime = 0;
                      }
                    }}
                    className="max-h-[45vh] rounded-xl border border-slate-700 shadow-2xl bg-black"
                  />
                  {editorActiveIdx + 1 < editorClipUrls.length && (
                    <video src={editorClipUrls[editorActiveIdx + 1]} preload="auto" muted className="hidden" />
                  )}
                  {editorAudioUrl && (
                    <audio ref={editorAudioRef} src={editorAudioUrl} className="hidden" />
                  )}
                  {editorWm.trim() && (
                    <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
                      <span className="text-white/30 font-bold text-xl tracking-widest drop-shadow">{editorWm}</span>
                    </div>
                  )}
                </div>
              </div>
            ) : (
              <label className="cursor-pointer flex flex-col items-center justify-center gap-2 border-2 border-dashed border-slate-700 hover:border-fuchsia-500 rounded-2xl p-10 text-slate-400 hover:text-fuchsia-300 transition-colors">
                <span className="text-4xl">➕</span>
                <span className="text-sm font-bold">Tap to Add Video Clips (MP4)</span>
                <input
                  type="file"
                  accept="video/*"
                  multiple
                  className="hidden"
                  onChange={(e) => {
                    const files = Array.from(e.target.files || []);
                    if (files.length) setEditorClips(prev => [...prev, ...files]);
                  }}
                />
              </label>
            )}
          </div>

          {/* InShot Toolbar */}
          <div className="px-4 py-2.5 bg-[#121521] border-t border-slate-800 flex flex-wrap items-center gap-3 text-xs shrink-0">
            <label className="cursor-pointer px-3 py-1.5 rounded-lg bg-fuchsia-600/20 hover:bg-fuchsia-600/35 border border-fuchsia-500/40 text-fuchsia-300 font-bold">
              ➕ Add Clip
              <input
                type="file"
                accept="video/*"
                multiple
                className="hidden"
                onChange={(e) => {
                  const files = Array.from(e.target.files || []);
                  if (files.length) setEditorClips(prev => [...prev, ...files]);
                }}
              />
            </label>
            <label className="cursor-pointer px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 font-semibold">
              🎙️ {editorAudio ? editorAudio.name.slice(0, 18) : 'Add Voice/Audio'}
              <input type="file" accept="audio/*" className="hidden" onChange={(e) => setEditorAudio(e.target.files?.[0] || null)} />
            </label>
            <button
              type="button"
              onClick={() => setEditorMuteOriginal(m => !m)}
              className={`px-3 py-1.5 rounded-lg border font-semibold ${
                editorMuteOriginal
                  ? 'bg-rose-600/25 border-rose-500/50 text-rose-300'
                  : 'bg-slate-800 border-slate-700 text-slate-300'
              }`}
            >
              {editorMuteOriginal ? '🔇 Original Muted' : '🔊 Original Sound ON'}
            </button>
            <select value={editorBgm} onChange={(e) => setEditorBgm(e.target.value)} className="px-2.5 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-white font-semibold">
              <option value="auto">🎵 Auto Non-Copyright BGM</option>
              <option value="none">🔇 No BGM</option>
            </select>
            {editorBgm === 'auto' && (
              <div className="flex items-center gap-1.5 text-slate-300">
                <span>Vol {editorBgmVol}%</span>
                <input type="range" min="5" max="60" value={editorBgmVol} onChange={(e) => setEditorBgmVol(Number(e.target.value))} className="w-20 accent-fuchsia-500" />
              </div>
            )}
            <div className="flex items-center gap-1.5 ml-auto">
              <span className="text-slate-400">💧 Watermark:</span>
              <input
                type="text"
                value={editorWm}
                onChange={(e) => setEditorWm(e.target.value)}
                placeholder="Page Name..."
                className="w-36 px-2.5 py-1 rounded-lg bg-slate-950 border border-slate-700 text-white"
              />
            </div>
          </div>

          {/* InShot Bottom Multi-Track Timeline */}
          <div className="h-36 bg-[#0d0f17] border-t border-slate-800 p-3 space-y-2 shrink-0 overflow-y-auto">
            {/* Audio Track */}
            <div className="flex items-center gap-2">
              <span className="w-16 text-[10px] font-bold text-emerald-400 uppercase shrink-0">🎵 Audio</span>
              <div className="flex-1 h-7 rounded-md bg-emerald-950/50 border border-emerald-500/30 px-3 flex items-center text-[11px] text-emerald-300 truncate">
                {editorAudio ? `🎙️ ${editorAudio.name}` : 'Original Clip Audio'} {editorBgm === 'auto' ? ` + 🎵 Auto BGM (${editorBgmVol}%)` : ''}
              </div>
            </div>
            {/* Video Clips Track */}
            <div className="flex items-center gap-2">
              <span className="w-16 text-[10px] font-bold text-fuchsia-400 uppercase shrink-0">🎞️ Clips</span>
              <div className="flex-1 flex items-center gap-2 overflow-x-auto pb-1">
                {editorClips.length === 0 ? (
                  <span className="text-xs text-slate-500 italic">No clips added yet...</span>
                ) : (
                  editorClips.map((c, ci) => (
                    <div key={ci} className="shrink-0 h-14 min-w-[140px] max-w-[180px] bg-slate-900 border border-fuchsia-500/40 rounded-lg px-2.5 py-1.5 flex flex-col justify-between">
                      <span className="text-[11px] font-semibold text-white truncate">{ci + 1}. {c.name}</span>
                      <div className="flex items-center justify-end gap-1 text-[10px]">
                        {ci > 0 && (
                          <button type="button" onClick={() => setEditorClips(p => { const a = [...p]; [a[ci-1], a[ci]] = [a[ci], a[ci-1]]; return a; })} className="px-1.5 py-0.5 rounded bg-slate-800 hover:bg-slate-700">◀</button>
                        )}
                        {ci < editorClips.length - 1 && (
                          <button type="button" onClick={() => setEditorClips(p => { const a = [...p]; [a[ci+1], a[ci]] = [a[ci], a[ci+1]]; return a; })} className="px-1.5 py-0.5 rounded bg-slate-800 hover:bg-slate-700">▶</button>
                        )}
                        <button type="button" onClick={() => setEditorClips(p => p.filter((_, idx) => idx !== ci))} className="px-1.5 py-0.5 rounded bg-rose-500/20 hover:bg-rose-500/40 text-rose-400">✕</button>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
