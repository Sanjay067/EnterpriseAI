import React, { useState } from 'react';

interface HashBadgeProps {
  hash: string;
  truncateLength?: number;
  className?: string;
}

export const HashBadge: React.FC<HashBadgeProps> = ({
  hash,
  truncateLength = 8,
  className = '',
}) => {
  const [copied, setCopied] = useState(false);

  const display =
    hash.length > truncateLength * 2
      ? `${hash.slice(0, truncateLength)}...${hash.slice(-truncateLength)}`
      : hash;

  const handleCopy = (e: React.MouseEvent) => {
    e.stopPropagation();
    navigator.clipboard.writeText(hash);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <button
      type="button"
      onClick={handleCopy}
      title={copied ? 'Copied full SHA-256 hash!' : `Click to copy: ${hash}`}
      className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded bg-surface-container font-mono text-[11px] text-on-surface-variant hover:text-on-surface border border-outline-variant/60 transition-colors select-none ${className}`}
    >
      <span className="material-symbols-outlined text-[13px] text-secondary">
        {copied ? 'check' : 'tag'}
      </span>
      <span>{display}</span>
      <span className="material-symbols-outlined text-[12px] opacity-60">
        {copied ? 'done' : 'content_copy'}
      </span>
    </button>
  );
};

