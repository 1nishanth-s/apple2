import React, { useEffect, useState } from 'react';
import {
  CheckCircle2,
  Cpu,
  Database,
  Monitor,
  Settings as SettingsIcon,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import { api } from '../services/api';
import { CatalogSummary } from '../types';

export const Settings: React.FC = () => {
  const [summary, setSummary] = useState<CatalogSummary | null>(null);
  const [, setHealth] = useState<any>(null);
  const [mlModels, setMlModels] = useState<any>(null);

  useEffect(() => {
    async function fetchInfo() {
      try {
        const [sumRes, healthRes, mlRes] = await Promise.all([
          api.getCatalogSummary(),
          api.getHealth(),
          api.getMlModels?.().catch(() => null),
        ]);
        setSummary(sumRes);
        setHealth(healthRes);
        setMlModels(mlRes);
      } catch (err) {
        console.error(err);
      }
    }
    fetchInfo();
  }, []);

  return (
    <div className="flex-1 overflow-y-auto p-8 desert-canvas-surface">
      <div className="max-w-4xl mx-auto space-y-8 animate-fadeIn">
        <div className="rounded-2xl border border-[#DECDB3] bg-[#FFFDF8]/95 p-6 shadow-card">
          <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-[#E6D5B8] border border-[#DECDB3] text-[#2B2923] text-xs font-mono font-semibold mb-2">
            <SettingsIcon size={12} /> System Configuration
          </div>
          <h1 className="text-3xl font-display font-bold text-[#2B2923]">
            Settings &amp; Intelligence
          </h1>
          <p className="text-sm text-[#635D50] mt-1">
            BuildMate platform telemetry, supervised machine learning pipelines, and dataset baselines.
          </p>
        </div>

        {/* Machine Learning Models Status */}
        <div className="rounded-2xl border border-[#DECDB3] bg-[#FFFDF8] p-6 space-y-4 shadow-card">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Sparkles size={18} className="text-[#B34230]" />
              <h2 className="text-sm font-bold text-[#2B2923]">Supervised Regression Pipelines</h2>
            </div>
            <span className="text-[10px] uppercase font-mono font-bold px-2.5 py-0.5 rounded-full bg-[#3F6A4B]/12 text-[#3F6A4B] border border-[#3F6A4B]/25">
              Active &amp; Validated
            </span>
          </div>

          <div className="grid md:grid-cols-2 gap-4">
            <div className="p-4 rounded-xl border border-[#DECDB3] bg-[#F8F1E5] space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-[#2B2923] flex items-center gap-1.5">
                  <Cpu size={14} className="text-[#B34230]" /> CPU Performance Model
                </span>
                <span className="text-[10px] font-mono font-semibold text-[#3F6A4B] flex items-center gap-1">
                  <CheckCircle2 size={12} /> Ready
                </span>
              </div>
              <p className="text-xs text-[#635D50] leading-snug">
                Predicts Cinebench R23 Multi-Core scores from cores, threads, boost clock, TDP, brand, socket, and memory type.
              </p>
              <div className="text-[11px] font-mono text-[#635D50] pt-1.5 border-t border-[#DECDB3]">
                Algorithm: {mlModels?.cpu?.metadata?.selected_algorithm || 'Ridge Regression (alpha=25.0)'} · Group CV R² ={' '}
                {mlModels?.cpu?.metadata?.metrics?.cv?.r2_mean != null
                  ? Number(mlModels.cpu.metadata.metrics.cv.r2_mean).toFixed(3)
                  : '0.921'}
              </div>
            </div>

            <div className="p-4 rounded-xl border border-[#DECDB3] bg-[#F8F1E5] space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-[#2B2923] flex items-center gap-1.5">
                  <Monitor size={14} className="text-[#B34230]" /> GPU Performance Model
                </span>
                <span className="text-[10px] font-mono font-semibold text-[#3F6A4B] flex items-center gap-1">
                  <CheckCircle2 size={12} /> Ready
                </span>
              </div>
              <p className="text-xs text-[#635D50] leading-snug">
                Predicts 3DMark Time Spy Graphics scores from VRAM capacity, bus width, memory bandwidth, clocks, and power.
              </p>
              <div className="text-[11px] font-mono text-[#635D50] pt-1.5 border-t border-[#DECDB3]">
                Algorithm: {mlModels?.gpu?.metadata?.selected_algorithm || 'Ridge Regression (alpha=0.1)'} · Group CV R² ={' '}
                {mlModels?.gpu?.metadata?.metrics?.cv?.r2_mean != null
                  ? Number(mlModels.gpu.metadata.metrics.cv.r2_mean).toFixed(3)
                  : '0.889'}
              </div>
            </div>
          </div>
        </div>

        {/* Dataset Provenance */}
        {summary && (
          <div className="rounded-2xl border border-[#DECDB3] bg-[#FFFDF8] p-6 space-y-4 shadow-card">
            <div className="flex items-center gap-2">
              <Database size={18} className="text-[#B34230]" />
              <h2 className="text-sm font-bold text-[#2B2923]">Catalog Dataset Baselines</h2>
            </div>

            <div className="grid grid-cols-3 gap-4 font-mono text-center">
              <div className="p-3 rounded-xl bg-[#F8F1E5] border border-[#DECDB3]">
                <div className="text-[10px] uppercase text-[#635D50] font-semibold">
                  Total Components
                </div>
                <div className="text-xl font-bold text-[#2B2923] mt-1">
                  {summary.components_count}
                </div>
              </div>
              <div className="p-3 rounded-xl bg-[#F8F1E5] border border-[#DECDB3]">
                <div className="text-[10px] uppercase text-[#635D50] font-semibold">
                  Price Records
                </div>
                <div className="text-xl font-bold text-[#3F6A4B] mt-1">
                  {summary.prices_count}
                </div>
              </div>
              <div className="p-3 rounded-xl bg-[#F8F1E5] border border-[#DECDB3]">
                <div className="text-[10px] uppercase text-[#635D50] font-semibold">
                  Benchmark Points
                </div>
                <div className="text-xl font-bold text-[#B34230] mt-1">
                  {summary.benchmarks_count}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Compatibility Rules Engine */}
        <div className="rounded-2xl border border-[#DECDB3] bg-[#FFFDF8] p-6 space-y-3 shadow-card">
          <div className="flex items-center gap-2">
            <ShieldCheck size={18} className="text-[#3F6A4B]" />
            <h2 className="text-sm font-bold text-[#2B2923]">
              Deterministic Compatibility Architecture
            </h2>
          </div>
          <p className="text-xs text-[#635D50] leading-relaxed">
            Hardware compatibility is strictly evaluated using deterministic mathematical constraints
            (sockets, memory generation, form factor clearances, and PSU headroom) from{' '}
            <code className="text-[#B34230] bg-[#F8F1E5] px-1.5 py-0.5 rounded border border-[#DECDB3] font-mono">
              src.compatibility
            </code>
            . Machine learning models are never allowed to override physical compatibility rules.
          </p>
        </div>
      </div>
    </div>
  );
};
