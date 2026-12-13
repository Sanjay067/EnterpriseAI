import React from 'react';

interface MarkdownRendererProps {
  content: string;
  onCitationClick?: (citationNumber: number) => void;
  className?: string;
}

export const MarkdownRenderer: React.FC<MarkdownRendererProps> = ({
  content,
  onCitationClick,
  className = '',
}) => {
  if (!content) return null;

  // Render inline formatting: Bold, Code, Citations [1], [2], etc.
  const renderInline = (text: string): React.ReactNode => {
    // Regex splits by:
    // 1. **bold**
    // 2. `code`
    // 3. [1], [2], etc.
    const tokens = text.split(/(\*\*.*?\*\*|`.*?`|\[\d+\])/g);

    return tokens.map((token, i) => {
      if (!token) return null;

      // Bold text: **bold text**
      if (token.startsWith('**') && token.endsWith('**') && token.length >= 4) {
        const inner = token.slice(2, -2);
        return (
          <strong key={i} className="font-semibold text-slate-900 dark:text-white">
            {renderInline(inner)}
          </strong>
        );
      }

      // Inline code: `code`
      if (token.startsWith('`') && token.endsWith('`') && token.length >= 2) {
        const inner = token.slice(1, -1);
        return (
          <code
            key={i}
            className="px-1.5 py-0.5 mx-0.5 rounded bg-slate-100 dark:bg-slate-800 text-teal-700 dark:text-teal-300 font-mono text-[11px] border border-slate-200 dark:border-slate-700"
          >
            {inner}
          </code>
        );
      }

      // Citation marker: [1], [2], [14], etc.
      const citationMatch = token.match(/^\[(\d+)\]$/);
      if (citationMatch) {
        const num = parseInt(citationMatch[1], 10);
        return (
          <button
            key={i}
            type="button"
            onClick={() => onCitationClick && onCitationClick(num)}
            className="inline-flex items-center justify-center min-w-[22px] h-[19px] px-1.5 mx-0.5 text-[10.5px] font-mono font-bold rounded-md bg-teal-50 dark:bg-teal-950/70 hover:bg-teal-600 text-teal-700 dark:text-teal-300 hover:text-white border border-teal-300/70 dark:border-teal-500/40 transition-all cursor-pointer align-baseline shadow-xs active:scale-95"
            title={`Jump to Source [${num}]`}
          >
            [{num}]
          </button>
        );
      }

      return <span key={i}>{token}</span>;
    });
  };

  // Group lines into blocks (paragraphs, lists, headers)
  const lines = content.split('\n');
  const elements: React.ReactNode[] = [];
  let currentList: { type: 'ul' | 'ol'; items: string[] } | null = null;

  const flushList = () => {
    if (currentList) {
      if (currentList.type === 'ul') {
        elements.push(
          <ul key={`list-${elements.length}`} className="my-2.5 space-y-2 pl-0.5">
            {currentList.items.map((item, idx) => (
              <li key={idx} className="flex items-start gap-2.5 text-xs text-slate-700 dark:text-slate-200 leading-relaxed">
                <span className="w-1.5 h-1.5 rounded-full bg-teal-500 mt-1.5 flex-shrink-0" />
                <span className="flex-1">{renderInline(item)}</span>
              </li>
            ))}
          </ul>
        );
      } else {
        elements.push(
          <ol key={`list-${elements.length}`} className="my-2.5 space-y-2 pl-1 list-decimal list-inside text-xs text-slate-700 dark:text-slate-200 leading-relaxed">
            {currentList.items.map((item, idx) => (
              <li key={idx} className="leading-relaxed">
                <span className="ml-1">{renderInline(item)}</span>
              </li>
            ))}
          </ol>
        );
      }
      currentList = null;
    }
  };

  for (let i = 0; i < lines.length; i++) {
    const rawLine = lines[i];
    const line = rawLine.trim();

    // Empty line separates blocks
    if (!line) {
      flushList();
      continue;
    }

    // Markdown Headers: #, ##, ###
    if (line.startsWith('### ')) {
      flushList();
      elements.push(
        <h4 key={i} className="text-xs font-bold text-slate-900 dark:text-white uppercase tracking-wider mt-4 mb-1.5">
          {renderInline(line.slice(4))}
        </h4>
      );
      continue;
    }
    if (line.startsWith('## ') || line.startsWith('# ')) {
      flushList();
      const text = line.replace(/^#+\s*/, '');
      elements.push(
        <h3 key={i} className="text-sm font-bold text-slate-900 dark:text-white mt-4 mb-2 border-b border-slate-100 dark:border-slate-800 pb-1">
          {renderInline(text)}
        </h3>
      );
      continue;
    }

    // Pseudo-headers like: **1. What is Covered in the Evidence:** or **Conclusion:** or **Key Findings**
    const pseudoHeaderMatch = line.match(/^\*{2}(.+?)\*{2}:?$/);
    if (pseudoHeaderMatch) {
      flushList();
      const headerText = pseudoHeaderMatch[1].replace(/:$/, '').trim();
      elements.push(
        <div key={i} className="font-semibold text-xs text-slate-900 dark:text-white mt-4 mb-1.5 flex items-center gap-2">
          <span className="w-1 h-3.5 rounded-full bg-teal-500 flex-shrink-0" />
          <span>{headerText}</span>
        </div>
      );
      continue;
    }

    // Unordered List Items: * item, - item, • item
    const ulMatch = line.match(/^[\*\-•]\s+(.*)$/);
    if (ulMatch) {
      if (!currentList || currentList.type !== 'ul') {
        flushList();
        currentList = { type: 'ul', items: [] };
      }
      currentList.items.push(ulMatch[1]);
      continue;
    }

    // Ordered List Items: 1. item, 2. item, 1) item
    const olMatch = line.match(/^\d+[\.\)]\s+(.*)$/);
    if (olMatch) {
      if (!currentList || currentList.type !== 'ol') {
        flushList();
        currentList = { type: 'ol', items: [] };
      }
      currentList.items.push(olMatch[1]);
      continue;
    }

    // Regular Paragraph
    flushList();
    elements.push(
      <p key={i} className="text-xs text-slate-700 dark:text-slate-200 leading-relaxed mb-2">
        {renderInline(line)}
      </p>
    );
  }

  flushList();

  return <div className={`markdown-body space-y-1 ${className}`}>{elements}</div>;
};
