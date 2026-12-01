import React, { memo } from 'react';
import { Handle, Position, NodeProps, Node } from '@xyflow/react';
import { CheckCircle2, Package, Sparkles } from 'lucide-react';
import { WorkflowNodeData } from '../../types';

export type WorkflowNodeType = Node<WorkflowNodeData, 'workflowNode'>;

const KIND_ICONS: Record<string, React.ElementType> = {
  requirements: Sparkles,
  final: CheckCircle2,
  existing: Package,
};

export const WorkflowNode: React.FC<NodeProps<WorkflowNodeType>> = memo(({ data, selected }) => {
  const kind = data.kind || 'component';
  const cat = data.category || '';
  const status = data.status || 'pending';
  const IconComponent = KIND_ICONS[kind];

  const isRetained = status === 'reusable' || data.upgrade_role === 'retained';

  // Desert Modern card borders and subtle paper states
  const getCardContainerStyle = () => {
    if (selected) {
      return 'border-2 border-[#B34230] bg-[#FFFDF8] shadow-selected';
    }
    if (kind === 'requirements' || kind === 'existing') {
      return 'border-2 border-[#B34230] bg-[#FFFDF8] shadow-card';
    }
    if (kind === 'final') {
      return status === 'incompatible' || data.compatStatus === 'incompatible'
        ? 'border-2 border-[#B34230] bg-[#FFFDF8] shadow-card'
        : 'border-2 border-[#3F6A4B] bg-[#FFFDF8] shadow-card';
    }
    if (status === 'incompatible' || data.compatStatus === 'incompatible') {
      return 'border-2 border-[#B34230]/80 bg-[#FFF8F6] shadow-card';
    }
    if (status === 'warning' || status === 'dependency' || data.compatStatus === 'warning') {
      return 'border border-[#C49650] bg-[#FFFDF8] shadow-card hover:border-[#B34230]';
    }
    if (isRetained) {
      return 'border border-[#DECDB3] bg-[#F8F1E5] shadow-card hover:border-[#B34230]/70';
    }
    if (status === 'compatible') {
      return 'border border-[#3F6A4B]/55 bg-[#FFFDF8] shadow-card hover:border-[#B34230]';
    }
    return 'border border-[#DECDB3] bg-[#FFFDF8] shadow-card hover:border-[#B34230]';
  };

  const statusPills: Record<string, { text: string; color: string }> = {
    pending: { text: 'Pending', color: 'text-[#635D50]' },
    recommended: { text: 'Recommended', color: 'text-[#B34230]' },
    selected: { text: 'Active', color: 'text-[#B34230]' },
    compatible: { text: 'Compatible', color: 'text-[#3F6A4B]' },
    incompatible: { text: 'Incompatible', color: 'text-[#B34230]' },
    existing: { text: 'Installed', color: 'text-[#45697A]' },
    reusable: { text: 'Retained', color: 'text-[#635D50]' },
    warning: { text: 'Notice', color: 'text-[#9D6122]' },
    dependency: { text: 'Required Dependency', color: 'text-[#9D6122]' },
  };

  const compatBadge = (() => {
    if (kind !== 'component') return null;
    if (data.compatStatus === 'incompatible' || status === 'incompatible') {
      return {
        label: 'Incompatible',
        className: 'bg-[#B34230]/12 text-[#B34230] border border-[#B34230]/35',
      };
    }
    if (data.compatStatus === 'warning' || status === 'warning') {
      return {
        label: 'Review Needed',
        className: 'bg-[#C49650]/20 text-[#8D521B] border border-[#C49650]/50',
      };
    }
    return {
      label: 'Compatible',
      className: 'bg-[#3F6A4B]/12 text-[#3F6A4B] border border-[#3F6A4B]/30',
    };
  })();

  const upgradeRoleText =
    data.upgrade_role === 'primary'
      ? 'Primary Upgrade'
      : data.upgrade_role === 'dependency'
      ? 'Required Dependency'
      : data.upgrade_role === 'unresolved'
      ? 'Unresolved'
      : 'Retained';

  const upgradeRoleClass =
    data.upgrade_role === 'primary'
      ? 'bg-[#B34230] text-[#FFFDF8] border-[#B34230]'
      : data.upgrade_role === 'dependency'
      ? 'bg-[#2B2923] text-[#FFFDF8] border-[#2B2923]'
      : data.upgrade_role === 'unresolved'
      ? 'bg-[#B34230]/15 text-[#B34230] border-[#B34230]/40'
      : 'bg-[#E6D5B8] text-[#635D50] border-[#DECDB3]';

  return (
    <div
      className={`relative w-[328px] rounded-xl transition-all duration-150 cursor-pointer ${getCardContainerStyle()}`}
    >
      {/* Target Handles */}
      <Handle
        type="target"
        position={Position.Left}
        id="target-left"
        style={{
          top: '50%',
          background: '#B34230',
          borderColor: '#FFFDF8',
          borderWidth: 2,
          width: 11,
          height: 11,
        }}
      />
      <Handle
        type="target"
        position={Position.Top}
        id="target-top"
        style={{
          left: '50%',
          background: '#B34230',
          borderColor: '#FFFDF8',
          borderWidth: 2,
          width: 11,
          height: 11,
        }}
      />

      <div className="px-4 py-3">
        <div className="flex items-start gap-2.5">
          {/* Icons shown ONLY on structural summary cards (never inside component cards) */}
          {kind !== 'component' && IconComponent && (
            <div
              className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border ${
                kind === 'final'
                  ? 'bg-[#3F6A4B]/12 text-[#3F6A4B] border-[#3F6A4B]/25'
                  : 'bg-[#B34230]/12 text-[#B34230] border-[#B34230]/25'
              }`}
            >
              <IconComponent size={16} />
            </div>
          )}

          <div className="flex-1 min-w-0">
            <div className="flex items-center justify-between gap-1.5">
              <span className="text-[10px] uppercase font-mono tracking-[0.11em] text-[#B34230] font-bold truncate">
                {kind === 'component'
                  ? cat
                  : kind === 'requirements'
                  ? 'Build Request'
                  : kind === 'existing'
                  ? 'Existing PC'
                  : kind === 'final'
                  ? 'Final Summary'
                  : kind}
              </span>
              <div className="flex items-center gap-1.5 shrink-0">
                {compatBadge && (
                  <span
                    className={`text-[9.5px] font-semibold px-2 py-0.5 rounded-full ${compatBadge.className}`}
                  >
                    {compatBadge.label}
                  </span>
                )}
                <span
                  className={`text-[10px] font-semibold flex items-center gap-1 ${
                    statusPills[status]?.color || 'text-[#635D50]'
                  }`}
                >
                  ● {statusPills[status]?.text || status}
                </span>
              </div>
            </div>

            <div className="mt-1 text-[13.5px] font-bold text-[#2B2923] truncate" title={data.label}>
              {data.label}
            </div>

            {data.subtitle && (
              <div className="text-[11px] text-[#635D50] truncate">{data.subtitle}</div>
            )}

            {/* Component Upgrade Role Pill */}
            {data.upgrade_role && (
              <div className="mt-1.5 flex items-center gap-1">
                <span
                  className={`text-[9.5px] font-mono font-semibold px-2 py-0.5 rounded border uppercase tracking-wider ${upgradeRoleClass}`}
                >
                  {upgradeRoleText}
                </span>
              </div>
            )}
          </div>
        </div>

        {/* Non-component brief description only (Requirements, Final, Existing) */}
        {kind !== 'component' && data.description && (
          <div className="mt-2 text-[11px] text-[#635D50] leading-snug line-clamp-2">
            {data.description}
          </div>
        )}

        {/* Compact Specs Grid */}
        {data.specs && Object.keys(data.specs).length > 0 && (
          <div className="mt-2.5 grid grid-cols-2 gap-x-2.5 gap-y-1 bg-[#F8F1E5] rounded-lg px-2.5 py-2 border border-[#DECDB3]">
            {Object.entries(data.specs)
              .slice(0, 4)
              .map(([key, val]) => (
                <div key={key} className="text-[10px] flex items-center justify-between gap-1">
                  <span className="text-[#635D50] truncate capitalize">
                    {key.replace(/_/g, ' ')}
                  </span>
                  <span className="text-[#2B2923] font-mono font-semibold truncate ml-1">
                    {String(val)}
                  </span>
                </div>
              ))}
          </div>
        )}

        {/* ML Performance Estimate Badge (icon-free inside component cards) */}
        {data.mlPrediction &&
          data.mlPrediction.status === 'success' &&
          data.mlPrediction.score && (
            <div className="mt-2 flex items-center justify-between px-2.5 py-1.5 rounded-lg bg-[#F4EBDD] border border-[#DECDB3] text-[10.5px]">
              <span className="text-[#635D50] font-medium">
                {cat === 'cpu'
                  ? 'Cinebench R23'
                  : cat === 'gpu'
                  ? 'Time Spy Graphics'
                  : 'ML Estimate'}
              </span>
              <span className="font-mono font-bold text-[#B34230]">
                {Math.round(data.mlPrediction.score).toLocaleString()} pts
              </span>
            </div>
          )}

        {/* Formatted INR Price Row */}
        {typeof data.price === 'number' && (
          <div className="mt-2.5 pt-2 border-t border-[#DECDB3] flex items-center justify-between">
            <span className="text-[10px] uppercase font-mono font-semibold tracking-wider text-[#635D50]">
              {isRetained ? 'Retained Cost' : 'Price'}
            </span>
            <span
              className={`text-xs font-bold font-mono ${
                isRetained ? 'text-[#3F6A4B]' : 'text-[#2B2923]'
              }`}
            >
              {isRetained ? '₹0 (Kept)' : `₹${data.price.toLocaleString()}`}
            </span>
          </div>
        )}
      </div>

      {/* Source Handles */}
      <Handle
        type="source"
        position={Position.Right}
        id="source-right"
        style={{
          top: '50%',
          background: '#B34230',
          borderColor: '#FFFDF8',
          borderWidth: 2,
          width: 11,
          height: 11,
        }}
      />
      <Handle
        type="source"
        position={Position.Bottom}
        id="source-bottom"
        style={{
          left: '50%',
          background: '#B34230',
          borderColor: '#FFFDF8',
          borderWidth: 2,
          width: 11,
          height: 11,
        }}
      />
    </div>
  );
});
