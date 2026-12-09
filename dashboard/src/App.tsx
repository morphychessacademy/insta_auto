import React, { useEffect, useMemo, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  BarChart3,
  CalendarClock,
  CheckCircle2,
  Clock,
  Copy,
  ExternalLink,
  FileCode2,
  GitBranch,
  Image as ImageIcon,
  LayoutDashboard,
  Play,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  X,
  XCircle,
} from 'lucide-react'
import type {
  AnalyticsData,
  LogEntry,
  PostRecord,
  PublicationAttempt,
  PublishingState,
  SettingsData,
} from './types'

type TabId =
  | 'overview'
  | 'history'
  | 'upcoming'
  | 'publishing'
  | 'templates'
  | 'analytics'
  | 'workflows'

const CATEGORY_LABELS: Record<string, string> = {
  whats_your_move: "What's Your Move?",
  chess_quotes: 'Chess Quotes',
  chess_tips: 'Chess Tips',
  chess_facts: 'Chess Facts',
  chess_learning: 'Chess Learning',
  chess_mistakes: 'Chess Mistakes',
  student_achievements: 'Student Spotlight',
  opening_strategy: 'Opening Strategy',
  tactical_puzzle: 'Tactical Puzzle',
  myth_vs_fact: 'Myth vs Fact',
  chess_vocabulary: 'Chess Vocabulary',
  endgame_masterclass: 'Endgame Masterclass',
  parent_education: 'Parent Education',
  chess_challenge: 'Chess Challenge',
  learning_journey: 'Learning Journey',
  promotional: 'Academy Journey',
}

function inferRepoFromHost(): string {
  const host = window.location.hostname
  const pathParts = window.location.pathname.split('/').filter(Boolean)
  if (host.endsWith('.github.io') && pathParts.length >= 1) {
    const owner = host.replace('.github.io', '')
    return `${owner}/${pathParts[0]}`
  }
  return ''
}

function StatusBadge({ status }: { status: string }) {
  const s = status.toLowerCase()
  if (s === 'published') {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-700 border border-emerald-200">
        <CheckCircle2 className="w-3.5 h-3.5" /> Published
      </span>
    )
  }
  if (s === 'ready_to_publish' || s === 'generated') {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-semibold text-amber-800 border border-amber-200">
        <Clock className="w-3.5 h-3.5" /> Ready to Publish
      </span>
    )
  }
  if (s.includes('failed') || s.includes('error')) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-rose-50 px-2.5 py-0.5 text-xs font-semibold text-rose-700 border border-rose-200">
        <XCircle className="w-3.5 h-3.5" /> {status}
      </span>
    )
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-700 border border-slate-200">
      {status}
    </span>
  )
}

function fmtIst(iso: string | null | undefined): string {
  if (!iso) return 'Not yet run'
  try {
    return new Date(iso).toLocaleString('en-IN', {
      timeZone: 'Asia/Kolkata',
      dateStyle: 'medium',
      timeStyle: 'short',
    }) + ' IST'
  } catch {
    return iso
  }
}

