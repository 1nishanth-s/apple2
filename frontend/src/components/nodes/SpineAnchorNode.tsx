import React from 'react';
import { Handle, NodeProps, Position } from '@xyflow/react';

export interface SpineAnchorData extends Record<string, unknown> {
  isHighlighted?: boolean;
  isLast?: boolean;
  targetNodeId?: string;
  isWaypoint?: boolean;
}

export const SpineAnchorNode: React.FC<NodeProps> = ({ data }) => {
  const { isHighlighted, isWaypoint } = (data || {}) as SpineAnchorData;

  if (isWaypoint) {
    return (
      <div className="w-[4px] h-[4px] bg-[#B34230] pointer-events-none">
        <Handle
          type="target"
          position={Position.Top}
          id="in-top"
          className="!opacity-0 !w-[4px] !h-[4px] !min-w-0 !min-h-0 !border-0 !top-0"
        />
        <Handle
          type="source"
          position={Position.Bottom}
          id="out-bottom"
          className="!opacity-0 !w-[4px] !h-[4px] !min-w-0 !min-h-0 !border-0 !bottom-0"
        />
      </div>
    );
  }

  return (
    <div
      className={`w-[18px] h-[18px] rounded-full border-[3px] border-[#FFFDF8] flex items-center justify-center transition-all duration-150 ${
        isHighlighted
          ? 'bg-[#B34230] scale-115 shadow-[0_0_0_5px_rgba(179,66,48,0.22)]'
          : 'bg-[#B34230] shadow-sm'
      }`}
    >
      <div className="w-1.5 h-1.5 rounded-full bg-[#FFFDF8]" />
      <Handle
        type="target"
        position={Position.Top}
        id="in-top"
        className="!opacity-0 !w-2.5 !h-2.5 !top-0"
      />
      <Handle
        type="source"
        position={Position.Bottom}
        id="out-bottom"
        className="!opacity-0 !w-2.5 !h-2.5 !bottom-0"
      />
      <Handle
        type="source"
        position={Position.Right}
        id="out-right"
        className="!opacity-0 !w-2.5 !h-2.5 !right-0"
      />
    </div>
  );
};

