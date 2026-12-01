import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  ChevronRight,
  Folder,
  Plus,
  RefreshCw,
  Sparkles,
  Database,
  CheckCircle2,
} from 'lucide-react';
import { api } from '../services/api';
import { CatalogSummary, Project } from '../types';

export const Dashboard: React.FC = () => {
  const navigate = useNavigate();
  const [summary, setSummary] = useState<CatalogSummary | null>(null);
  const [projects, setProjects] = useState<Project[]>([]);
  const [mlModels, setMlModels] = useState<any>(null);
  const [, setLoading] = useState(true);

  useEffect(() => {
    async function loadData() {
      try {
        const [sumRes, projRes, mlRes] = await Promise.all([
          api.getCatalogSummary(),
          api.getProjects(),
          api.getMlModels?.().catch(() => null),
        ]);
        setSummary(sumRes);
        setProjects(projRes);
        setMlModels(mlRes);
      } catch (err) {
        console.error('Failed to load dashboard data:', err);
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, []);

  return (
    <div className="flex-1 overflow-y-auto p-8 desert-canvas-surface">
      <div className="max-w-6xl mx-auto space-y-10 animate-fadeIn">
        {/* Hero Section */}
        <div className="rounded-2xl border border-[#DECDB3] bg-[#FFFDF8]/95 backdrop-blur-sm p-7 shadow-card">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#B34230]/10 border border-[#B34230]/25 text-[#B34230] text-xs font-mono font-semibold mb-4">
            <Sparkles size={13} className="text-[#B34230]" />
            Machine Learning Guided PC Platform
          </div>
          <h1 className="text-4xl font-display font-bold text-[#2B2923] tracking-tight">
            Build your next PC with AI
          </h1>
          <p className="mt-2 text-base text-[#635D50] max-w-2xl leading-relaxed">
            Intelligent PC building and upgrade recommendations powered by supervised machine learning
            and deterministic hardware compatibility analysis.
          </p>
        </div>

        {/* Primary Action Cards */}
        <div className="grid md:grid-cols-2 gap-6">
          {/* Build Card */}
          <button
            onClick={() => navigate('/build')}
            className="group relative overflow-hidden rounded-2xl border border-[#DECDB3] bg-[#FFFDF8] p-7 text-left hover:border-[#3F6A4B] transition-all shadow-card hover:shadow-selected"
          >
            <div className="inline-flex h-12 w-12 items-center justify-center rounded-xl bg-[#3F6A4B] text-[#FFFDF8] shadow-sm mb-4">
              <Plus size={24} />
            </div>
            <h3 className="text-xl font-display font-bold text-[#2B2923] mb-2">Build a New PC</h3>
            <p className="text-sm text-[#635D50] mb-6 leading-relaxed">
              Create an optimized PC configuration from scratch. Provide your primary usage and INR budget;
              our staged engine handles compatibility and ML benchmarks.
            </p>
            <div className="inline-flex items-center gap-2 text-sm font-semibold text-[#3F6A4B] group-hover:gap-3 transition-all">
              Start Building <ArrowRight size={16} />
            </div>
          </button>

          {/* Upgrade Card */}
          <button
            onClick={() => navigate('/upgrade')}
            className="group relative overflow-hidden rounded-2xl border border-[#DECDB3] bg-[#FFFDF8] p-7 text-left hover:border-[#B34230] transition-all shadow-card hover:shadow-selected"
          >
            <div className="inline-flex h-12 w-12 items-center justify-center rounded-xl bg-[#B34230] text-[#FFFDF8] shadow-sm mb-4">
              <RefreshCw size={24} />
            </div>
            <h3 className="text-xl font-display font-bold text-[#2B2923] mb-2">Upgrade Existing PC</h3>
            <p className="text-sm text-[#635D50] mb-6 leading-relaxed">
              Analyze your current PC setup to identify hardware bottlenecks and discover the best compatible
              component upgrades with estimated ML score deltas.
            </p>
            <div className="inline-flex items-center gap-2 text-sm font-semibold text-[#B34230] group-hover:gap-3 transition-all">
              Start Upgrade <ArrowRight size={16} />
            </div>
          </button>
        </div>

        {/* Live Catalog Intelligence Metrics */}
        {summary && (
          <div>
            <div className="text-xs font-mono uppercase tracking-wider text-[#635D50] font-bold mb-3 flex items-center gap-2">
              <Database size={14} className="text-[#B34230]" /> Catalog Intelligence & Model Status
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="p-4 rounded-xl border border-[#DECDB3] bg-[#FFFDF8] shadow-card">
                <div className="text-xs text-[#635D50] font-medium">Total Components</div>
                <div className="text-2xl font-bold font-mono text-[#2B2923] mt-1">
                  {summary.components_count.toLocaleString()}
                </div>
                <div className="text-[11px] text-[#8A8374] mt-0.5">
                  Verified Indian retail pricing &amp; compatibility catalog
                </div>
              </div>

              <div className="p-4 rounded-xl border border-[#DECDB3] bg-[#FFFDF8] shadow-card">
                <div className="text-xs text-[#635D50] font-medium">CPU ML Model</div>
                <div className="text-base font-bold text-[#B34230] mt-1.5 flex items-center gap-1.5">
                  <CheckCircle2 size={16} className="text-[#3F6A4B]" />
                  Cinebench R23
                </div>
                <div className="text-[11px] text-[#8A8374] mt-0.5">
                  {mlModels?.cpu?.metadata?.selected_algorithm || 'Ridge Regression (alpha=25.0)'}
                </div>
              </div>

              <div className="p-4 rounded-xl border border-[#DECDB3] bg-[#FFFDF8] shadow-card">
                <div className="text-xs text-[#635D50] font-medium">GPU ML Model</div>
                <div className="text-base font-bold text-[#B34230] mt-1.5 flex items-center gap-1.5">
                  <CheckCircle2 size={16} className="text-[#3F6A4B]" />
                  Time Spy Graphics
                </div>
                <div className="text-[11px] text-[#8A8374] mt-0.5">
                  {mlModels?.gpu?.metadata?.selected_algorithm || 'Ridge Regression (alpha=0.1)'}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Recent Projects */}
        <div>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-display font-bold text-[#2B2923] flex items-center gap-2">
              <Folder size={18} className="text-[#B34230]" /> Recent Recommendation Projects
            </h2>
          </div>

          {projects.length === 0 ? (
            <div className="p-8 rounded-2xl border border-dashed border-[#C4A574] bg-[#FFFDF8]/90 text-center text-[#635D50]">
              No saved recommendations yet. Click "Build a New PC" or "Upgrade Existing PC" to get started!
            </div>
          ) : (
            <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
              {projects.slice(0, 6).map((p) => (
                <button
                  key={p.id}
                  onClick={() => navigate(`/workflow/${p.id}`)}
                  className="text-left p-4 rounded-xl bg-[#FFFDF8] border border-[#DECDB3] hover:border-[#B34230] transition shadow-card group"
                >
                  <div className="flex items-center justify-between mb-2">
                    <span
                      className={`text-[10px] uppercase tracking-wider font-mono px-2 py-0.5 rounded-full font-semibold border ${
                        p.mode === 'build'
                          ? 'bg-[#3F6A4B]/10 text-[#3F6A4B] border-[#3F6A4B]/25'
                          : 'bg-[#B34230]/10 text-[#B34230] border-[#B34230]/25'
                      }`}
                    >
                      {p.mode} mode
                    </span>
                    <ChevronRight
                      size={14}
                      className="text-[#8A8374] group-hover:text-[#B34230] group-hover:translate-x-0.5 transition"
                    />
                  </div>
                  <div className="text-sm font-semibold text-[#2B2923] truncate mb-1" title={p.name}>
                    {p.name}
                  </div>
                  <div className="text-xs text-[#635D50] font-mono flex items-center justify-between">
                    <span>{new Date(p.createdAt).toLocaleDateString()}</span>
                    <span className="text-[#3F6A4B] font-bold">
                      ₹{p.summary?.total ? p.summary.total.toLocaleString() : '0'}
                    </span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
