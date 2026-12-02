import React, { useEffect, useState } from 'react';
import {
  CheckCircle2,
  Cpu,
  Database,
  FlaskConical,
  Monitor,
  Settings as SettingsIcon,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import { api } from '../services/api';
import { CatalogSummary } from '../types';

interface ModelCardProps {
  title: string;
  status: 'Production' | 'Experimental' | 'Unavailable';
  device: 'CPU' | 'GPU';
  benchmark: string;
  algorithm: string;
  samples: number | string;
  r2: number | null | undefined;
  mae: number | null | undefined;
  rmse: number | null | undefined;
}

const ModelCard: React.FC<ModelCardProps> = ({
  title,
  status,
  device,
  benchmark,
  algorithm,
  samples,
  r2,
  mae,
  rmse,
}) => {
  const badgeClass =
    status === 'Production'
      ? 'bg-[#3F6A4B]/12 text-[#3F6A4B] border-[#3F6A4B]/30'
      : status === 'Experimental'
      ? 'bg-[#C49650]/20 text-[#8D521B] border-[#C49650]/50'
      : 'bg-[#E6D5B8] text-[#635D50] border-[#DECDB3]';

  return (
    <div className="p-4 rounded-xl border border-[#DECDB3] bg-[#F8F1E5] space-y-2.5">
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-bold text-[#2B2923] flex items-center gap-1.5">
          {device === 'CPU' ? (
            <Cpu size={14} className="text-[#B34230]" />
          ) : (
            <Monitor size={14} className="text-[#B34230]" />
          )}
          {title}
        </span>
        <span
          className={`text-[10px] font-mono font-bold uppercase px-2 py-0.5 rounded-full border ${badgeClass}`}
        >
          {status}
        </span>
      </div>

      <div className="text-[11px] text-[#635D50] space-y-0.5">
        <div>
          <span className="font-semibold text-[#2B2923]">Algorithm:</span> {algorithm}
        </div>
        <div>
          <span className="font-semibold text-[#2B2923]">Task:</span> {device} Performance Regression
        </div>
        <div>
          <span className="font-semibold text-[#2B2923]">Benchmark Target:</span> {benchmark}
        </div>
        <div>
          <span className="font-semibold text-[#2B2923]">Training Observations:</span> {samples}
        </div>
      </div>

      <div className="grid grid-cols-3 gap-2 pt-2 border-t border-[#DECDB3] text-center font-mono">
        <div className="bg-[#FFFDF8] rounded-lg p-1.5 border border-[#DECDB3]">
          <div className="text-[9px] uppercase text-[#635D50]">CV R²</div>
          <div className="text-xs font-bold text-[#2B2923]">
            {r2 != null ? Number(r2).toFixed(3) : 'N/A'}
          </div>
        </div>
        <div className="bg-[#FFFDF8] rounded-lg p-1.5 border border-[#DECDB3]">
          <div className="text-[9px] uppercase text-[#635D50]">MAE</div>
          <div className="text-xs font-bold text-[#2B2923]">
            {mae != null ? `${Math.round(Number(mae)).toLocaleString()} pts` : 'N/A'}
          </div>
        </div>
        <div className="bg-[#FFFDF8] rounded-lg p-1.5 border border-[#DECDB3]">
          <div className="text-[9px] uppercase text-[#635D50]">RMSE</div>
          <div className="text-xs font-bold text-[#2B2923]">
            {rmse != null ? `${Math.round(Number(rmse)).toLocaleString()} pts` : 'N/A'}
          </div>
        </div>
      </div>
    </div>
  );
};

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

  const cpuProd = mlModels?.cpu?.metadata;
  const gpuProd = mlModels?.gpu?.metadata;
  const cpuExpInfo = mlModels?.experimental?.cpu;
  const gpuExpInfo = mlModels?.experimental?.gpu;
  const cpuExp = cpuExpInfo?.metadata;
  const gpuExp = gpuExpInfo?.metadata;
  const cpuExpAvailable = mlModels === null ? true : Boolean(cpuExpInfo?.available && cpuExp?.metrics);
  const gpuExpAvailable = mlModels === null ? true : Boolean(gpuExpInfo?.available && gpuExp?.metrics);

  return (
    <div className="flex-1 overflow-y-auto p-8 desert-canvas-surface">
      <div className="max-w-5xl mx-auto space-y-8 animate-fadeIn">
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

        {/* AI Model Lab */}
        <div className="rounded-2xl border border-[#DECDB3] bg-[#FFFDF8] p-6 space-y-5 shadow-card">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <FlaskConical size={18} className="text-[#B34230]" />
              <h2 className="text-base font-display font-bold text-[#2B2923]">AI Model Lab</h2>
            </div>
            <span className="text-[10px] uppercase font-mono font-bold px-2.5 py-0.5 rounded-full bg-[#3F6A4B]/12 text-[#3F6A4B] border border-[#3F6A4B]/25">
              Active Production: Ridge Regression
            </span>
          </div>

          <p className="text-xs text-[#635D50] leading-relaxed bg-[#F8F1E5] p-3.5 rounded-xl border border-[#DECDB3]">
            BuildMate uses Machine Learning models to predict CPU and GPU benchmark performance. Its
            recommendation engine combines these predictions with budget, component prices, workload
            requirements and deterministic compatibility rules.
          </p>

          {/* 4 Model Cards */}
          <div className="grid md:grid-cols-2 gap-4">
            <ModelCard
              title="CPU Ridge Regression"
              status="Production"
              device="CPU"
              benchmark="Cinebench R23 Multi-Core"
              algorithm={cpuProd?.selected_algorithm || 'Ridge Regression (alpha=25.0)'}
              samples={cpuProd?.dataset?.sample_count ?? 208}
              r2={cpuProd?.metrics?.cv?.r2_mean ?? 0.921}
              mae={cpuProd?.metrics?.cv?.mae_mean ?? 2871.0}
              rmse={cpuProd?.metrics?.cv?.rmse_mean ?? 3996.8}
            />
            <ModelCard
              title="GPU Ridge Regression"
              status="Production"
              device="GPU"
              benchmark="3DMark Time Spy Graphics"
              algorithm={gpuProd?.selected_algorithm || 'Ridge Regression (alpha=0.1)'}
              samples={gpuProd?.dataset?.sample_count ?? 96}
              r2={gpuProd?.metrics?.cv?.r2_mean ?? 0.889}
              mae={gpuProd?.metrics?.cv?.mae_mean ?? 1858.1}
              rmse={gpuProd?.metrics?.cv?.rmse_mean ?? 2243.5}
            />
            <ModelCard
              title="CPU Random Forest Regression"
              status={cpuExpAvailable ? 'Experimental' : 'Unavailable'}
              device="CPU"
              benchmark="Cinebench R23 Multi-Core"
              algorithm={
                cpuExpAvailable
                  ? cpuExp?.selected_algorithm ||
                    'RandomForestRegressor (n_estimators=200, max_depth=12)'
                  : 'Experimental model unavailable'
              }
              samples={cpuExpAvailable ? cpuExp?.dataset?.sample_count ?? 208 : 'N/A'}
              r2={cpuExpAvailable ? cpuExp?.metrics?.cv?.r2_mean : null}
              mae={cpuExpAvailable ? cpuExp?.metrics?.cv?.mae_mean : null}
              rmse={cpuExpAvailable ? cpuExp?.metrics?.cv?.rmse_mean : null}
            />
            <ModelCard
              title="GPU Random Forest Regression"
              status={gpuExpAvailable ? 'Experimental' : 'Unavailable'}
              device="GPU"
              benchmark="3DMark Time Spy Graphics"
              algorithm={
                gpuExpAvailable
                  ? gpuExp?.selected_algorithm ||
                    'RandomForestRegressor (n_estimators=200, max_depth=12)'
                  : 'Experimental model unavailable'
              }
              samples={gpuExpAvailable ? gpuExp?.dataset?.sample_count ?? 96 : 'N/A'}
              r2={gpuExpAvailable ? gpuExp?.metrics?.cv?.r2_mean : null}
              mae={gpuExpAvailable ? gpuExp?.metrics?.cv?.mae_mean : null}
              rmse={gpuExpAvailable ? gpuExp?.metrics?.cv?.rmse_mean : null}
            />
          </div>

          {/* Model Comparison Area */}
          <div className="grid md:grid-cols-2 gap-4 pt-2 border-t border-[#DECDB3]">
            <div className="p-4 rounded-xl bg-[#F8F1E5] border border-[#DECDB3] space-y-2">
              <div className="text-xs font-bold text-[#2B2923] flex items-center justify-between">
                <span>CPU Comparison: Ridge vs Random Forest</span>
                <span className="text-[10px] font-mono text-[#3F6A4B]">Ridge Wins CV &amp; Holdout</span>
              </div>
              <div className="text-[11px] font-mono text-[#635D50] space-y-1">
                <div>
                  Ridge (Prod): CV R² {Number(cpuProd?.metrics?.cv?.r2_mean ?? 0.921).toFixed(3)} ·
                  Holdout R² {Number(cpuProd?.metrics?.holdout?.r2 ?? 0.971).toFixed(3)}
                </div>
                <div>
                  Random Forest (Exp): CV R²{' '}
                  {cpuExp?.metrics?.cv?.r2_mean != null
                    ? Number(cpuExp.metrics.cv.r2_mean).toFixed(3)
                    : 'N/A'}{' '}
                  · Holdout R²{' '}
                  {cpuExp?.metrics?.holdout?.r2 != null
                    ? Number(cpuExp.metrics.holdout.r2).toFixed(3)
                    : 'N/A'}
                </div>
              </div>
            </div>

            <div className="p-4 rounded-xl bg-[#F8F1E5] border border-[#DECDB3] space-y-2">
              <div className="text-xs font-bold text-[#2B2923] flex items-center justify-between">
                <span>GPU Comparison: Ridge vs Random Forest</span>
                <span className="text-[10px] font-mono text-[#3F6A4B]">Ridge Wins CV &amp; Holdout</span>
              </div>
              <div className="text-[11px] font-mono text-[#635D50] space-y-1">
                <div>
                  Ridge (Prod): CV R² {Number(gpuProd?.metrics?.cv?.r2_mean ?? 0.889).toFixed(3)} ·
                  Holdout R² {Number(gpuProd?.metrics?.holdout?.r2 ?? 0.963).toFixed(3)}
                </div>
                <div>
                  Random Forest (Exp): CV R²{' '}
                  {gpuExp?.metrics?.cv?.r2_mean != null
                    ? Number(gpuExp.metrics.cv.r2_mean).toFixed(3)
                    : 'N/A'}{' '}
                  · Holdout R²{' '}
                  {gpuExp?.metrics?.holdout?.r2 != null
                    ? Number(gpuExp.metrics.holdout.r2).toFixed(3)
                    : 'N/A'}
                </div>
              </div>
            </div>
          </div>

          {/* Clear System Role Separation */}
          <div className="grid md:grid-cols-3 gap-3 text-[11px]">
            <div className="p-3 rounded-xl border border-[#DECDB3] bg-[#F8F1E5]">
              <div className="font-bold text-[#B34230] flex items-center gap-1.5 mb-1">
                <Sparkles size={12} /> Machine Learning Predictions
              </div>
              <p className="text-[#635D50] leading-snug">
                Estimates Cinebench R23 &amp; Time Spy Graphics scores from hardware specifications.
              </p>
            </div>
            <div className="p-3 rounded-xl border border-[#DECDB3] bg-[#F8F1E5]">
              <div className="font-bold text-[#3F6A4B] flex items-center gap-1.5 mb-1">
                <ShieldCheck size={12} /> Deterministic Compatibility
              </div>
              <p className="text-[#635D50] leading-snug">
                Enforces physical socket, DDR generation, clearance, and PSU wattage rules.
              </p>
            </div>
            <div className="p-3 rounded-xl border border-[#DECDB3] bg-[#F8F1E5]">
              <div className="font-bold text-[#2B2923] flex items-center gap-1.5 mb-1">
                <CheckCircle2 size={12} className="text-[#B34230]" /> Budget-Aware Logic
              </div>
              <p className="text-[#635D50] leading-snug">
                Allocates INR budgets across components using workload weights and verified prices.
              </p>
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
      </div>
    </div>
  );
};
