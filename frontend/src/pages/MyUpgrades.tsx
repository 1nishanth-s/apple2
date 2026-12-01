import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ChevronRight, RefreshCw, Trash2 } from 'lucide-react';
import { api } from '../services/api';
import { Project } from '../types';

export const MyUpgrades: React.FC = () => {
  const navigate = useNavigate();
  const [upgrades, setUpgrades] = useState<Project[]>([]);
  const [loading, setLoading] = useState<boolean>(true);

  const fetchUpgrades = async () => {
    setLoading(true);
    try {
      const data = await api.getProjects('upgrade');
      setUpgrades(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchUpgrades();
  }, []);

  const handleDelete = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    if (!window.confirm('Are you sure you want to delete this upgrade plan?')) return;
    try {
      await api.deleteProject(id);
      setUpgrades(upgrades.filter((u) => u.id !== id));
    } catch (err: any) {
      alert(`Delete failed: ${err.message}`);
    }
  };

  return (
    <div className="flex-1 overflow-y-auto p-8 desert-canvas-surface">
      <div className="max-w-5xl mx-auto space-y-6 animate-fadeIn">
        <div className="rounded-2xl border border-[#DECDB3] bg-[#FFFDF8]/95 p-6 shadow-card">
          <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-[#B34230]/12 border border-[#B34230]/25 text-[#B34230] text-xs font-mono font-semibold mb-2">
            <RefreshCw size={12} /> Saved Plans
          </div>
          <h1 className="text-3xl font-display font-bold text-[#2B2923]">My Upgrade Plans</h1>
          <p className="text-sm text-[#635D50] mt-1">
            Review and manage your saved PC upgrade recommendations and performance deltas.
          </p>
        </div>

        {loading ? (
          <div className="p-12 text-center text-[#635D50] bg-[#FFFDF8]/90 rounded-2xl border border-[#DECDB3]">
            Loading saved upgrades...
          </div>
        ) : upgrades.length === 0 ? (
          <div className="p-12 rounded-2xl border border-dashed border-[#C4A574] bg-[#FFFDF8]/90 text-center text-[#635D50] space-y-3">
            <p>No saved upgrade plans found.</p>
            <button
              onClick={() => navigate('/upgrade')}
              className="px-4 py-2 rounded-xl bg-[#B34230] text-[#FFFDF8] text-xs font-semibold hover:bg-[#963425] transition shadow-sm"
            >
              Start An Upgrade Analysis
            </button>
          </div>
        ) : (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
            {upgrades.map((u) => (
              <div
                key={u.id}
                onClick={() => navigate(`/workflow/${u.id}`)}
                className="group relative p-5 rounded-2xl bg-[#FFFDF8] border border-[#DECDB3] hover:border-[#B34230] transition shadow-card cursor-pointer flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between mb-3">
                    <span className="text-[10px] uppercase font-mono font-semibold px-2 py-0.5 rounded-full bg-[#B34230]/12 text-[#B34230] border border-[#B34230]/25">
                      Upgrade
                    </span>
                    <button
                      onClick={(e) => handleDelete(e, u.id)}
                      className="p-1 rounded text-[#8A8374] hover:text-[#B34230] hover:bg-[#F8F1E5] transition"
                      title="Delete upgrade plan"
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>

                  <h3 className="text-sm font-bold text-[#2B2923] truncate group-hover:text-[#B34230] transition">
                    {u.name}
                  </h3>
                  <div className="text-xs text-[#635D50] mt-1">
                    Goal: {u.inputs?.goal || 'Performance'}
                  </div>
                </div>

                <div className="mt-5 pt-3 border-t border-[#DECDB3] flex items-center justify-between text-xs font-mono">
                  <span className="text-[#B34230] font-bold text-sm">
                    ₹{u.summary?.total ? u.summary.total.toLocaleString() : '0'} Cost
                  </span>
                  <div className="flex items-center gap-1 text-[#635D50] group-hover:text-[#B34230] transition text-[11px] font-sans font-semibold">
                    View Canvas <ChevronRight size={14} />
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
