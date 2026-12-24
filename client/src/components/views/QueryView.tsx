import React, { useRef, useEffect, useState } from 'react';
import { KBData, ChatMessage, UserProfile } from '../../types';
import { Button } from '../ui/Button';
import { Badge } from '../ui/Badge';
import { MarkdownRenderer } from '../common/MarkdownRenderer';

interface QueryViewProps {
  kbs: KBData[];
  selectedKBs: string[];
  toggleKBSelection: (id: string) => void;
  selectedUser: UserProfile | null;
  chatLog: ChatMessage[];
  chatInput: string;
  setChatInput: (val: string) => void;
  isQuerying: boolean;
  onSendQuery: (textOverride?: string) => void;
}

export const QueryView: React.FC<QueryViewProps> = ({
  kbs,
  selectedKBs,
  toggleKBSelection,
  selectedUser,
  chatLog,
  chatInput,
  setChatInput,
  isQuerying,
  onSendQuery,
}) => {
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const [expandedTraceIdx, setExpandedTraceIdx] = useState<number | null>(null);
  const [copiedIdx, setCopiedIdx] = useState<number | null>(null);
  const [expandedCitationKey, setExpandedCitationKey] = useState<string | null>(null);
  const [highlightedCitationKey, setHighlightedCitationKey] = useState<string | null>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [chatLog, isQuerying]);

  const toggleTrace = (idx: number) => {
    setExpandedTraceIdx((prev) => (prev === idx ? null : idx));
  };

  const handleCopyAnswer = (text: string, msgIdx: number) => {
    navigator.clipboard.writeText(text);
    setCopiedIdx(msgIdx);
    setTimeout(() => {
      setCopiedIdx((current) => (current === msgIdx ? null : current));
    }, 2000);
  };

  const handleCitationClick = (msgIdx: number, citationNumber: number) => {
    const citationIndex = citationNumber - 1;
    const key = `${msgIdx}-${citationIndex}`;

    // Auto-expand this citation's excerpt
    setExpandedCitationKey(key);
    setHighlightedCitationKey(key);

    setTimeout(() => {
      setHighlightedCitationKey((cur) => (cur === key ? null : cur));
    }, 2500);

    const targetEl = document.getElementById(`source-card-${msgIdx}-${citationIndex}`);
    if (targetEl) {
      targetEl.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  };

  const toggleExcerpt = (key: string) => {
    setExpandedCitationKey((prev) => (prev === key ? null : key));
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      if (chatInput.trim() && !isQuerying) {
        onSendQuery();
      }
    }
  };

  const samplePrompts = [
    'What is the airborne particulate count limit for Grade A laminar flow filling operations?',
    'Summarize our active cGMP cleanroom environmental monitoring protocols.',
    'List the inclusion criteria for the Phase II oncology trial protocol.',
  ];

  return (
    <div className="flex flex-col h-full max-w-5xl mx-auto">
      {/* View Header */}
      <div className="flex-shrink-0 flex flex-col md:flex-row md:items-center justify-between gap-2 pb-2.5 mb-3 border-b border-outline-variant/60">
        <div className="flex flex-col">
          <div className="flex items-center gap-2">
            <span className="material-symbols-outlined text-secondary text-[22px]">chat_bubble</span>
            <h1 className="font-headline-xl text-xl font-bold text-on-surface tracking-tight">
              Knowledge Assistant
            </h1>
          </div>
          <p className="font-body-sm text-xs text-on-surface-variant">
            Ask questions across authorized protocols, standard operating procedures, and clinical trial records.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <span className="text-xs text-on-surface-variant font-medium">Active Role:</span>
          <Badge variant="contributor">{selectedUser?.role || (selectedUser?.is_org_admin ? 'Admin' : 'Member')}</Badge>
        </div>
      </div>

      {/* Target Repository Scoping */}
      <div className="flex-shrink-0 mb-3 p-3 rounded-xl border border-slate-200 dark:border-[#1e293b] bg-white dark:bg-[#161f30] shadow-sm">
        <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400 mb-1.5">
          <div className="flex items-center gap-1.5 font-medium">
            <span className="material-symbols-outlined text-[15px] text-teal-600 dark:text-teal-400">folder_open</span>
            <span>Knowledge Base Scope</span>
          </div>
          <span className="text-[11px] font-medium">
            {selectedKBs.length === 0 ? 'All Accessible Repositories' : `${selectedKBs.length} Selected`}
          </span>
        </div>

        <div className="flex flex-wrap gap-1.5">
          {kbs.map((kb) => {
            const isSelected = selectedKBs.includes(kb.id);
            return (
              <button
                key={kb.id}
                type="button"
                onClick={() => toggleKBSelection(kb.id)}
                className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium transition-all cursor-pointer border ${
                  isSelected
                    ? 'bg-teal-600 dark:bg-teal-500 text-white dark:text-slate-950 border-teal-600 dark:border-teal-500 shadow-sm font-semibold'
                    : 'bg-slate-50 dark:bg-[#1e293b] text-slate-700 dark:text-slate-300 border-slate-200 dark:border-[#334155] hover:border-teal-500'
                }`}
              >
                <span className="material-symbols-outlined text-[13px]">
                  {isSelected ? 'check_circle' : 'folder'}
                </span>
                <span>{kb.name}</span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Scrollable Conversation Canvas */}
      <div className="flex-1 overflow-y-auto pr-1 space-y-4 min-h-0">
        {chatLog.length === 0 ? (
          <div className="p-8 rounded-xl border border-dashed border-slate-300 dark:border-[#334155] bg-slate-50 dark:bg-[#161f30]/60 flex flex-col items-center text-center gap-4 my-auto">
            <div className="w-11 h-11 rounded-xl bg-teal-500/15 flex items-center justify-center text-teal-600 dark:text-teal-300">
              <span className="material-symbols-outlined text-[24px]">verified_user</span>
            </div>
            <div className="flex flex-col gap-1 max-w-lg">
              <h3 className="font-headline-md text-base font-semibold text-slate-800 dark:text-slate-100">
                Verified Enterprise Knowledge
              </h3>
              <p className="font-body-sm text-xs text-slate-600 dark:text-slate-400">
                All answers are grounded strictly in approved corporate documents you have permission to view.
              </p>
            </div>

            <div className="flex flex-col gap-2 w-full max-w-md pt-2">
              <span className="text-[11px] text-slate-500 dark:text-slate-400 uppercase text-left font-semibold tracking-wider">
                Suggested Inquiries:
              </span>
              {samplePrompts.map((p, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => setChatInput(p)}
                  className="p-2.5 rounded-lg border border-slate-200 dark:border-[#334155] bg-white dark:bg-[#1e293b] text-left text-xs text-slate-800 dark:text-slate-200 hover:border-teal-500 hover:text-teal-600 dark:hover:text-teal-300 transition-colors shadow-sm cursor-pointer"
                >
                  &ldquo;{p}&rdquo;
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="flex flex-col gap-4 pb-2">
            {chatLog.map((msg, idx) => (
              <div key={idx} className="flex flex-col gap-2">
                {msg.sender === 'user' ? (
                  /* User Message */
                  <div className="flex justify-end">
                    <div className="max-w-xl p-4 rounded-2xl rounded-tr-none bg-slate-800 text-white dark:bg-gradient-to-br dark:from-teal-950/80 dark:to-slate-900 border border-slate-700/80 dark:border-teal-500/40 shadow-sm flex flex-col gap-1.5">
                      <div className="flex items-center justify-between gap-4 text-[11px] text-teal-300 dark:text-teal-400 font-medium">
                        <span>{selectedUser?.email.split('@')[0]}</span>
                        <span className="text-[10px] text-slate-400">{msg.ts || 'Just now'}</span>
                      </div>
                      <p className="font-body-md text-xs text-white dark:text-slate-100 leading-relaxed whitespace-pre-wrap">
                        {msg.text}
                      </p>
                    </div>
                  </div>
                ) : (
                  /* Assistant Response Bubble */
                  <div className="flex flex-col gap-2 max-w-3xl self-start items-start w-full">
                    <div className="flex items-center gap-2">
                      <div className="w-6 h-6 rounded bg-teal-500/15 border border-teal-500/30 flex items-center justify-center text-teal-600 dark:text-teal-300">
                        <span className="material-symbols-outlined text-[15px]">psychology</span>
                      </div>
                      <span className="font-semibold text-xs text-slate-800 dark:text-teal-300">Governed Assistant</span>
                      <span className="text-[11px] text-slate-400">{msg.ts || 'Verified'}</span>
                    </div>

                    {/* Verification Evidence Drawer */}
                    {msg.agent_trace && msg.agent_trace.length > 0 && (
                      <div className="rounded-xl border border-slate-200 dark:border-[#334155] bg-slate-50 dark:bg-[#111827]/80 overflow-hidden w-full shadow-sm">
                        <button
                          type="button"
                          onClick={() => toggleTrace(idx)}
                          className="w-full px-4 py-2 flex items-center justify-between text-xs text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800/60 transition-colors cursor-pointer"
                        >
                          <div className="flex items-center gap-2">
                            <span className="material-symbols-outlined text-[16px] text-teal-600 dark:text-teal-400">
                              verified
                            </span>
                            <span className="font-semibold text-slate-800 dark:text-slate-100">
                              Verification &amp; Governance Trail
                            </span>
                          </div>
                          <div className="flex items-center gap-2">
                            <span className="text-teal-600 dark:text-teal-400 font-medium text-[11px]">
                              {msg.agent_trace.length} Pipeline Steps · Verified
                            </span>
                            <span className="material-symbols-outlined text-[16px]">
                              {expandedTraceIdx === idx ? 'expand_less' : 'expand_more'}
                            </span>
                          </div>
                        </button>

                        {expandedTraceIdx === idx && (
                          <div className="p-3.5 pt-2.5 flex flex-col gap-2.5 border-t border-slate-200 dark:border-[#334155] text-xs">
                            {msg.agent_trace.map((step) => (
                              <div
                                key={step.step}
                                className="flex items-start gap-2.5 text-slate-700 dark:text-slate-300"
                              >
                                <span
                                  className={`inline-flex items-center justify-center w-5 h-5 rounded-full text-[10px] font-mono font-bold flex-shrink-0 mt-0.5 ${
                                    step.status === 'skipped'
                                      ? 'bg-slate-200 dark:bg-slate-800 text-slate-500 dark:text-slate-400'
                                      : 'bg-teal-500/15 text-teal-700 dark:text-teal-300 border border-teal-500/30'
                                  }`}
                                >
                                  {step.step}
                                </span>
                                <div className="flex-1 min-w-0 flex flex-col gap-1">
                                  <div className="flex items-center flex-wrap gap-1.5">
                                    <span className="font-semibold text-slate-800 dark:text-slate-100">
                                      {step.agent}
                                    </span>
                                    <span className="px-1.5 py-0.2 rounded bg-slate-200/70 dark:bg-slate-800 text-slate-600 dark:text-slate-400 font-mono text-[10px]">
                                      {step.plane}
                                    </span>
                                    <span
                                      className={`font-mono text-[10px] uppercase ${
                                        step.status === 'skipped'
                                          ? 'text-slate-400'
                                          : 'text-teal-600 dark:text-teal-400 font-semibold'
                                      }`}
                                    >
                                      {step.status}
                                    </span>
                                  </div>
                                  <p className="text-[11.5px] text-slate-600 dark:text-slate-300 leading-relaxed">
                                    {step.detail}
                                  </p>
                                  {step.kbs && step.kbs.length > 0 && (
                                    <div className="flex flex-wrap gap-1 pt-0.5">
                                      {step.kbs.map((kbName, kbIdx) => (
                                        <span
                                          key={kbIdx}
                                          className="px-2 py-0.5 rounded-full bg-teal-50 dark:bg-teal-950/50 text-teal-700 dark:text-teal-300 border border-teal-300/60 dark:border-teal-500/30 text-[10px] font-medium"
                                        >
                                          {kbName}
                                        </span>
                                      ))}
                                    </div>
                                  )}
                                  {step.variants && step.variants.length > 1 && (
                                    <div className="flex flex-wrap gap-1 pt-0.5">
                                      {step.variants.slice(1).map((variant, vIdx) => (
                                        <span
                                          key={vIdx}
                                          className="px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800/80 text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-slate-700 text-[10px] italic"
                                        >
                                          &ldquo;{variant}&rdquo;
                                        </span>
                                      ))}
                                    </div>
                                  )}
                                </div>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    )}

                    {/* Synthesized Response Card */}
                    <div className="w-full p-5 rounded-2xl rounded-tl-none border border-slate-200 dark:border-[#334155] bg-white dark:bg-[#1e293b]/95 shadow-sm flex flex-col gap-3">
                      {/* Header with Grounded Badge and Copy Button */}
                      <div className="flex items-center justify-between border-b border-slate-100 dark:border-[#334155]/60 pb-2.5">
                        <div className="flex items-center gap-2">
                          <span className="material-symbols-outlined text-teal-600 dark:text-teal-400 text-[18px]">
                            smart_toy
                          </span>
                          <span className="font-semibold text-xs text-slate-800 dark:text-slate-100">
                            Synthesized Answer
                          </span>
                        </div>

                        <div className="flex items-center gap-2">
                          <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-teal-50 dark:bg-teal-950/60 text-teal-700 dark:text-teal-300 border border-teal-300/60 dark:border-teal-500/30 font-medium flex items-center gap-1">
                            <span className="material-symbols-outlined text-[13px] text-teal-600 dark:text-teal-400">
                              check_circle
                            </span>
                            <span>Grounded in Verified Sources</span>
                          </span>

                          <button
                            type="button"
                            onClick={() => handleCopyAnswer(msg.text, idx)}
                            className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-lg text-xs font-medium text-slate-600 dark:text-slate-300 hover:text-teal-600 dark:hover:text-teal-300 hover:bg-slate-100 dark:hover:bg-slate-800/80 transition-colors border border-slate-200 dark:border-slate-700 cursor-pointer shadow-xs"
                            title="Copy answer to clipboard"
                          >
                            <span className="material-symbols-outlined text-[14px]">
                              {copiedIdx === idx ? 'check' : 'content_copy'}
                            </span>
                            <span>{copiedIdx === idx ? 'Copied!' : 'Copy'}</span>
                          </button>
                        </div>
                      </div>

                      {/* Markdown Formatted Answer */}
                      <div className="font-body-md text-xs leading-relaxed text-slate-800 dark:text-slate-100">
                        <MarkdownRenderer
                          content={msg.text}
                          onCitationClick={(citationNumber) => handleCitationClick(idx, citationNumber)}
                        />
                      </div>

                      {/* Evidence Citations / Referenced Sources */}
                      {msg.citations && msg.citations.length > 0 && (
                        <div className="mt-2 pt-3 border-t border-slate-100 dark:border-[#334155]/60 flex flex-col gap-2">
                          <div className="flex items-center justify-between">
                            <span className="text-[11px] text-slate-500 dark:text-slate-400 font-semibold tracking-wide flex items-center gap-1.5">
                              <span className="material-symbols-outlined text-[14px] text-teal-600 dark:text-teal-400">
                                library_books
                              </span>
                              <span>Referenced Sources ({msg.citations.length})</span>
                            </span>
                            <span className="text-[10px] text-slate-400">
                              Click any citation [n] above to highlight source
                            </span>
                          </div>

                          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                            {msg.citations.map((c, cIdx) => {
                              const key = `${idx}-${cIdx}`;
                              const isExpanded = expandedCitationKey === key;
                              const isHighlighted = highlightedCitationKey === key;

                              return (
                                <div
                                  key={cIdx}
                                  id={`source-card-${idx}-${cIdx}`}
                                  className={`p-3 rounded-xl border transition-all duration-300 text-xs shadow-sm flex flex-col gap-2 ${
                                    isHighlighted
                                      ? 'border-teal-500 ring-2 ring-teal-500/40 bg-teal-50/60 dark:bg-teal-950/40'
                                      : 'border-slate-200 dark:border-[#334155] bg-slate-50/70 dark:bg-[#161f30] hover:border-teal-500/50 dark:hover:border-teal-500/40'
                                  }`}
                                >
                                  {/* Top Row: Citation Badge + Title + Score */}
                                  <div className="flex items-start justify-between gap-2">
                                    <div className="flex items-start gap-2 min-w-0">
                                      <span className="inline-flex items-center justify-center min-w-[22px] h-[20px] px-1 text-[10px] font-mono font-bold rounded bg-teal-500/15 text-teal-700 dark:text-teal-300 border border-teal-500/30 flex-shrink-0 mt-0.5">
                                        [{cIdx + 1}]
                                      </span>
                                      <div className="flex flex-col min-w-0">
                                        <div className="flex items-center gap-1.5">
                                          <span className="material-symbols-outlined text-[14px] text-teal-600 dark:text-teal-400 flex-shrink-0">
                                            {c.document_title === 'Structured Record' ? 'table_chart' : 'description'}
                                          </span>
                                          <span className="font-semibold text-slate-800 dark:text-slate-100 truncate text-xs">
                                            {c.document_title || 'Active Document Section'}
                                          </span>
                                        </div>
                                        <span className="text-[10.5px] text-slate-500 dark:text-slate-400 truncate">
                                          {c.kb_name}
                                        </span>
                                      </div>
                                    </div>

                                    {/* Similarity Badge */}
                                    <div className="flex-shrink-0">
                                      {c.similarity > 0 ? (
                                        <span className="px-2 py-0.5 rounded-full bg-emerald-50 dark:bg-emerald-950/50 text-emerald-700 dark:text-emerald-300 border border-emerald-300/60 dark:border-emerald-600/40 text-[10px] font-mono font-semibold flex items-center gap-1">
                                          <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
                                          {(c.similarity > 1 ? c.similarity : c.similarity * 100).toFixed(0)}% Match
                                        </span>
                                      ) : (
                                        <span className="px-2 py-0.5 rounded-full bg-teal-50 dark:bg-teal-950/50 text-teal-700 dark:text-teal-300 border border-teal-300/60 dark:border-teal-500/30 text-[10px] font-medium">
                                          Verified
                                        </span>
                                      )}
                                    </div>
                                  </div>

                                  {/* Hash + Excerpt Toggle */}
                                  <div className="flex items-center justify-between text-[10.5px] text-slate-500 dark:text-slate-400 pt-1.5 border-t border-slate-200/70 dark:border-[#334155]/60">
                                    <span className="font-mono text-[10px] truncate max-w-[140px]">
                                      {c.hash ? `SHA: ${c.hash.slice(0, 10)}...` : 'Grounded'}
                                    </span>
                                    {c.content && (
                                      <button
                                        type="button"
                                        onClick={() => toggleExcerpt(key)}
                                        className="text-teal-600 dark:text-teal-400 hover:text-teal-700 dark:hover:text-teal-300 flex items-center gap-0.5 font-medium cursor-pointer"
                                      >
                                        <span>{isExpanded ? 'Hide Excerpt' : 'View Excerpt'}</span>
                                        <span className="material-symbols-outlined text-[14px]">
                                          {isExpanded ? 'expand_less' : 'expand_more'}
                                        </span>
                                      </button>
                                    )}
                                  </div>

                                  {/* Expandable Excerpt Drawer */}
                                  {isExpanded && c.content && (
                                    <div className="mt-1 p-2.5 rounded-lg bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 text-[11px] text-slate-700 dark:text-slate-300 leading-relaxed font-mono whitespace-pre-wrap max-h-40 overflow-y-auto shadow-inner">
                                      {c.content}
                                    </div>
                                  )}
                                </div>
                              );
                            })}
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>
            ))}
            {isQuerying && (
              <div className="p-3.5 rounded-xl border border-slate-200 dark:border-[#334155] bg-white dark:bg-[#1e293b] max-w-sm flex items-center gap-2 text-xs text-slate-600 dark:text-slate-400 shadow-sm">
                <span className="material-symbols-outlined animate-spin text-[18px] text-teal-600 dark:text-teal-400">
                  progress_activity
                </span>
                <span>Searching authorized documents...</span>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Input Composer */}
      <div className="flex-shrink-0 pt-2.5">
        <div className="rounded-2xl border border-slate-200 dark:border-[#334155] bg-white dark:bg-[#161f30] p-3 shadow-md flex flex-col gap-2">
          <textarea
            rows={2}
            value={chatInput}
            onChange={(e) => setChatInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask a question across your authorized documents and procedures... (Enter to submit)"
            className="w-full resize-none rounded-lg border-0 bg-transparent p-1 text-slate-800 dark:text-slate-100 font-body-md text-xs placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none"
          />

          <div className="flex items-center justify-between pt-2 border-t border-slate-100 dark:border-[#334155]/60">
            <div className="flex items-center gap-1.5 text-slate-500 dark:text-slate-400 text-xs">
              <span className="material-symbols-outlined text-[15px] text-teal-600 dark:text-teal-400">verified_user</span>
              <span>Audited &amp; Grounded in Verified Knowledge</span>
            </div>

            <Button
              variant="primary"
              size="sm"
              icon={isQuerying ? undefined : 'send'}
              loading={isQuerying}
              disabled={!chatInput.trim()}
              onClick={() => onSendQuery()}
            >
              Ask Assistant
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
};
