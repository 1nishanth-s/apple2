import React from 'react';
import { Link } from 'react-router-dom';
import { Cpu, Sparkles, Workflow } from 'lucide-react';

export const Navbar: React.FC = () => {
  return (
    <header className="h-14 border-b border-[#DECDB3] bg-[#FFFDF8] px-6 flex items-center justify-between z-20 shrink-0 shadow-[0_1px_4px_rgba(43,41,35,0.04)]">
      <div className="flex items-center gap-6">
        <Link to="/" className="flex items-center gap-2.5 group">
          <div className="h-8 w-8 rounded-lg bg-[#B34230] flex items-center justify-center shadow-sm group-hover:bg-[#963425] transition-colors">
            <Cpu size={18} className="text-[#FFFDF8]" />
          </div>
          <div>
            <div className="text-sm font-display font-bold tracking-tight text-[#2B2923] flex items-center gap-1.5">
              BuildMate
              <span className="text-[10px] uppercase font-mono px-1.5 py-0.2 rounded bg-[#B34230]/12 text-[#B34230] border border-[#B34230]/25 font-semibold">
                v2.0
              </span>
            </div>
          </div>
        </Link>
      </div>

      <div className="flex items-center gap-3">
        <div className="hidden sm:flex items-center gap-2 px-3 py-1 rounded-full bg-[#3F6A4B]/10 border border-[#3F6A4B]/25 text-[11px] text-[#3F6A4B] font-mono font-semibold">
          <Sparkles size={12} className="text-[#3F6A4B]" />
          <span>Ridge Regression Models Active</span>
        </div>

        <Link
          to="/history"
          className="p-1.5 rounded-lg border border-[#DECDB3] bg-[#F8F1E5] text-[#635D50] hover:text-[#B34230] hover:border-[#B34230]/40 hover:bg-[#FFFDF8] transition"
          title="Recommendation History"
        >
          <Workflow size={16} />
        </Link>
      </div>
    </header>
  );
};
