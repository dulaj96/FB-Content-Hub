import React, { useState, useEffect } from 'react';
import { 
  Cpu, Gamepad2, Cat, Film, BookOpen, Code2, GraduationCap, 
  HeartHandshake, Sparkles, Download, Copy, Check, ExternalLink, 
  RefreshCw, Layers, Calendar, ArrowRight
} from 'lucide-react';

const ICON_MAP = {
  Cpu, Gamepad2, Cat, Film, BookOpen, Code2, GraduationCap, HeartHandshake
};

export default function App() {
  const [pages, setPages] = useState([]);
  const [selectedPage, setSelectedPage] = useState('all');
  const [posts, setPosts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [generatingId, setGeneratingId] = useState(null);
  const [copiedKey, setCopiedKey] = useState(null);

  useEffect(() => {
    fetch('http://localhost:8000/api/pages')
      .then(res => res.json())
      .then(data => setPages(data))
      .catch(err => console.error(err));

    loadPosts('all');
  }, []);

  const loadPosts = (pageId) => {
    setLoading(true);
    fetch(`http://localhost:8000/api/posts?page_id=${pageId}`)
      .then(res => res.json())
      .then(data => {
        setPosts(data);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  };

  const handlePageSelect = (pageId) => {
    setSelectedPage(pageId);
    loadPosts(pageId);
  };

  const handleGenerate = async (pageId) => {
    setGeneratingId(pageId);
    try {
      const res = await fetch('http://localhost:8000/api/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ page_id: pageId })
      });
      const newPost = await res.json();
      setPosts(prev => [newPost, ...prev]);
    } catch (err) {
      alert("Generation failed: " + err);
    } finally {
      setGeneratingId(null);
    }
  };

  const copyToClipboard = (text, key) => {
    navigator.clipboard.writeText(text);
    setCopiedKey(key);
    setTimeout(() => setCopiedKey(null), 2000);
  };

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

          <div className="flex items-center gap-4">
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
                <button
                  key={page.id}
                  onClick={() => handlePageSelect(page.id)}
                  className={`p-3 rounded-xl border text-left transition-all relative group ${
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
                    disabled={generatingId === page.id}
                    title="Generate New Post Now"
                    className="absolute top-2 right-2 w-6 h-6 rounded-md bg-slate-800 hover:bg-cyan-500/20 text-slate-400 hover:text-cyan-400 flex items-center justify-center transition-all opacity-0 group-hover:opacity-100"
                  >
                    <RefreshCw className={`w-3 h-3 ${generatingId === page.id ? 'animate-spin text-cyan-400' : ''}`} />
                  </button>
                </button>
              );
            })}
          </div>
        </section>

        {/* Selected Channel Quick Action Banner */}
        {selectedPage !== 'all' && (
          <div className="mb-8 p-4 rounded-xl bg-gradient-to-r from-slate-900 via-slate-800/80 to-slate-900 border border-slate-800 flex items-center justify-between">
            <div>
              <span className="text-xs text-cyan-400 font-semibold uppercase tracking-wider">Channel Focus</span>
              <h3 className="text-lg font-bold text-white">
                {pages.find(p => p.id === selectedPage)?.name}
              </h3>
            </div>
            <button
              onClick={() => handleGenerate(selectedPage)}
              disabled={generatingId === selectedPage}
              className="flex items-center gap-2 px-5 py-2.5 rounded-lg bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-white font-semibold text-sm shadow-lg shadow-cyan-500/25 transition-all disabled:opacity-50"
            >
              <RefreshCw className={`w-4 h-4 ${generatingId === selectedPage ? 'animate-spin' : ''}`} />
              {generatingId === selectedPage ? 'Generating...' : 'Generate Fresh Post'}
            </button>
          </div>
        )}

        {/* Generated Posts Feed Grid */}
        <section>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold tracking-wider text-slate-400 uppercase flex items-center gap-2">
              <Calendar className="w-4 h-4 text-cyan-400" />
              Generated Posts Ready to Publish ({posts.length})
            </h2>
          </div>

          {loading ? (
            <div className="py-20 text-center text-slate-500 flex flex-col items-center gap-3">
              <RefreshCw className="w-8 h-8 animate-spin text-cyan-500" />
              <p>Loading posts...</p>
            </div>
          ) : posts.length === 0 ? (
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
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {posts.map(post => (
                <div 
                  key={post.id}
                  className="rounded-2xl border border-slate-800 bg-slate-900/60 overflow-hidden flex flex-col hover:border-slate-700 transition-all shadow-xl shadow-black/40 group"
                >
                  {/* Card Header */}
                  <div className="p-4 border-b border-slate-800/80 flex items-center justify-between bg-slate-900/80">
                    <div className="flex items-center gap-2.5">
                      <div className={`w-6 h-6 rounded-md bg-gradient-to-tr ${post.color || 'from-cyan-500 to-blue-500'} flex items-center justify-center text-white text-xs`}>
                        <Sparkles className="w-3.5 h-3.5" />
                      </div>
                      <span className="font-semibold text-sm text-slate-200">{post.page_name}</span>
                    </div>
                    <span className="text-[11px] text-slate-500">{post.created_at}</span>
                  </div>

                  {/* Image Preview Container */}
                  {post.image_url ? (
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
                      No Image Generated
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
                      {post.image_url && (
                        <a 
                          href={post.image_url} 
                          download
                          target="_blank"
                          rel="noreferrer"
                          className="flex-1 py-2 px-3 rounded-lg bg-slate-800 hover:bg-slate-700 text-white font-medium text-xs flex items-center justify-center gap-1.5 transition-colors"
                        >
                          <Download className="w-3.5 h-3.5" />
                          Download
                        </a>
                      )}
                      <a 
                        href="https://business.facebook.com/latest/composer"
                        target="_blank"
                        rel="noreferrer"
                        className="py-2 px-4 rounded-lg bg-blue-600 hover:bg-blue-500 text-white font-medium text-xs flex items-center justify-center gap-1.5 transition-colors"
                      >
                        Publish on FB <ArrowRight className="w-3 h-3" />
                      </a>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

      </main>
    </div>
  );
}
