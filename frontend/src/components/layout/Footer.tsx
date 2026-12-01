import React from 'react';

export const Footer: React.FC = () => {
  return (
    <footer
      data-testid="global-ai-disclaimer"
      className="shrink-0 py-2.5 px-6 border-t border-[#DECDB3] bg-[#FFFDF8] text-center select-none z-10"
    >
      <p className="text-[11px] text-[#635D50] font-normal tracking-wide">
        AI-generated recommendations may contain mistakes. Please verify component specifications, compatibility, prices and availability before purchasing.
      </p>
    </footer>
  );
};