export default function App() {
  const [tab, setTab] = useState<TabId>('overview')
  const [loading, setLoading] = useState(true)
  const [settings, setSettings] = useState<SettingsData | null>(null)
  const [posts, setPosts] = useState<PostRecord[]>([])
  const [publications, setPublications] = useState<PublicationAttempt[]>([])
  const [pubState, setPubState] = useState<PublishingState | null>(null)
  const [analytics, setAnalytics] = useState<AnalyticsData | null>(null)
  const [logs, setLogs] = useState<LogEntry[]>([])

  const [catFilter, setCatFilter] = useState<string>('all')
  const [statusFilter, setStatusFilter] = useState<string>('all')
  const [selectedPost, setSelectedPost] = useState<PostRecord | null>(null)
  const [copiedId, setCopiedId] = useState<string | null>(null)

  const [repoSlug, setRepoSlug] = useState<string>(() => {
    return localStorage.getItem('morphy_gh_repo') || inferRepoFromHost()
  })

  const loadAll = async () => {
    setLoading(true)
    try {
      const bust = `?t=${Date.now()}`
      const [sRes, cRes, pRes, stRes, aRes, lRes] = await Promise.all([
        fetch(`./data/settings.json${bust}`),
        fetch(`./data/content_history.json${bust}`),
        fetch(`./data/post_history.json${bust}`),
        fetch(`./data/publishing_state.json${bust}`),
        fetch(`./data/analytics_history.json${bust}`),
        fetch(`./data/logs.json${bust}`),
      ])
      if (sRes.ok) setSettings(await sRes.json())
      if (cRes.ok) setPosts((await cRes.json()).posts || [])
      if (pRes.ok) setPublications((await pRes.json()).publications || [])
      if (stRes.ok) setPubState(await stRes.json())
      if (aRes.ok) setAnalytics(await aRes.json())
      if (lRes.ok) setLogs((await lRes.json()).entries || [])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadAll()
  }, [])

  const saveRepoSlug = (val: string) => {
    setRepoSlug(val)
    localStorage.setItem('morphy_gh_repo', val.trim())
  }

  const copyText = (text: string, id: string) => {
    navigator.clipboard.writeText(text)
    setCopiedId(id)
    setTimeout(() => setCopiedId(null), 1800)
  }

  const counts = useMemo(() => {
    const total = posts.length
    const published = posts.filter((p) => p.status === 'published').length
    const ready = posts.filter((p) => p.status === 'ready_to_publish').length
    const failed = posts.filter((p) => p.status === 'failed').length
    return { total, published, ready, failed }
  }, [posts])

  const filteredPosts = useMemo(() => {
    return posts.filter((p) => {
      if (catFilter !== 'all' && p.category !== catFilter) return false
      if (statusFilter !== 'all' && p.status !== statusFilter) return false
      return true
    })
  }, [posts, catFilter, statusFilter])

  // Latest image per template code for Template Previews
  const templateSampleMap = useMemo(() => {
    const map: Record<string, PostRecord> = {}
    for (const p of posts) {
      if (!map[p.template_code]) map[p.template_code] = p
    }
    return map
  }, [posts])

  const ghActionsBase = repoSlug ? `https://github.com/${repoSlug}/actions/workflows` : null

  const navItems: Array<{ id: TabId; label: string; icon: React.ReactNode }> = [
    { id: 'overview', label: 'Overview', icon: <LayoutDashboard className="w-4 h-4" /> },
    { id: 'history', label: 'Content History', icon: <ImageIcon className="w-4 h-4" /> },
    { id: 'upcoming', label: 'Schedule & Queue', icon: <CalendarClock className="w-4 h-4" /> },
    { id: 'publishing', label: 'Published & Failed', icon: <CheckCircle2 className="w-4 h-4" /> },
    { id: 'templates', label: 'Templates (15)', icon: <FileCode2 className="w-4 h-4" /> },
    { id: 'analytics', label: 'Analytics', icon: <BarChart3 className="w-4 h-4" /> },
    { id: 'workflows', label: 'Automation & Triggers', icon: <GitBranch className="w-4 h-4" /> },
  ]

  return (
    <div className="min-h-screen flex flex-col bg-[#FCFCFB]">
      {/* Top Bar */}
      <header className="sticky top-0 z-30 bg-white border-b border-slate-200 px-6 py-3.5">
        <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <img
              src="./assets/brand/logo.png"
              alt="Morphy Chess Academy"
              className="h-10 w-auto object-contain"
            />
            <div className="hidden sm:block h-7 w-px bg-slate-200" />
            <div>
              <div className="text-xs font-bold uppercase tracking-wider text-morphy-gold">
                GitHub-Only Zero-Server Automation
              </div>
              <div className="text-sm font-semibold text-morphy-navy">
                Instagram Content &amp; Publishing Monitor
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-morphy-surface border border-slate-200 px-3 py-1 text-xs font-medium text-morphy-navy">
              <Clock className="w-3.5 h-3.5 text-morphy-gold" />
              Daily 6:00 PM IST (12:30 UTC)
            </span>
            <button
              onClick={loadAll}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-morphy-navy hover:bg-slate-50 transition"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
              Reload JSON
            </button>
            {ghActionsBase && (
              <a
                href={`${ghActionsBase}/daily-content.yml`}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-lg bg-morphy-navy px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-morphy-blue transition"
              >
                <Play className="w-3.5 h-3.5 text-morphy-gold" />
                Trigger Workflow
              </a>
            )}
          </div>
        </div>
      </header>

      {/* Static Architecture Transparency Notice */}
      <div className="bg-[#E9EFF7]/70 border-b border-slate-200 px-6 py-2.5 text-xs text-morphy-navy">
        <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-morphy-navy shrink-0" />
            <span>
              <strong>Static GitHub Pages Dashboard:</strong> Reads live JSON files committed by GitHub Actions (
              <code>data/*.json</code>). No local server, desktop PC, or database required.
            </span>
          </div>
          <div className="flex items-center gap-2">
            <label className="font-semibold">GitHub Repo:</label>
            <input
              type="text"
              placeholder="owner/insta_chess_automation"
              value={repoSlug}
              onChange={(e) => saveRepoSlug(e.target.value)}
              className="rounded border border-slate-300 bg-white px-2 py-0.5 text-xs text-morphy-navy w-56"
            />
          </div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <nav className="bg-white border-b border-slate-200 px-6">
        <div className="max-w-7xl mx-auto flex items-center gap-1 overflow-x-auto">
          {navItems.map((item) => {
            const active = tab === item.id
            return (
              <button
                key={item.id}
                onClick={() => setTab(item.id)}
                className={`inline-flex items-center gap-2 px-4 py-3 text-sm font-semibold border-b-2 whitespace-nowrap transition ${
                  active
                    ? 'border-morphy-gold text-morphy-navy'
                    : 'border-transparent text-slate-500 hover:text-morphy-navy'
                }`}
              >
                {item.icon}
                {item.label}
              </button>
            )
          })}
        </div>
      </nav>

      {/* Main Content */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-6 py-8">
        {/* OVERVIEW TAB */}
        {tab === 'overview' && (
          <div className="space-y-8">
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
              <div className="rounded-2xl bg-white border border-slate-200 p-5 shadow-sm">
                <div className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Total Generated Posts
                </div>
                <div className="mt-2 text-3xl font-extrabold text-morphy-navy font-heading">
                  {counts.total}
                </div>
                <div className="mt-1 text-xs text-slate-500">Stored in data/content_history.json</div>
              </div>

              <div className="rounded-2xl bg-white border border-slate-200 p-5 shadow-sm">
                <div className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Published on Instagram
                </div>
                <div className="mt-2 text-3xl font-extrabold text-emerald-700 font-heading">
                  {counts.published}
                </div>
                <div className="mt-1 text-xs text-slate-500">Confirmed Meta Media IDs</div>
              </div>

              <div className="rounded-2xl bg-white border border-slate-200 p-5 shadow-sm">
                <div className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Ready / Pending Queue
                </div>
                <div className="mt-2 text-3xl font-extrabold text-amber-600 font-heading">
                  {counts.ready}
                </div>
                <div className="mt-1 text-xs text-slate-500">Passed 10-point QA &amp; Stockfish</div>
              </div>

              <div className="rounded-2xl bg-white border border-slate-200 p-5 shadow-sm">
                <div className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Failed Posts
                </div>
                <div className="mt-2 text-3xl font-extrabold text-rose-600 font-heading">
                  {counts.failed}
                </div>
                <div className="mt-1 text-xs text-slate-500">
                  Consecutive errors: {pubState?.consecutive_failures ?? 0}
                </div>
              </div>
            </div>

            {/* Automation Health + Latest Post */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="lg:col-span-1 rounded-2xl bg-white border border-slate-200 p-6 shadow-sm space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="text-lg font-bold text-morphy-navy">Automation Status</h2>
                  <Activity className="w-5 h-5 text-morphy-gold" />
                </div>
                <div className="space-y-3 text-sm">
                  <div className="flex justify-between py-1.5 border-b border-slate-100">
                    <span className="text-slate-500">Scheduler</span>
                    <span className="font-semibold text-morphy-navy">GitHub Actions Cron</span>
                  </div>
                  <div className="flex justify-between py-1.5 border-b border-slate-100">
                    <span className="text-slate-500">Daily Schedule</span>
                    <span className="font-semibold text-morphy-navy">
                      {settings?.automation.posting_time_ist ?? '18:00'} IST (12:30 UTC)
                    </span>
                  </div>
                  <div className="flex justify-between py-1.5 border-b border-slate-100">
                    <span className="text-slate-500">Last Run</span>
                    <span className="font-semibold text-morphy-navy text-right">
                      {fmtIst(pubState?.last_run_utc)}
                    </span>
                  </div>
                  <div className="flex justify-between py-1.5 border-b border-slate-100">
                    <span className="text-slate-500">Last Status</span>
                    <StatusBadge status={pubState?.last_status || 'idle'} />
                  </div>
                  <div className="flex justify-between py-1.5">
                    <span className="text-slate-500">IG Token Status</span>
                    <span className="font-semibold text-morphy-navy capitalize">
                      {pubState?.token_status || 'unverified'}
                    </span>
                  </div>
                </div>

                {pubState?.last_error && (
                  <div className="rounded-xl bg-rose-50 border border-rose-200 p-3 text-xs text-rose-800">
                    <strong>Last Error:</strong> {pubState.last_error}
                  </div>
                )}
              </div>

              {/* Latest Generated Post */}
              <div className="lg:col-span-2 rounded-2xl bg-white border border-slate-200 p-6 shadow-sm">
                <div className="flex items-center justify-between mb-4">
                  <h2 className="text-lg font-bold text-morphy-navy">Latest Generated Post</h2>
                  <button
                    onClick={() => setTab('history')}
                    className="text-xs font-semibold text-morphy-blue hover:underline"
                  >
                    View all posts →
                  </button>
                </div>
                {posts[0] ? (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6 items-start">
                    <img
                      src={`./${posts[0].image_repo_path}`}
                      alt={posts[0].headline}
                      className="w-full max-w-[280px] mx-auto rounded-xl border border-slate-200 shadow-sm cursor-pointer"
                      onClick={() => setSelectedPost(posts[0])}
                    />
                    <div className="space-y-3">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="rounded-full bg-morphy-yellow px-2.5 py-0.5 text-xs font-bold text-morphy-navy">
                          {posts[0].template_code} • {CATEGORY_LABELS[posts[0].category] || posts[0].category}
                        </span>
                        <StatusBadge status={posts[0].status} />
                      </div>
                      <h3 className="text-xl font-extrabold text-morphy-navy">{posts[0].headline}</h3>
                      <p className="text-sm text-slate-600 line-clamp-4 whitespace-pre-line">
                        {posts[0].caption}
                      </p>
                      <div className="text-xs text-slate-500 flex flex-wrap gap-3">
                        <span>QA Score: <strong>{posts[0].quality_report.score}/100</strong></span>
                        <span>UID: <code>{posts[0].post_uid}</code></span>
                        <span>Source: <code>{posts[0].generation_source}</code></span>
                      </div>
                      <div className="pt-2 flex gap-2">
                        <button
                          onClick={() => setSelectedPost(posts[0])}
                          className="rounded-lg bg-morphy-navy px-3.5 py-2 text-xs font-semibold text-white hover:bg-morphy-blue"
                        >
                          Inspect Full Details
                        </button>
                        <button
                          onClick={() => copyText(posts[0].caption, posts[0].post_uid)}
                          className="rounded-lg border border-slate-200 px-3.5 py-2 text-xs font-semibold text-morphy-navy hover:bg-slate-50 inline-flex items-center gap-1"
                        >
                          <Copy className="w-3.5 h-3.5" />
                          {copiedId === posts[0].post_uid ? 'Copied!' : 'Copy Caption'}
                        </button>
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="py-12 text-center text-sm text-slate-500">
                    No generated posts found yet. Run the Daily Content workflow in Test Mode to generate your first post.
                  </div>
                )}
              </div>
            </div>

            {/* Recent Logs */}
            <div className="rounded-2xl bg-white border border-slate-200 p-6 shadow-sm">
              <h2 className="text-lg font-bold text-morphy-navy mb-4">Recent Workflow Logs</h2>
              <div className="space-y-2 max-h-64 overflow-y-auto">
                {logs.slice(0, 10).map((entry, idx) => (
                  <div
                    key={idx}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-morphy-surface px-3.5 py-2 text-xs"
                  >
                    <div className="flex items-center gap-2.5">
                      <span
                        className={`font-bold px-2 py-0.5 rounded ${
                          entry.level === 'ERROR'
                            ? 'bg-rose-100 text-rose-800'
                            : entry.level === 'WARNING'
                            ? 'bg-amber-100 text-amber-800'
                            : 'bg-emerald-100 text-emerald-800'
                        }`}
                      >
                        {entry.level}
                      </span>
                      <span className="font-semibold text-morphy-navy">[{entry.stage}]</span>
                      <span className="text-slate-700">{entry.message}</span>
                    </div>
                    <span className="text-slate-400">{fmtIst(entry.timestamp_utc)}</span>
                  </div>
                ))}
                {logs.length === 0 && (
                  <div className="text-sm text-slate-500">No workflow logs recorded yet.</div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* CONTENT HISTORY TAB */}
        {tab === 'history' && (
          <div className="space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <h1 className="text-2xl font-extrabold text-morphy-navy">Content History</h1>
                <p className="text-sm text-slate-500">
                  Every generated post, Stockfish verification result, caption, and 1080×1350 JPEG image.
                </p>
              </div>
              <div className="flex flex-wrap gap-3">
                <select
                  value={catFilter}
                  onChange={(e) => setCatFilter(e.target.value)}
                  className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-morphy-navy"
                >
                  <option value="all">All Categories</option>
                  {Object.entries(CATEGORY_LABELS).map(([k, v]) => (
                    <option key={k} value={k}>
                      {v}
                    </option>
                  ))}
                </select>
                <select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}
                  className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-morphy-navy"
                >
                  <option value="all">All Statuses</option>
                  <option value="ready_to_publish">Ready to Publish</option>
                  <option value="published">Published</option>
                  <option value="failed">Failed</option>
                </select>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {filteredPosts.map((post) => (
                <div
                  key={post.post_uid}
                  className="rounded-2xl bg-white border border-slate-200 overflow-hidden shadow-sm flex flex-col"
                >
                  <div
                    className="bg-slate-100 cursor-pointer overflow-hidden aspect-[4/5]"
                    onClick={() => setSelectedPost(post)}
                  >
                    <img
                      src={`./${post.image_repo_path}`}
                      alt={post.headline}
                      className="w-full h-full object-cover hover:scale-[1.02] transition"
                    />
                  </div>
                  <div className="p-4 flex-1 flex flex-col justify-between space-y-3">
                    <div className="space-y-2">
                      <div className="flex items-center justify-between gap-2">
                        <span className="rounded-full bg-morphy-yellow px-2.5 py-0.5 text-xs font-bold text-morphy-navy">
                          {post.template_code} • {CATEGORY_LABELS[post.category] || post.category}
                        </span>
                        <StatusBadge status={post.status} />
                      </div>
                      <h3 className="font-bold text-morphy-navy line-clamp-1">{post.headline}</h3>
                      <p className="text-xs text-slate-600 line-clamp-3">{post.caption}</p>
                    </div>

                    <div className="pt-2 border-t border-slate-100 flex items-center justify-between text-xs text-slate-500">
                      <span>QA {post.quality_report.score}/100</span>
                      <div className="flex gap-2">
                        <button
                          onClick={() => copyText(post.post_uid, `uid-${post.post_uid}`)}
                          className="text-morphy-blue font-semibold hover:underline"
                        >
                          {copiedId === `uid-${post.post_uid}` ? 'UID Copied' : `UID: ${post.post_uid}`}
                        </button>
                        <button
                          onClick={() => setSelectedPost(post)}
                          className="font-semibold text-morphy-navy hover:underline"
                        >
                          Details
                        </button>
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* UPCOMING & SCHEDULE TAB */}
        {tab === 'upcoming' && (
          <div className="space-y-6">
            <div>
              <h1 className="text-2xl font-extrabold text-morphy-navy">Schedule, Rotation &amp; Pending Queue</h1>
              <p className="text-sm text-slate-500">
                Daily automation runs on GitHub Actions at <strong>12:30 UTC (6:00 PM IST)</strong>.
              </p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="rounded-2xl bg-white border border-slate-200 p-6 shadow-sm space-y-4">
                <h2 className="text-lg font-bold text-morphy-navy">Category Distribution Weights</h2>
                <div className="space-y-3">
                  {Object.entries(settings?.automation.category_weights || {}).map(([cat, weight]) => (
                    <div key={cat}>
                      <div className="flex justify-between text-sm mb-1">
                        <span className="font-semibold text-morphy-navy">
                          {CATEGORY_LABELS[cat] || cat}
                        </span>
                        <span className="text-slate-600">{weight}%</span>
                      </div>
                      <div className="h-2.5 rounded-full bg-slate-100 overflow-hidden">
                        <div
                          className="h-full bg-morphy-navy rounded-full"
                          style={{ width: `${Math.min(100, weight)}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
                <div className="rounded-xl bg-morphy-surface p-3.5 text-xs text-slate-600">
                  <strong>Topic Cooldown:</strong> {settings?.automation.topic_cooldown_days ?? 7} days between
                  repeating the same puzzle/tip/quote topic. Student Spotlight (<code>T07</code>) is excluded from
                  auto-rotation until an authorized photo &amp; milestone is added to <code>data/settings.json</code>.
                </div>
              </div>

              <div className="rounded-2xl bg-white border border-slate-200 p-6 shadow-sm space-y-4">
                <h2 className="text-lg font-bold text-morphy-navy">Ready / Unpublished Posts Queue</h2>
                {posts.filter((p) => p.status !== 'published').length > 0 ? (
                  <div className="space-y-3">
                    {posts
                      .filter((p) => p.status !== 'published')
                      .map((p) => (
                        <div
                          key={p.post_uid}
                          className="flex items-center justify-between gap-3 rounded-xl border border-slate-200 p-3"
                        >
                          <div className="flex items-center gap-3">
                            <img
                              src={`./${p.image_repo_path}`}
                              alt={p.headline}
                              className="w-12 h-15 object-cover rounded border border-slate-200"
                            />
                            <div>
                              <div className="text-sm font-bold text-morphy-navy">{p.headline}</div>
                              <div className="text-xs text-slate-500">
                                {p.template_code} • UID: <code>{p.post_uid}</code>
                              </div>
                            </div>
                          </div>
                          <div className="flex items-center gap-2">
                            <StatusBadge status={p.status} />
                            <button
                              onClick={() => copyText(p.post_uid, `q-${p.post_uid}`)}
                              className="rounded border border-slate-200 px-2.5 py-1 text-xs font-semibold text-morphy-navy hover:bg-slate-50"
                            >
                              {copiedId === `q-${p.post_uid}` ? 'Copied' : 'Copy UID'}
                            </button>
                          </div>
                        </div>
                      ))}
                  </div>
                ) : (
                  <p className="text-sm text-slate-500">All generated posts have already been published.</p>
                )}
              </div>
            </div>
          </div>
        )}

        {/* PUBLISHED & FAILED TAB */}
        {tab === 'publishing' && (
          <div className="space-y-6">
            <div>
              <h1 className="text-2xl font-extrabold text-morphy-navy">Instagram Publishing History</h1>
              <p className="text-sm text-slate-500">
                Idempotent publishing ledger from <code>data/post_history.json</code>. Duplicate posts are blocked automatically.
              </p>
            </div>

            <div className="rounded-2xl bg-white border border-slate-200 overflow-hidden shadow-sm">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-morphy-surface border-b border-slate-200 text-xs uppercase text-slate-500">
                    <tr>
                      <th className="px-4 py-3">Post UID</th>
                      <th className="px-4 py-3">Headline</th>
                      <th className="px-4 py-3">Status</th>
                      <th className="px-4 py-3">Instagram Media ID</th>
                      <th className="px-4 py-3">Host Mode</th>
                      <th className="px-4 py-3">Attempted (IST)</th>
                      <th className="px-4 py-3">Error / Link</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {publications.map((pub, i) => (
                      <tr key={i} className="hover:bg-slate-50">
                        <td className="px-4 py-3 font-mono text-xs">{pub.post_uid}</td>
                        <td className="px-4 py-3 font-semibold text-morphy-navy">{pub.headline || '—'}</td>
                        <td className="px-4 py-3">
                          <StatusBadge status={pub.status} />
                        </td>
                        <td className="px-4 py-3 font-mono text-xs">{pub.ig_media_id || '—'}</td>
                        <td className="px-4 py-3 text-xs">{pub.host_mode || '—'}</td>
                        <td className="px-4 py-3 text-xs text-slate-500">{fmtIst(pub.attempted_at_utc)}</td>
                        <td className="px-4 py-3 text-xs">
                          {pub.permalink ? (
                            <a
                              href={pub.permalink}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex items-center gap-1 text-morphy-blue font-semibold hover:underline"
                            >
                              View Post <ExternalLink className="w-3 h-3" />
                            </a>
                          ) : pub.error_message ? (
                            <span className="text-rose-700">{pub.error_message}</span>
                          ) : (
                            '—'
                          )}
                        </td>
                      </tr>
                    ))}
                    {publications.length === 0 && (
                      <tr>
                        <td colSpan={7} className="px-4 py-10 text-center text-slate-500">
                          No Instagram publish attempts recorded yet. Run <code>manual-publish.yml</code> or enable
                          Publish Mode in <code>daily-content.yml</code> once Meta secrets are configured.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* TEMPLATES TAB */}
        {tab === 'templates' && (
          <div className="space-y-6">
            <div>
              <h1 className="text-2xl font-extrabold text-morphy-navy">Approved Morphy Chess Academy Templates</h1>
              <p className="text-sm text-slate-500">
                15 reusable 1080×1350 (4:5) templates preserving official logo, Plus Jakarta Sans + Inter, and verified board diagrams.
              </p>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {(settings?.templates || []).map((tpl) => {
                const sample = templateSampleMap[tpl.code]
                const previewSrc = sample
                  ? `./${sample.image_repo_path}`
                  : `./assets/template_previews/${tpl.code}.jpg`
                return (
                  <div key={tpl.code} className="rounded-2xl bg-white border border-slate-200 overflow-hidden shadow-sm">
                    <div className="bg-slate-100 aspect-[4/5] flex items-center justify-center overflow-hidden">
                      <img
                        src={previewSrc}
                        alt={tpl.name}
                        onError={(e) => {
                          ;(e.currentTarget as HTMLImageElement).style.display = 'none'
                        }}
                        className="w-full h-full object-cover"
                      />
                    </div>
                    <div className="p-4 space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="rounded-full bg-morphy-yellow px-2.5 py-0.5 text-xs font-extrabold text-morphy-navy">
                          {tpl.code}
                        </span>
                        <span className="text-xs font-medium text-slate-500">{tpl.dimensions} JPEG</span>
                      </div>
                      <h3 className="font-bold text-morphy-navy">{tpl.name}</h3>
                      <div className="text-xs text-slate-600">
                        <strong>Default CTA:</strong> {tpl.default_cta}
                      </div>
                      <div className="text-xs text-slate-500">
                        <strong>Footer:</strong> {tpl.default_footer}
                      </div>
                      {tpl.code === 'T07' && (
                        <div className="rounded-lg bg-amber-50 border border-amber-200 p-2 text-[11px] text-amber-800">
                          Requires parent-authorized student photo &amp; verified milestone in <code>data/settings.json</code>.
                        </div>
                      )}
                    </div>
                  </div>
                )
              })}
            </div>
          </div>
        )}

        {/* ANALYTICS TAB */}
        {tab === 'analytics' && (
          <div className="space-y-6">
            <div>
              <h1 className="text-2xl font-extrabold text-morphy-navy">Real Instagram Analytics History</h1>
              <p className="text-sm text-slate-500">
                Displays only real Meta Graph API Insights synced into <code>data/analytics_history.json</code> (never fabricated).
              </p>
            </div>

            {analytics && analytics.records.length > 0 ? (
              <div className="space-y-6">
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  {Object.entries(analytics.category_totals).map(([cat, stats]) => (
                    <div key={cat} className="rounded-2xl bg-white border border-slate-200 p-5 shadow-sm">
                      <div className="text-xs font-bold uppercase text-morphy-gold">
                        {CATEGORY_LABELS[cat] || cat}
                      </div>
                      <div className="mt-2 text-2xl font-extrabold text-morphy-navy">
                        {stats.reach} Reach
                      </div>
                      <div className="mt-1 text-xs text-slate-500">
                        {stats.posts} posts • {stats.views} views • {stats.likes} likes • {stats.saved} saves
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div className="rounded-2xl bg-white border border-slate-200 p-10 text-center space-y-3 shadow-sm">
                <BarChart3 className="w-10 h-10 text-morphy-navy mx-auto opacity-60" />
                <h3 className="text-lg font-bold text-morphy-navy">No Instagram Insights Synced Yet</h3>
                <p className="text-sm text-slate-500 max-w-xl mx-auto">
                  Once you add <code>IG_USER_ID</code> and <code>IG_ACCESS_TOKEN</code> to GitHub Secrets and publish
                  posts, run the <strong>Manual Publish / Sync Analytics</strong> workflow with{' '}
                  <code>sync_analytics_only = true</code> to populate real reach, views, likes, comments, shares, and saves.
                </p>
              </div>
            )}
          </div>
        )}

        {/* WORKFLOWS & MANUAL TRIGGER INSTRUCTIONS TAB */}
        {tab === 'workflows' && (
          <div className="space-y-6">
            <div>
              <h1 className="text-2xl font-extrabold text-morphy-navy">GitHub Actions Automation &amp; Trigger Guide</h1>
              <p className="text-sm text-slate-500">
                All execution runs natively on GitHub Actions Linux runners at ₹0 cost.
              </p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="rounded-2xl bg-white border border-slate-200 p-6 shadow-sm space-y-3">
                <div className="inline-flex items-center gap-2 rounded-full bg-morphy-yellow px-3 py-1 text-xs font-bold text-morphy-navy">
                  <Sparkles className="w-3.5 h-3.5" /> daily-content.yml
                </div>
                <h3 className="text-lg font-bold text-morphy-navy">Daily 6:00 PM IST Pipeline</h3>
                <p className="text-xs text-slate-600 leading-relaxed">
                  Runs automatically via <code>cron: &quot;30 12 * * *&quot;</code> (12:30 UTC = 18:00 IST) or manually via{' '}
                  <strong>Run workflow</strong>. Generates content, verifies chess with Stockfish, renders 1080×1350 JPEG,
                  runs 10-point QA, commits to git, and publishes only if <code>publish_mode=true</code> or{' '}
                  <code>AUTO_PUBLISH_ENABLED=true</code>.
                </p>
                {ghActionsBase && (
                  <a
                    href={`${ghActionsBase}/daily-content.yml`}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1.5 text-xs font-bold text-morphy-blue hover:underline"
                  >
                    Open daily-content.yml <ExternalLink className="w-3.5 h-3.5" />
                  </a>
                )}
              </div>

              <div className="rounded-2xl bg-white border border-slate-200 p-6 shadow-sm space-y-3">
                <div className="inline-flex items-center gap-2 rounded-full bg-slate-100 px-3 py-1 text-xs font-bold text-morphy-navy">
                  <Play className="w-3.5 h-3.5" /> manual-publish.yml
                </div>
                <h3 className="text-lg font-bold text-morphy-navy">Manual Publish / Retry / Insights</h3>
                <p className="text-xs text-slate-600 leading-relaxed">
                  Trigger manually to publish a specific <code>post_uid</code>, run a <code>dry_run</code> check of the
                  public HTTPS image URL, or refresh real Instagram Insights metrics.
                </p>
                {ghActionsBase && (
                  <a
                    href={`${ghActionsBase}/manual-publish.yml`}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1.5 text-xs font-bold text-morphy-blue hover:underline"
                  >
                    Open manual-publish.yml <ExternalLink className="w-3.5 h-3.5" />
                  </a>
                )}
              </div>

              <div className="rounded-2xl bg-white border border-slate-200 p-6 shadow-sm space-y-3">
                <div className="inline-flex items-center gap-2 rounded-full bg-emerald-50 px-3 py-1 text-xs font-bold text-emerald-700">
                  <GitBranch className="w-3.5 h-3.5" /> deploy-dashboard.yml
                </div>
                <h3 className="text-lg font-bold text-morphy-navy">GitHub Pages Static Deploy</h3>
                <p className="text-xs text-slate-600 leading-relaxed">
                  Automatically rebuilds and deploys this static React dashboard whenever <code>data/</code>,{' '}
                  <code>generated/</code>, or <code>dashboard/</code> updates.
                </p>
                {ghActionsBase && (
                  <a
                    href={`${ghActionsBase}/deploy-dashboard.yml`}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1.5 text-xs font-bold text-morphy-blue hover:underline"
                  >
                    Open deploy-dashboard.yml <ExternalLink className="w-3.5 h-3.5" />
                  </a>
                )}
              </div>
            </div>

            <div className="rounded-2xl bg-white border border-slate-200 p-6 shadow-sm space-y-4">
              <h2 className="text-lg font-bold text-morphy-navy">How to Test Safely Without Posting</h2>
              <ol className="list-decimal list-inside space-y-2 text-sm text-slate-700">
                <li>Open your GitHub repository → <strong>Actions</strong> → <strong>Daily Morphy Chess Content &amp; Publish</strong>.</li>
                <li>Click <strong>Run workflow</strong>, pick any category (or <code>auto</code>), leave <strong>publish_mode = false</strong>, and check <strong>force_generate = true</strong>.</li>
                <li>Inspect the generated 1080×1350 JPEG and 10-point QA score right here after Pages finishes redeploying.</li>
                <li>When ready to publish live, set <code>IG_USER_ID</code> &amp; <code>IG_ACCESS_TOKEN</code> in <strong>Settings → Secrets and variables → Actions</strong> and either check <code>publish_mode = true</code> or trigger <code>manual-publish.yml</code> with <code>dry_run = false</code>.</li>
              </ol>
            </div>
          </div>
        )}
      </main>

      {/* Post Detail Modal */}
      {selectedPost && (
        <div
          className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4"
          onClick={() => setSelectedPost(null)}
        >
          <div
            className="bg-white rounded-2xl max-w-4xl w-full max-h-[90vh] overflow-y-auto p-6 shadow-2xl grid grid-cols-1 md:grid-cols-2 gap-6"
            onClick={(e) => e.stopPropagation()}
          >
            <div>
              <img
                src={`./${selectedPost.image_repo_path}`}
                alt={selectedPost.headline}
                className="w-full rounded-xl border border-slate-200"
              />
            </div>
            <div className="space-y-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <span className="rounded-full bg-morphy-yellow px-2.5 py-0.5 text-xs font-bold text-morphy-navy">
                    {selectedPost.template_code} • {CATEGORY_LABELS[selectedPost.category] || selectedPost.category}
                  </span>
                  <h2 className="mt-2 text-xl font-extrabold text-morphy-navy">{selectedPost.headline}</h2>
                </div>
                <button
                  onClick={() => setSelectedPost(null)}
                  className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              <div className="rounded-xl bg-morphy-surface p-3.5 text-xs space-y-1.5">
                <div className="font-bold text-morphy-navy">Caption &amp; Hashtags</div>
                <p className="whitespace-pre-line text-slate-700">{selectedPost.caption}</p>
                <button
                  onClick={() => copyText(selectedPost.caption, 'modal-cap')}
                  className="mt-2 inline-flex items-center gap-1 font-semibold text-morphy-blue hover:underline"
                >
                  <Copy className="w-3.5 h-3.5" />
                  {copiedId === 'modal-cap' ? 'Copied!' : 'Copy full caption'}
                </button>
              </div>

              {selectedPost.chess_verification && (
                <div className="rounded-xl border border-slate-200 p-3.5 text-xs space-y-1">
                  <div className="font-bold text-morphy-navy">
                    Stockfish Verification ({selectedPost.chess_verification.engine})
                  </div>
                  <div>
                    <strong>Best Move:</strong> {selectedPost.chess_verification.best_move_san} |{' '}
                    <strong>Side:</strong> {selectedPost.chess_verification.side_to_move}
                  </div>
                  {selectedPost.chess_verification.mistake_move_san && (
                    <div>
                      <strong>Avoid Mistake:</strong> {selectedPost.chess_verification.mistake_move_san}
                    </div>
                  )}
                  <div className="font-mono text-[11px] text-slate-500 break-all">
                    FEN: {selectedPost.chess_verification.fen}
                  </div>
                </div>
              )}

              <div className="space-y-1.5">
                <div className="text-xs font-bold text-morphy-navy">
                  10-Point Quality Gate ({selectedPost.quality_report.score}/100)
                </div>
                <div className="grid grid-cols-1 gap-1 max-h-44 overflow-y-auto">
                  {Object.entries(selectedPost.quality_report.checks).map(([key, item]) => (
                    <div key={key} className="flex items-center justify-between text-xs bg-slate-50 px-2.5 py-1.5 rounded">
                      <span className="font-medium text-slate-700">{key}</span>
                      {item.passed ? (
                        <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
                      ) : (
                        <AlertTriangle className="w-4 h-4 text-rose-600 shrink-0" />
                      )}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
