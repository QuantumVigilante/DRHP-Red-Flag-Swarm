import React, { useEffect, useMemo, useState } from 'react';
import {
  AlertTriangle,
  ArrowUpRight,
  BarChart3,
  BookOpen,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Download,
  FileSearch,
  GitBranch,
  Layers,
  Scale,
  Search,
  ShieldAlert,
  Upload,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

const SEVERITY_STYLES = {
  critical: { badge: 'bg-red-50 text-[#B91C1C] border-red-200', border: 'border-l-[#B91C1C]', label: 'CRITICAL RED FLAG' },
  high: { badge: 'bg-amber-50 text-[#B45309] border-amber-200', border: 'border-l-[#B45309]', label: 'HIGH WARNING' },
  medium: { badge: 'bg-slate-100 text-slate-700 border-slate-200', border: 'border-l-slate-500', label: 'MEDIUM / WATCH' },
  info: { badge: 'bg-emerald-50 text-[#15803D] border-emerald-200', border: 'border-l-[#15803D]', label: 'VERIFIED / CLEAN' },
};

const OFFER_BADGE = {
  'Pure OFS': 'bg-red-50 text-[#B91C1C] border-red-200',
  Hybrid: 'bg-amber-50 text-[#B45309] border-amber-200',
  'Pure Fresh': 'bg-emerald-50 text-[#15803D] border-emerald-200',
};

function parseUploadedBlackboard(raw, fileName) {
  const rawEntries = Array.isArray(raw.entries)
    ? raw.entries
    : raw.entries && typeof raw.entries === 'object'
      ? Object.entries(raw.entries).map(([id, v]) => ({ id, ...(typeof v === 'object' ? v : { content: String(v) }) }))
      : [];

  const entries = rawEntries.map((e, i) => {
    const src = e.source && typeof e.source === 'object' ? e.source : {};
    const content = String(e.content || e.summary || e.text || '');
    const evidence = String(src.evidence || src.quote || e.evidence || '');
    const pageMatch = (content + ' ' + evidence).match(/\[PAGE\s+(\d+)\]|page\s+(\d+)/i);
    return {
      id: String(e.id || e.entry_id || `e${i + 1}`),
      type: String(e.type || e.kind || 'observation').toLowerCase(),
      iteration: Number(e.iteration ?? e.created_at_iteration ?? 0) || 0,
      content,
      sourceDoc: String(src.document || src.file || e.source_document || 'uploaded_blackboard'),
      evidence,
      page: pageMatch ? Number(pageMatch[1] || pageMatch[2]) : null,
      supports: Array.isArray(e.supports) ? e.supports : [],
      contradicts: Array.isArray(e.contradicts) ? e.contradicts : [],
      createdBy: String(e.created_by || e.agent || 'worker'),
    };
  });

  const maxIter = entries.reduce((m, e) => Math.max(m, e.iteration), 0);
  const trace = [];
  const running = { observation: 0, calculation: 0, analysis: 0, gap: 0, strategy: 0 };
  for (let it = 0; it <= maxIter; it++) {
    entries
      .filter((e) => e.iteration === it)
      .forEach((e) => {
        const t = e.type.replace(/s$/, '');
        if (t.startsWith('obs')) running.observation++;
        else if (t.startsWith('calc')) running.calculation++;
        else if (t.startsWith('analys')) running.analysis++;
        else if (t.startsWith('gap')) running.gap++;
        else if (t.startsWith('strat')) running.strategy++;
        else running.observation++;
      });
    trace.push({
      iteration: it,
      observations: running.observation,
      calculations: running.calculation,
      analyses: running.analysis,
      gaps: running.gap,
      strategies: running.strategy,
      totalEntries: running.observation + running.calculation + running.analysis + running.gap + running.strategy,
    });
  }

  const findings = entries
    .filter((e) => ['analysis', 'analyses', 'calculation', 'gap'].includes(e.type) || e.contradicts.length > 0)
    .slice(0, 30)
    .map((e, idx) => ({
      id: `live-${idx + 1}`,
      severity: e.contradicts.length > 0 ? 'critical' : e.type === 'gap' ? 'medium' : 'high',
      category: e.type.toUpperCase(),
      headline: e.content.split('.')[0].slice(0, 120) || `Blackboard Entry ${e.id}`,
      summary: e.content,
      metric: `Iter ${e.iteration} · ${e.id}`,
      pageRef: e.page ? `PAGE ${e.page}` : 'Cited in source',
      sourceDoc: e.sourceDoc,
      verbatimQuote: e.evidence || e.content,
      supportingEntryIds: [e.id, ...e.supports],
      contradictingEntryIds: e.contradicts,
      dataOrigin: 'live_uploaded_blackboard',
    }));

  const crit = findings.filter((f) => f.severity === 'critical').length;
  const high = findings.filter((f) => f.severity === 'high').length;
  const cleanName = fileName.replace(/\.json$/i, '').replace(/[_-]+/g, ' ');

  return {
    id: `uploaded_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
    name: `Live Swarm: ${cleanName}`,
    filingDate: 'Live Upload',
    filingType: 'Blackboard JSON',
    sector: 'Local Irys Swarm Run',
    offerType: 'Hybrid',
    issueSizeLabel: `${entries.length} entries`,
    issueSummary: `Loaded live from ${fileName} (${entries.length} blackboard entries across ${maxIter + 1} iterations).`,
    fy26RevenueCr: null,
    fy26PatCr: null,
    dataStatus: 'live_swarm_run',
    riskScore: Math.min(98, 25 + crit * 20 + high * 8),
    stats: {
      pagesAudited: 'Local PDF',
      chaptersSplit: new Set(entries.map((e) => e.sourceDoc)).size,
      redFlagsFound: findings.length,
      criticalCount: crit,
      highCount: high,
      swarmEntries: entries.length,
      signalsGenerated: Array.isArray(raw.signals) ? raw.signals.length : 0,
      iterations: maxIter,
      costUsd: null,
      totalTokens: null,
    },
    findings,
    trace,
    blackboardSample: entries,
  };
}

export default function App() {
  const [data, setData] = useState(null);
  const [activeTab, setActiveTab] = useState('leaderboard');
  const [selectedId, setSelectedId] = useState('');
  const [boardSearch, setBoardSearch] = useState('');
  const [offerFilter, setOfferFilter] = useState('all');
  const [sortBy, setSortBy] = useState('riskScore');
  const [severityFilter, setSeverityFilter] = useState('all');
  const [categoryFilter, setCategoryFilter] = useState('all');
  const [expandedCards, setExpandedCards] = useState({});
  const [traceIter, setTraceIter] = useState(0);
  const [entryQuery, setEntryQuery] = useState('');
  const [entryTypeFilter, setEntryTypeFilter] = useState('all');
  const [uploadError, setUploadError] = useState('');
  const [scorecardModels, setScorecardModels] = useState([]);

  useEffect(() => {
    fetch('/data/audits.json')
      .then((r) => r.json())
      .then((json) => {
        setData(json);
        setScorecardModels(json.benchmark?.models || []);
        if (json.companies?.length) setSelectedId(json.companies[0].id);
      })
      .catch((err) => console.error('Failed to load audits.json', err));
  }, []);

  const companies = data?.companies || [];
  const company = useMemo(() => companies.find((c) => c.id === selectedId) || companies[0] || null, [companies, selectedId]);

  useEffect(() => {
    if (company?.trace?.length) setTraceIter(company.trace[company.trace.length - 1].iteration);
    else setTraceIter(0);
  }, [company]);

  const cohortStats = useMemo(() => {
    const catMap = {};
    let pureOfs = 0;
    let critTotal = 0;
    let liveCount = 0;
    companies.forEach((c) => {
      if (c.offerType === 'Pure OFS') pureOfs++;
      if (c.dataStatus === 'live_swarm_run') liveCount++;
      (c.findings || []).forEach((f) => {
        catMap[f.category] = (catMap[f.category] || 0) + 1;
        if (f.severity === 'critical') critTotal++;
      });
    });
    const categoryFrequency = Object.entries(catMap)
      .map(([category, count]) => ({
        category: category.length > 26 ? `${category.slice(0, 26)}…` : category,
        fullCategory: category,
        count,
      }))
      .sort((a, b) => b.count - a.count)
      .slice(0, 8);
    return { totalCompanies: companies.length, pureOfs, critTotal, liveCount, categoryFrequency };
  }, [companies]);

  const filteredLeaderboard = useMemo(() => {
    return companies
      .filter((c) => {
        if (offerFilter !== 'all' && c.offerType !== offerFilter) return false;
        if (boardSearch.trim()) {
          const q = boardSearch.toLowerCase();
          return (
            c.name.toLowerCase().includes(q) ||
            (c.sector || '').toLowerCase().includes(q) ||
            (c.issueSizeLabel || '').toLowerCase().includes(q)
          );
        }
        return true;
      })
      .sort((a, b) => {
        if (sortBy === 'riskScore') return (b.riskScore || 0) - (a.riskScore || 0);
        if (sortBy === 'critical') return (b.stats?.criticalCount || 0) - (a.stats?.criticalCount || 0);
        if (sortBy === 'revenue') return (b.fy26RevenueCr || -1) - (a.fy26RevenueCr || -1);
        return a.name.localeCompare(b.name);
      });
  }, [companies, offerFilter, boardSearch, sortBy]);

  const categories = useMemo(() => (company ? Array.from(new Set((company.findings || []).map((f) => f.category))) : []), [company]);

  const filteredFindings = useMemo(() => {
    if (!company) return [];
    return (company.findings || []).filter((f) => {
      if (severityFilter !== 'all' && f.severity !== severityFilter) return false;
      if (categoryFilter !== 'all' && f.category !== categoryFilter) return false;
      return true;
    });
  }, [company, severityFilter, categoryFilter]);

  const filteredBlackboard = useMemo(() => {
    if (!company?.blackboardSample) return [];
    return company.blackboardSample.filter((e) => {
      if (e.iteration > traceIter) return false;
      if (entryTypeFilter !== 'all' && !e.type.startsWith(entryTypeFilter)) return false;
      if (entryQuery.trim()) {
        const q = entryQuery.toLowerCase();
        return e.content.toLowerCase().includes(q) || e.sourceDoc.toLowerCase().includes(q) || e.id.toLowerCase().includes(q);
      }
      return true;
    });
  }, [company, traceIter, entryTypeFilter, entryQuery]);

  const handleMultiFileUpload = async (ev) => {
    const files = Array.from(ev.target.files || []);
    if (!files.length) return;
    setUploadError('');
    try {
      const parsedList = await Promise.all(
        files.map(
          (file) =>
            new Promise((resolve, reject) => {
              const reader = new FileReader();
              reader.onload = () => {
                try {
                  resolve(parseUploadedBlackboard(JSON.parse(String(reader.result)), file.name));
                } catch (e) {
                  reject(new Error(`Invalid JSON in ${file.name}`));
                }
              };
              reader.onerror = () => reject(new Error(`Failed reading ${file.name}`));
              reader.readAsText(file);
            })
        )
      );
      setData((prev) => ({ ...prev, companies: [...parsedList, ...(prev?.companies || [])] }));
      setSelectedId(parsedList[0].id);
      setActiveTab('trace');
    } catch (err) {
      setUploadError(err.message);
    }
  };

  const updateScoreCell = (idx, field, rawVal) => {
    const val = rawVal === '' ? null : Number(rawVal);
    setScorecardModels((prev) => prev.map((m, i) => (i === idx ? { ...m, [field]: Number.isNaN(val) ? null : val } : m)));
  };

  const exportScorecardJson = () => {
    const payload = {
      ...(data?.benchmark || {}),
      status: scorecardModels.some((m) => m.verifiedFindingsOutOf10 != null) ? 'verified_local_run' : 'pending_local_verification',
      models: scorecardModels,
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'scorecard.json';
    a.click();
    URL.revokeObjectURL(url);
  };

  if (!data || !company) {
    return (
      <div className="min-h-screen flex items-center justify-center text-sm font-mono text-[#4B5563]">
        Loading India IPO Red-Flag Index...
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#FAF9F6] text-[#111827]">
      {/* Masthead */}
      <header className="bg-white border-b border-[#E5E7EB]">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 pt-5 pb-3">
          <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
            <div>
              <div className="flex items-center gap-2 text-xs font-mono uppercase tracking-wide text-[#4B5563]">
                <span>India IPO Red-Flag Index · Dec 2026 Cohort</span>
                <span>·</span>
                <span className="text-[#111827] font-semibold">Powered by Irys Stateful Swarms</span>
              </div>
              <h1 className="font-serif text-2xl sm:text-3xl font-semibold tracking-tight mt-1">DRHP Red-Flag Swarm</h1>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              <select
                value={company.id}
                onChange={(e) => {
                  setSelectedId(e.target.value);
                  if (activeTab === 'leaderboard') setActiveTab('audit');
                }}
                className="text-sm font-medium bg-[#FAF9F6] border border-[#D1D5DB] rounded-md px-3 py-1.5 text-[#111827] max-w-[260px]"
              >
                {companies.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name} ({c.riskScore}/100)
                  </option>
                ))}
              </select>

              <label className="cursor-pointer inline-flex items-center gap-1.5 px-3.5 py-1.5 text-sm font-medium rounded-md border border-dashed border-[#9CA3AF] text-[#111827] hover:bg-slate-50">
                <Upload className="w-3.5 h-3.5" />
                <span>Load Blackboard JSON(s)</span>
                <input type="file" accept=".json" multiple onChange={handleMultiFileUpload} className="hidden" />
              </label>
            </div>
          </div>

          {uploadError && <p className="mt-2 text-xs text-[#B91C1C] font-mono">{uploadError}</p>}

          {/* Primary Navigation */}
          <nav className="mt-5 flex flex-wrap gap-6 border-t border-[#E5E7EB] pt-3 text-sm font-medium">
            <TabBtn
              active={activeTab === 'leaderboard'}
              onClick={() => setActiveTab('leaderboard')}
              icon={<BarChart3 className="w-4 h-4" />}
              label={`IPO Risk Leaderboard (${cohortStats.totalCompanies})`}
            />
            <TabBtn
              active={activeTab === 'audit'}
              onClick={() => setActiveTab('audit')}
              icon={<AlertTriangle className="w-4 h-4" />}
              label={`Deep Audit: ${company.name.split(' ')[0]}`}
            />
            <TabBtn
              active={activeTab === 'trace'}
              onClick={() => setActiveTab('trace')}
              icon={<GitBranch className="w-4 h-4" />}
              label="Swarm Blackboard Trace"
            />
            <TabBtn
              active={activeTab === 'compare'}
              onClick={() => setActiveTab('compare')}
              icon={<Scale className="w-4 h-4" />}
              label="Explore & Compare"
            />
          </nav>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-4 sm:px-6 py-6">
        {/* TAB 1: MULTI-IPO LEADERBOARD */}
        {activeTab === 'leaderboard' && (
          <div className="space-y-6">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3.5">
              <KpiCard label="SEBI Filings Indexed" value={cohortStats.totalCompanies} sub="Scales to 20+ via batch_run.py" />
              <KpiCard label="100% Pure OFS Traps" value={cohortStats.pureOfs} sub="₹0 fresh capital to issuer" accent="text-[#B91C1C]" />
              <KpiCard label="Critical Red Flags" value={cohortStats.critTotal} sub="Across 10 SEBI ICDR checks" accent="text-[#B91C1C]" />
              <KpiCard
                label="Live Swarm Receipts"
                value={`${cohortStats.liveCount} / ${cohortStats.totalCompanies}`}
                sub="Auto-upgrades on local run"
                accent="text-[#15803D]"
              />
            </div>

            <div className="bg-white border border-[#E5E7EB] rounded-lg overflow-hidden">
              <div className="p-4 border-b border-[#E5E7EB] flex flex-wrap items-center justify-between gap-3">
                <div className="relative flex-1 min-w-[220px]">
                  <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                  <input
                    value={boardSearch}
                    onChange={(e) => setBoardSearch(e.target.value)}
                    placeholder="Filter IPOs by company name, sector, or structure..."
                    className="w-full pl-9 pr-3 py-1.5 text-sm border border-[#E5E7EB] rounded-md bg-[#FAF9F6]"
                  />
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  {['all', 'Pure OFS', 'Hybrid', 'Pure Fresh'].map((t) => (
                    <button
                      key={t}
                      onClick={() => setOfferFilter(t)}
                      className={`px-2.5 py-1 text-xs font-mono rounded border transition ${
                        offerFilter === t ? 'bg-[#111827] text-white border-[#111827]' : 'bg-[#FAF9F6] text-[#4B5563] border-[#E5E7EB]'
                      }`}
                    >
                      {t}
                    </button>
                  ))}
                  <select
                    value={sortBy}
                    onChange={(e) => setSortBy(e.target.value)}
                    className="text-xs font-mono bg-[#FAF9F6] border border-[#E5E7EB] rounded px-2.5 py-1.5"
                  >
                    <option value="riskScore">Sort: Risk Score</option>
                    <option value="critical">Sort: Critical Flags</option>
                    <option value="revenue">Sort: FY26 Revenue</option>
                    <option value="name">Sort: A–Z</option>
                  </select>
                </div>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm border-collapse">
                  <thead>
                    <tr className="border-b border-[#E5E7EB] bg-[#FAF9F6] text-[11px] font-mono uppercase text-[#4B5563]">
                      <th className="py-3 px-4">Company &amp; Sector</th>
                      <th className="py-3 px-3">Structure</th>
                      <th className="py-3 px-3">FY26 Rev / PAT (₹ Cr)</th>
                      <th className="py-3 px-3 text-center">Flags (Crit/High)</th>
                      <th className="py-3 px-3 text-center">Risk Index</th>
                      <th className="py-3 px-3">Source</th>
                      <th className="py-3 px-4 text-right">Inspect</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E5E7EB]">
                    {filteredLeaderboard.map((c) => (
                      <tr
                        key={c.id}
                        onClick={() => {
                          setSelectedId(c.id);
                          setActiveTab('audit');
                        }}
                        className="hover:bg-[#FAF9F6] cursor-pointer transition"
                      >
                        <td className="py-3.5 px-4">
                          <div className="font-serif font-semibold text-[#111827]">{c.name}</div>
                          <div className="text-xs text-[#4B5563] mt-0.5">
                            {c.sector} · <span className="font-mono">{c.filingDate}</span>
                          </div>
                        </td>
                        <td className="py-3.5 px-3">
                          <span className={`text-[11px] font-mono px-2 py-0.5 rounded border ${OFFER_BADGE[c.offerType] || OFFER_BADGE.Hybrid}`}>
                            {c.offerType}
                          </span>
                          <div className="text-[11px] font-mono text-[#4B5563] mt-1">{c.issueSizeLabel}</div>
                        </td>
                        <td className="py-3.5 px-3 font-mono text-xs tabular-nums">
                          <div>Rev: {c.fy26RevenueCr != null ? `₹${c.fy26RevenueCr.toLocaleString()}` : 'Run PDF'}</div>
                          <div className={c.fy26PatCr != null && c.fy26PatCr < 0 ? 'text-[#B91C1C]' : 'text-[#15803D]'}>
                            PAT: {c.fy26PatCr != null ? `₹${c.fy26PatCr.toLocaleString()}` : 'Run PDF'}
                          </div>
                        </td>
                        <td className="py-3.5 px-3 text-center font-mono text-xs tabular-nums">
                          <span className="text-[#B91C1C] font-semibold">{c.stats?.criticalCount ?? 0}</span>
                          <span className="text-slate-400"> / </span>
                          <span className="text-[#B45309] font-semibold">{c.stats?.highCount ?? 0}</span>
                        </td>
                        <td className="py-3.5 px-3 text-center">
                          <span
                            className={`inline-block font-mono font-semibold text-xs px-2.5 py-1 rounded tabular-nums ${
                              c.riskScore >= 75
                                ? 'bg-red-50 text-[#B91C1C]'
                                : c.riskScore >= 60
                                  ? 'bg-amber-50 text-[#B45309]'
                                  : 'bg-slate-100 text-slate-700'
                            }`}
                          >
                            {c.riskScore}/100
                          </span>
                        </td>
                        <td className="py-3.5 px-3">
                          <span
                            className={`text-[10px] font-mono px-2 py-0.5 rounded border ${
                              c.dataStatus === 'live_swarm_run'
                                ? 'bg-emerald-50 text-[#15803D] border-emerald-200'
                                : 'bg-slate-50 text-slate-600 border-slate-200'
                            }`}
                          >
                            {c.dataStatus === 'live_swarm_run' ? 'LIVE SWARM' : 'PUBLIC BASELINE'}
                          </span>
                        </td>
                        <td className="py-3.5 px-4 text-right">
                          <span className="inline-flex items-center gap-1 text-xs font-medium text-[#111827]">
                            Audit <ArrowUpRight className="w-3.5 h-3.5" />
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="bg-white border border-[#E5E7EB] rounded-lg p-5">
              <div className="mb-4">
                <h3 className="font-serif text-lg font-semibold flex items-center gap-2">
                  <ShieldAlert className="w-4 h-4 text-[#B91C1C]" />
                  Cross-IPO Pattern Analytics: Most Frequent SEBI Red-Flag Triggers
                </h3>
                <p className="text-xs text-[#4B5563]">
                  Aggregated across all {cohortStats.totalCompanies} indexed December 2026 filings — updates automatically as you batch-audit up to 20+ DRHPs.
                </p>
              </div>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={cohortStats.categoryFrequency} layout="vertical" margin={{ left: 10, right: 20 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                    <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11 }} />
                    <YAxis type="category" dataKey="category" width={190} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="count" name="Triggered Filings" fill="#111827" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        )}

        {/* TAB 2: COMPANY DEEP AUDIT */}
        {activeTab === 'audit' && (
          <div className="space-y-5">
            <div className="bg-white border border-[#E5E7EB] rounded-lg p-5 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
              <div>
                <div className="flex items-center gap-2 flex-wrap">
                  <h2 className="font-serif text-2xl font-semibold">{company.name}</h2>
                  <span className={`text-xs font-mono px-2 py-0.5 rounded border ${OFFER_BADGE[company.offerType] || OFFER_BADGE.Hybrid}`}>
                    {company.offerType}
                  </span>
                  <span className="text-xs font-mono px-2 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200">
                    {company.filingType} · {company.filingDate}
                  </span>
                </div>
                <p className="text-sm text-[#4B5563] mt-1.5">{company.issueSummary}</p>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 shrink-0">
                <StatPill label="Risk Score" value={`${company.riskScore}/100`} accent="text-[#B91C1C]" />
                <StatPill label="Red Flags" value={(company.findings || []).length} />
                <StatPill label="Swarm Entries" value={company.stats?.swarmEntries || 'Pending'} />
                <StatPill label="Iterations" value={company.stats?.iterations || 'Pending'} />
              </div>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 bg-white p-3.5 rounded-lg border border-[#E5E7EB]">
              <div className="flex flex-wrap items-center gap-1.5">
                {['all', 'critical', 'high', 'medium', 'info'].map((sev) => (
                  <button
                    key={sev}
                    onClick={() => setSeverityFilter(sev)}
                    className={`px-2.5 py-1 text-xs font-mono uppercase rounded border transition ${
                      severityFilter === sev ? 'bg-[#111827] text-white border-[#111827]' : 'bg-[#FAF9F6] text-[#4B5563] border-[#E5E7EB]'
                    }`}
                  >
                    {sev}
                  </button>
                ))}
              </div>
              <select
                value={categoryFilter}
                onChange={(e) => setCategoryFilter(e.target.value)}
                className="text-xs font-medium bg-[#FAF9F6] border border-[#E5E7EB] rounded px-2.5 py-1.5"
              >
                <option value="all">All 10 SEBI Rubric Categories</option>
                {categories.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>

            <div className="space-y-3.5">
              {filteredFindings.map((f) => {
                const style = SEVERITY_STYLES[f.severity] || SEVERITY_STYLES.medium;
                const open = expandedCards[f.id] ?? true;
                return (
                  <article key={f.id} className={`bg-white border border-[#E5E7EB] border-l-4 ${style.border} rounded-lg p-5`}>
                    <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-2">
                      <div className="space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className={`text-[11px] font-mono font-semibold px-2 py-0.5 rounded border ${style.badge}`}>{style.label}</span>
                          <span className="text-xs font-medium text-[#4B5563]">{f.category}</span>
                        </div>
                        <h3 className="font-serif text-lg font-semibold leading-snug">{f.headline}</h3>
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        <span className="text-xs font-mono tabular-nums px-2.5 py-1 rounded bg-[#FAF9F6] border border-[#E5E7EB]">{f.metric}</span>
                        <button
                          onClick={() => setExpandedCards((p) => ({ ...p, [f.id]: !open }))}
                          className="p-1.5 rounded hover:bg-slate-100 text-slate-600"
                        >
                          {open ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                        </button>
                      </div>
                    </div>
                    {open && (
                      <div className="mt-3.5 space-y-3">
                        <p className="text-sm text-[#374151] leading-relaxed">{f.summary}</p>
                        <div className="bg-[#FAF9F6] border border-[#E5E7EB] rounded-md p-3.5">
                          <div className="flex flex-wrap items-center justify-between gap-2 text-xs font-mono text-[#4B5563] mb-1.5">
                            <span className="inline-flex items-center gap-1">
                              <FileSearch className="w-3.5 h-3.5" />
                              {f.sourceDoc}
                            </span>
                            <span className="px-2 py-0.5 rounded bg-white border border-[#E5E7EB] text-[#111827]">{f.pageRef}</span>
                          </div>
                          <blockquote className="text-xs sm:text-sm font-serif italic text-[#1F2937] leading-relaxed">
                            “{f.verbatimQuote}”
                          </blockquote>
                        </div>
                      </div>
                    )}
                  </article>
                );
              })}
            </div>
          </div>
        )}

        {/* TAB 3: SWARM BLACKBOARD TRACE */}
        {activeTab === 'trace' && (
          <div className="space-y-5">
            {!company.trace?.length ? (
              <div className="bg-white border border-[#E5E7EB] rounded-lg p-8 text-center space-y-3">
                <Layers className="w-8 h-8 mx-auto text-slate-400" />
                <h3 className="font-serif text-xl font-semibold">No Live Blackboard Trace Loaded for {company.name}</h3>
                <p className="text-sm text-[#4B5563] max-w-xl mx-auto">
                  Drop PDFs into <code className="font-mono text-xs bg-slate-100 px-1.5 py-0.5 rounded">raw_pdfs/</code> and run{' '}
                  <code className="font-mono text-xs bg-slate-100 px-1.5 py-0.5 rounded">powershell -ExecutionPolicy Bypass -File .\run_all.ps1</code>, or click{' '}
                  <strong>Load Blackboard JSON(s)</strong> above to inspect any{' '}
                  <code className="font-mono text-xs bg-slate-100 px-1.5 py-0.5 rounded">blackboard_final.json</code> instantly.
                </p>
              </div>
            ) : (
              <>
                <div className="bg-white border border-[#E5E7EB] rounded-lg p-5">
                  <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-4">
                    <div>
                      <h3 className="font-serif text-lg font-semibold">Blackboard State Expansion Across Iterations</h3>
                      <p className="text-xs text-[#4B5563]">Watch persistent typed state grow without stateless context decay.</p>
                    </div>
                    <div className="flex items-center gap-3">
                      <span className="text-xs font-mono">Iter 0 → {traceIter}</span>
                      <input
                        type="range"
                        min={0}
                        max={company.trace[company.trace.length - 1].iteration}
                        value={traceIter}
                        onChange={(e) => setTraceIter(Number(e.target.value))}
                        className="accent-[#111827]"
                      />
                    </div>
                  </div>
                  <div className="h-64 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={company.trace}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                        <XAxis dataKey="iteration" tick={{ fontSize: 11 }} />
                        <YAxis tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <Area type="monotone" dataKey="observations" stackId="1" stroke="#111827" fill="#E5E7EB" />
                        <Area type="monotone" dataKey="calculations" stackId="1" stroke="#B45309" fill="#FEF3C7" />
                        <Area type="monotone" dataKey="analyses" stackId="1" stroke="#B91C1C" fill="#FEE2E2" />
                        <Area type="monotone" dataKey="gaps" stackId="1" stroke="#15803D" fill="#DCFCE7" />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="bg-white border border-[#E5E7EB] rounded-lg p-5 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="relative flex-1 min-w-[220px]">
                      <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                      <input
                        value={entryQuery}
                        onChange={(e) => setEntryQuery(e.target.value)}
                        placeholder="Search blackboard entries..."
                        className="w-full pl-9 pr-3 py-1.5 text-sm border border-[#E5E7EB] rounded-md bg-[#FAF9F6]"
                      />
                    </div>
                    <select
                      value={entryTypeFilter}
                      onChange={(e) => setEntryTypeFilter(e.target.value)}
                      className="text-xs font-mono border border-[#E5E7EB] rounded-md px-2.5 py-2 bg-[#FAF9F6]"
                    >
                      <option value="all">All Types</option>
                      <option value="obs">Observations</option>
                      <option value="calc">Calculations</option>
                      <option value="analys">Analyses</option>
                      <option value="gap">Gaps</option>
                    </select>
                  </div>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs border-collapse">
                      <thead>
                        <tr className="border-b border-[#E5E7EB] text-[#4B5563] font-mono uppercase">
                          <th className="py-2 pr-3">ID</th>
                          <th className="py-2 pr-3">Iter</th>
                          <th className="py-2 pr-3">Type</th>
                          <th className="py-2 pr-3">Source</th>
                          <th className="py-2">Content</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#E5E7EB]">
                        {filteredBlackboard.slice(0, 100).map((e) => (
                          <tr key={e.id} className="align-top">
                            <td className="py-2.5 pr-3 font-mono font-medium">{e.id}</td>
                            <td className="py-2.5 pr-3 font-mono tabular-nums">{e.iteration}</td>
                            <td className="py-2.5 pr-3 font-mono uppercase text-[11px]">{e.type}</td>
                            <td className="py-2.5 pr-3 font-mono text-[#4B5563]">{e.sourceDoc}</td>
                            <td className="py-2.5 text-[#111827] leading-relaxed">{e.content}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </>
            )}
          </div>
        )}

        {/* TAB 4: EXPLORE & COMPARE */}
        {activeTab === 'compare' && (
          <div className="space-y-5">
            <div className="bg-white border border-[#E5E7EB] rounded-lg p-5">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
                <div>
                  <h3 className="font-serif text-lg font-semibold">Explore &amp; Compare: Irys vs. Stateless Frontier LLMs</h3>
                  <p className="text-xs text-[#4B5563] mt-0.5">
                    Edit verified scores inline after running <code className="font-mono">batch_run.py --compare-top 4</code> and click Export to save{' '}
                    <code className="font-mono">benchmarks/scorecard.json</code>.
                  </p>
                </div>
                <button
                  onClick={exportScorecardJson}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-mono rounded-md bg-[#111827] text-white hover:bg-slate-800"
                >
                  <Download className="w-3.5 h-3.5" /> Export scorecard.json
                </button>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm border-collapse">
                  <thead>
                    <tr className="border-b border-[#E5E7EB] text-xs font-mono uppercase text-[#4B5563]">
                      <th className="py-2.5 pr-3">System</th>
                      <th className="py-2.5 pr-3">Findings (/10)</th>
                      <th className="py-2.5 pr-3">Citation Acc (%)</th>
                      <th className="py-2.5 pr-3">Contradictions</th>
                      <th className="py-2.5 pr-3">Hallucinations</th>
                      <th className="py-2.5">Cost ($)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E5E7EB]">
                    {scorecardModels.map((m, idx) => (
                      <tr key={m.name}>
                        <td className="py-3 pr-3">
                          <div className="font-medium">{m.name}</div>
                          <div className="text-xs text-[#4B5563]">{m.architecture}</div>
                        </td>
                        {['verifiedFindingsOutOf10', 'citationAccuracyPct', 'crossSectionContradictions', 'hallucinations', 'costUsd'].map((field) => (
                          <td key={field} className="py-3 pr-3">
                            <input
                              type="number"
                              step="any"
                              placeholder="—"
                              value={m[field] ?? ''}
                              onChange={(e) => updateScoreCell(idx, field, e.target.value)}
                              className="w-20 px-2 py-1 text-xs font-mono tabular-nums border border-[#E5E7EB] rounded bg-[#FAF9F6]"
                            />
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {scorecardModels.some((m) => m.verifiedFindingsOutOf10 != null || m.citationAccuracyPct != null) && (
                <div className="h-56 w-full mt-5">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={scorecardModels}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                      <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Legend />
                      <Bar dataKey="verifiedFindingsOutOf10" name="Verified Findings (/10)" fill="#111827" />
                      <Bar dataKey="citationAccuracyPct" name="Citation Acc (%)" fill="#15803D" />
                      <Bar dataKey="hallucinations" name="Hallucinations" fill="#B91C1C" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            <div className="grid md:grid-cols-2 gap-4">
              <div className="bg-white border border-[#E5E7EB] rounded-lg p-5">
                <h4 className="font-serif text-base font-semibold flex items-center gap-2 text-[#15803D]">
                  <CheckCircle2 className="w-4 h-4" /> What Worked on Irys
                </h4>
                <ul className="mt-3 space-y-2 text-sm text-[#374151] list-disc pl-5">
                  {(data.benchmark?.engineeringNotes?.whatWorkedOnIrys || []).map((item, i) => (
                    <li key={i}>{item}</li>
                  ))}
                </ul>
              </div>
              <div className="bg-white border border-[#E5E7EB] rounded-lg p-5">
                <h4 className="font-serif text-base font-semibold flex items-center gap-2 text-[#B45309]">
                  <BookOpen className="w-4 h-4" /> Honest Friction &amp; Product Recommendations
                </h4>
                <ul className="mt-3 space-y-2 text-sm text-[#374151] list-disc pl-5">
                  {(data.benchmark?.engineeringNotes?.frictionAndGapsObserved || []).map((item, i) => (
                    <li key={i}>{item}</li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        )}
      </main>

      <footer className="max-w-6xl mx-auto px-4 sm:px-6 py-8 border-t border-[#E5E7EB] mt-10 text-xs text-[#4B5563] flex flex-col sm:flex-row justify-between gap-2">
        <span>
          India IPO Red-Flag Index (DRHP Red-Flag Swarm) — IRYS Presents Prove &amp; Build (Challenge 01 + Challenge 02). Not SEBI-registered investment advice.
        </span>
        <span className="font-mono">Source: Public SEBI Filings (Dec 2026)</span>
      </footer>
    </div>
  );
}

function KpiCard({ label, value, sub, accent = 'text-[#111827]' }) {
  return (
    <div className="bg-white border border-[#E5E7EB] rounded-lg p-4">
      <div className="text-[11px] font-mono uppercase text-[#4B5563]">{label}</div>
      <div className={`text-2xl font-mono font-semibold tabular-nums mt-1 ${accent}`}>{value}</div>
      <div className="text-xs text-[#4B5563] mt-1">{sub}</div>
    </div>
  );
}

function StatPill({ label, value, accent = 'text-[#111827]' }) {
  return (
    <div className="bg-[#FAF9F6] border border-[#E5E7EB] rounded-md px-3 py-2 text-center">
      <div className="text-[10px] font-mono uppercase text-[#4B5563]">{label}</div>
      <div className={`text-sm font-mono font-semibold tabular-nums mt-0.5 ${accent}`}>{value}</div>
    </div>
  );
}

function TabBtn({ active, onClick, icon, label }) {
  return (
    <button
      onClick={onClick}
      className={`inline-flex items-center gap-1.5 pb-2 border-b-2 transition ${
        active ? 'border-[#111827] text-[#111827]' : 'border-transparent text-[#4B5563] hover:text-[#111827]'
      }`}
    >
      {icon}
      {label}
    </button>
  );
}
