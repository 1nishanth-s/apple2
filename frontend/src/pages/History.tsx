import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ChevronRight, Clock, History as HistoryIcon, Workflow } from 'lucide-react';
import { api } from '../services/api';
import { HistoryItem } from '../types';

export const History: React.FC = () => {
  const navigate = useNavigate();
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [loading, setLoading] = useState<boolean>(true);

  useEffect(() => {
    async function fetchHistory() {
      try {
        const data = await api.getHistory();
        setHistory(data);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    fetchHistory();
  }, []);

  return (
    <div className="flex-1 overflow-y-auto p-8 desert-canvas-surface">
      <div className="max-w-4xl mx-auto space-y-6 animate-fadeIn">
        <div className="rounded-2xl border border-[#DECDB3] bg-[#FFFDF8]/95 p-6 shadow-card">
          <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-[#B34230]/12 border border-[#B34230]/25 text-[#B34230] text-xs font-mono font-semibold mb-2">
            <HistoryIcon size={12} /> Recommendation Logs
          </div>
          <h1 className="text-3xl font-display font-bold text-[#2B2923]">Generation History</h1>
          <p className="text-sm text-[#635D50] mt-1">
            Audit trail of PC build recommendations and upgrade analyses executed by the platform.
          </p>
        </div>

        {loading ? (
          <div className="p-12 text-center text-[#635D50] bg-[#FFFDF8]/90 rounded-2xl border border-[#DECDB3]">
            Loading history...
          </div>
        ) : history.length === 0 ? (
          <div className="p-12 rounded-2xl border border-dashed border-[#C4A574] bg-[#FFFDF8]/90 text-center text-[#635D50]">
            No recommendation history recorded yet.
          </div>
        ) : (
          <div className="rounded-2xl border border-[#DECDB3] bg-[#FFFDF8] divide-y divide-[#DECDB3] shadow-card overflow-hidden">
            {history.map((item) => (
              <div
                key={item.id}
                onClick={() => navigate(`/workflow/${item.projectId}`)}
                className="p-4 flex items-center justify-between hover:bg-[#F8F1E5] transition cursor-pointer"
              >
                <div className="flex items-center gap-4 min-w-0">
                  <div
                    className={`h-10 w-10 rounded-xl flex items-center justify-center shrink-0 border ${
                      item.mode === 'build'
                        ? 'bg-[#3F6A4B]/12 text-[#3F6A4B] border-[#3F6A4B]/25'
                        : 'bg-[#B34230]/12 text-[#B34230] border-[#B34230]/25'
                    }`}
                  >
                    <Workflow size={20} />
                  </div>

                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span
                        className={`text-[9px] uppercase font-mono px-1.5 py-0.5 rounded font-bold border ${
                          item.mode === 'build'
                            ? 'bg-[#3F6A4B]/12 text-[#3F6A4B] border-[#3F6A4B]/25'
                            : 'bg-[#B34230]/12 text-[#B34230] border-[#B34230]/25'
                        }`}
                      >
                        {item.mode}
                      </span>
                      <span className="text-xs font-bold text-[#2B2923] truncate">
                        {item.mode === 'build'
                          ? `${item.inputs?.usage || 'Build'} · ₹${item.inputs?.budget?.toLocaleString()}`
                          : `Upgrade · ${item.inputs?.goal || 'Performance'}`}
                      </span>
                    </div>
                    <div className="text-[11px] text-[#635D50] flex items-center gap-1.5 mt-0.5">
                      <Clock size={11} />
                      {new Date(item.createdAt).toLocaleString()}
                    </div>
                  </div>
                </div>

                <div className="flex items-center gap-4 shrink-0">
                  <div className="text-right">
                    <div className="text-xs font-bold font-mono text-[#3F6A4B]">
                      ₹{item.summary?.total ? item.summary.total.toLocaleString() : '0'}
                    </div>
                    <div className="text-[10px] text-[#635D50] font-mono">
                      Target ₹{item.summary?.budget ? item.summary.budget.toLocaleString() : '0'}
                    </div>
                  </div>

                  <ChevronRight size={16} className="text-[#8A8374]" />
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
