import React, { useState, useEffect, useRef } from 'react';
import { Button } from '../ui/Button';

export interface KBInfo {
  id: string;
  name: string;
  org_id: string;
}

export interface UserContext {
  user_id: string;
  email: string;
  is_org_admin: boolean;
}

export interface DocumentBlockSummary {
  block_id: string;
  type: string;
  title: string;
  current_version_no: number;
  current_version_id?: string | null;
  created_at: string;
}

interface IngestionStudioModalProps {
  isOpen: boolean;
  onClose: () => void;
  kbs: KBInfo[];
  selectedUser: UserContext | null;
  defaultKbId?: string;
  onSuccess: (message: string, isApprovalPending: boolean) => void;
  onError: (error: string) => void;
}

export const IngestionStudioModal: React.FC<IngestionStudioModalProps> = ({
  isOpen,
  onClose,
  kbs,
  selectedUser,
  defaultKbId,
  onSuccess,
  onError,
}) => {
  const [kbId, setKbId] = useState(defaultKbId || (kbs.length > 0 ? kbs[0].id : ''));
  const [dataPlane, setDataPlane] = useState<'document' | 'record' | 'transaction_log'>('document');
  const [inputMode, setInputMode] = useState<'file' | 'direct'>('file');
  const [file, setFile] = useState<File | null>(null);

  // Document specific
  const [docTargetMode, setDocTargetMode] = useState<'new' | 'amend'>('new');
  const [availableBlocks, setAvailableBlocks] = useState<DocumentBlockSummary[]>([]);
  const [selectedBlockId, setSelectedBlockId] = useState<string>('');
  const [isLoadingBlocks, setIsLoadingBlocks] = useState(false);
  const [blockType, setBlockType] = useState<'policy' | 'guideline' | 'standard' | 'amendment'>('amendment');

  // Fields
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [entityType, setEntityType] = useState('batch_record');
  const [directPush, setDirectPush] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const fileInputRef = useRef<HTMLInputElement>(null);

  // Update default KB
  useEffect(() => {
    if (defaultKbId && kbs.some(k => k.id === defaultKbId)) {
      setKbId(defaultKbId);
    } else if ((!kbId || !kbs.some(k => k.id === kbId)) && kbs.length > 0) {
      setKbId(kbs[0].id);
    }
  }, [defaultKbId, kbs, kbId]);

  // Load existing blocks when KB changes or amend mode is selected
  useEffect(() => {
    if (!kbId || dataPlane !== 'document') {
      setAvailableBlocks([]);
      setSelectedBlockId('');
      return;
    }

    let isMounted = true;
    const fetchBlocks = async () => {
      setIsLoadingBlocks(true);
      try {
        const res = await fetch(`/api/ingestion/blocks?kb_id=${kbId}`);
        if (res.ok && isMounted) {
          const blocks: DocumentBlockSummary[] = await res.json();
          setAvailableBlocks(blocks);
          if (blocks.length > 0) {
            setSelectedBlockId(blocks[0].block_id);
          } else {
            setSelectedBlockId('');
            setDocTargetMode('new');
          }
        }
      } catch (e) {
        console.error('Failed to load KB document blocks', e);
      } finally {
        if (isMounted) setIsLoadingBlocks(false);
      }
    };

    fetchBlocks();
    return () => {
      isMounted = false;
    };
  }, [kbId, dataPlane]);

  // Update title placeholder when an existing block is selected for amendment
  useEffect(() => {
    if (docTargetMode === 'amend' && selectedBlockId) {
      const target = availableBlocks.find(b => b.block_id === selectedBlockId);
      if (target && !title) {
        setTitle(`Amended: ${target.title}`);
      }
    }
  }, [docTargetMode, selectedBlockId, availableBlocks]);

  if (!isOpen) return null;

  const estimatedChunks = Math.max(1, Math.ceil(content.length / 850));

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!kbId || !selectedUser) {
      onError('Please select a target Knowledge Base and ensure user is logged in');
      return;
    }

    setIsSubmitting(true);
    try {
      const baseBlockId = dataPlane === 'document' && docTargetMode === 'amend' && selectedBlockId ? selectedBlockId : undefined;

      if (inputMode === 'file') {
        if (!file) {
          onError('Please select a file to upload');
          setIsSubmitting(false);
          return;
        }

        const formData = new FormData();
        formData.append('kb_id', kbId);
        formData.append('actor_id', selectedUser.user_id);
        formData.append('data_plane', dataPlane);
        formData.append('title', title.trim() || file.name);
        formData.append('entity_type', entityType);
        formData.append('block_type', blockType);
        if (baseBlockId) {
          formData.append('base_block_id', baseBlockId);
        }
        formData.append('file', file);

        const res = await fetch('/api/ingestion/upload', {
          method: 'POST',
          body: formData,
        });
        let data: any = null;
        try {
          data = await res.json();
        } catch {
          // Non-JSON response
        }
        if (!res.ok || !data) {
          onError(data?.detail || 'Ingestion failed. Please check your permissions.');
        } else {
          const isPending = data.status === 'pending_approval';
          onSuccess(
            data.message || `Successfully ingested into ${dataPlane} plane!`,
            isPending
          );
          onClose();
        }
      } else {
        // Direct input mode
        if (dataPlane === 'document') {
          if (!title.trim() || !content.trim()) {
            onError('Document title and text content are required');
            setIsSubmitting(false);
            return;
          }

          const res = await fetch('/api/ingestion/direct', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              kb_id: kbId,
              data_plane: 'document',
              actor_id: selectedUser.user_id,
              payload: content.trim(),
              title: title.trim(),
              block_type: blockType,
              base_block_id: baseBlockId,
              direct_push: directPush,
            }),
          });
          let data: any = null;
          try {
            data = await res.json();
          } catch {
            // Non-JSON
          }
          if (!res.ok || !data) {
            onError(data?.detail || 'Failed to submit document');
          } else {
            const isPending = data.status === 'pending_approval';
            onSuccess(
              data.message || (isPending
                ? 'Document submitted for 4-Eyes review! Routed to Approvals Queue.'
                : 'Directly committed and indexed into vector memory!'),
              isPending
            );
            onClose();
          }
        } else {
          // Structured Record or Transaction Log direct payload
          let parsedPayload: any = content.trim();
          try {
            if (content.trim().startsWith('{') || content.trim().startsWith('[')) {
              parsedPayload = JSON.parse(content.trim());
            }
          } catch {
            // Keep raw text / CSV string
          }

          const res = await fetch('/api/ingestion/direct', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              kb_id: kbId,
              data_plane: dataPlane,
              actor_id: selectedUser.user_id,
              payload: parsedPayload,
              title: title.trim() || 'Direct Ingestion',
              entity_type: entityType,
              direct_push: directPush,
            }),
          });
          const data = await res.json();
          if (!res.ok) {
            onError(data.detail || 'Failed to ingest data');
          } else {
            onSuccess(
              data.message || `Ingested ${data.count || 1} items into ${dataPlane} plane!`,
              false
            );
            onClose();
          }
        }
      }
    } catch (err: any) {
      onError(err.message || 'Ingestion error');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 overflow-y-auto"
      onClick={onClose}
    >
      <div
        className="w-full max-w-2xl rounded-2xl border border-outline-variant bg-surface-container-lowest p-6 sm:p-7 shadow-2xl flex flex-col gap-5 my-auto max-h-[92vh] overflow-hidden"
        onClick={e => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-start justify-between border-b border-outline-variant/60 pb-4 flex-shrink-0">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-secondary-container/40 flex items-center justify-center text-secondary">
              <span className="material-symbols-outlined text-[22px]">cloud_upload</span>
            </div>
            <div>
              <h3 className="font-headline-md text-xl sm:text-2xl text-on-surface font-bold tracking-tight">
                Upload &amp; Ingestion Studio
              </h3>
              <p className="font-body-sm text-xs text-on-surface-variant">
                Upload documents, structured batch data, and records with regulatory review workflows.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="text-outline hover:text-on-surface p-1.5 rounded-lg hover:bg-surface-container transition-colors"
          >
            <span className="material-symbols-outlined text-[20px]">close</span>
          </button>
        </div>

        {/* Scrollable Form Body */}
        <form onSubmit={handleSubmit} className="flex-1 overflow-y-auto pr-1 flex flex-col gap-4">
          {/* Target Knowledge Base */}
          <div className="flex flex-col gap-1.5">
            <label className="font-label-md text-xs font-semibold text-on-surface">
              Target Knowledge Base
            </label>
            <div className="relative">
              <select
                value={kbId}
                onChange={e => setKbId(e.target.value)}
                required
                className="w-full h-10 px-3.5 pr-9 rounded-xl border border-outline-variant bg-surface-container-lowest text-on-surface font-body-md text-xs focus:outline-none focus:border-secondary cursor-pointer appearance-none shadow-sm transition-colors"
              >
                {kbs.map(k => (
                  <option key={k.id} value={k.id}>
                    {k.name}
                  </option>
                ))}
              </select>
              <span className="material-symbols-outlined absolute right-3 top-2.5 text-[18px] text-outline pointer-events-none">
                expand_more
              </span>
            </div>
          </div>

          {/* Target Storage Plane Selection */}
          <div className="flex flex-col gap-1.5">
            <label className="font-label-md text-xs font-semibold text-on-surface">
              Content Type
            </label>
            <div className="grid grid-cols-3 gap-2">
              <button
                type="button"
                onClick={() => setDataPlane('document')}
                className={`flex items-center justify-center gap-1.5 py-2 px-3 rounded-xl border text-xs font-medium transition-all ${
                  dataPlane === 'document'
                    ? 'bg-secondary text-on-secondary border-secondary shadow-sm'
                    : 'bg-surface-container-low text-on-surface-variant border-outline-variant hover:border-secondary'
                }`}
              >
                <span className="material-symbols-outlined text-[16px]">description</span>
                <span>Documents &amp; SOPs</span>
              </button>
              <button
                type="button"
                onClick={() => setDataPlane('record')}
                className={`flex items-center justify-center gap-1.5 py-2 px-3 rounded-xl border text-xs font-medium transition-all ${
                  dataPlane === 'record'
                    ? 'bg-secondary text-on-secondary border-secondary shadow-sm'
                    : 'bg-surface-container-low text-on-surface-variant border-outline-variant hover:border-secondary'
                }`}
              >
                <span className="material-symbols-outlined text-[16px]">table_chart</span>
                <span>Structured Records</span>
              </button>
              <button
                type="button"
                onClick={() => setDataPlane('transaction_log')}
                className={`flex items-center justify-center gap-1.5 py-2 px-3 rounded-xl border text-xs font-medium transition-all ${
                  dataPlane === 'transaction_log'
                    ? 'bg-secondary text-on-secondary border-secondary shadow-sm'
                    : 'bg-surface-container-low text-on-surface-variant border-outline-variant hover:border-secondary'
                }`}
              >
                <span className="material-symbols-outlined text-[16px]">history</span>
                <span>Activity Records</span>
              </button>
            </div>
          </div>

          {/* If Document Plane: Document Mode */}
          {dataPlane === 'document' && (
            <div className="p-3.5 rounded-xl border border-outline-variant bg-surface-container-low flex flex-col gap-2.5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-on-surface">Document Workflow</span>
                {isLoadingBlocks && (
                  <span className="text-[11px] text-on-surface-variant font-mono">
                    Checking documents...
                  </span>
                )}
              </div>
              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  onClick={() => setDocTargetMode('new')}
                  className={`flex items-center justify-center gap-1.5 py-1.5 px-3 rounded-lg border text-xs font-medium transition-all ${
                    docTargetMode === 'new'
                      ? 'bg-secondary text-on-secondary border-secondary shadow-sm'
                      : 'bg-surface-container-lowest text-on-surface-variant border-outline-variant hover:border-secondary'
                  }`}
                >
                  <span className="material-symbols-outlined text-[15px]">add_circle</span>
                  <span>New Document (v1)</span>
                </button>
                <button
                  type="button"
                  disabled={availableBlocks.length === 0}
                  onClick={() => setDocTargetMode('amend')}
                  className={`flex items-center justify-center gap-1.5 py-1.5 px-3 rounded-lg border text-xs font-medium transition-all ${
                    docTargetMode === 'amend'
                      ? 'bg-secondary text-on-secondary border-secondary shadow-sm'
                      : 'bg-surface-container-lowest text-on-surface-variant border-outline-variant hover:border-secondary disabled:opacity-50'
                  }`}
                >
                  <span className="material-symbols-outlined text-[15px]">commit</span>
                  <span>Amend Existing ({availableBlocks.length})</span>
                </button>
              </div>

              {docTargetMode === 'amend' && availableBlocks.length > 0 && (
                <div className="flex flex-col gap-1 pt-1">
                  <label className="text-[11px] text-on-surface-variant font-medium">
                    Select Document to Amend:
                  </label>
                  <div className="relative">
                    <select
                      value={selectedBlockId}
                      onChange={e => setSelectedBlockId(e.target.value)}
                      className="w-full h-9 px-3 pr-8 rounded-lg border border-outline-variant bg-surface-container-lowest text-on-surface text-xs focus:outline-none focus:border-secondary appearance-none"
                    >
                      {availableBlocks.map(b => (
                        <option key={b.block_id} value={b.block_id}>
                          {b.title} [v{b.current_version_no}] — {b.type}
                        </option>
                      ))}
                    </select>
                    <span className="material-symbols-outlined absolute right-2.5 top-2 text-[16px] text-outline pointer-events-none">
                      expand_more
                    </span>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Ingestion Method & Classification */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div className="flex flex-col gap-1.5">
              <label className="font-label-md text-xs font-semibold text-on-surface">
                Ingestion Method
              </label>
              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  onClick={() => setInputMode('file')}
                  className={`flex items-center justify-center gap-1.5 py-2 px-3 rounded-xl border text-xs font-medium transition-all ${
                    inputMode === 'file'
                      ? 'bg-secondary text-on-secondary border-secondary shadow-sm'
                      : 'bg-surface-container-low text-on-surface-variant border-outline-variant hover:border-secondary'
                  }`}
                >
                  <span className="material-symbols-outlined text-[15px]">upload</span>
                  <span>File Upload</span>
                </button>
                <button
                  type="button"
                  onClick={() => setInputMode('direct')}
                  className={`flex items-center justify-center gap-1.5 py-2 px-3 rounded-xl border text-xs font-medium transition-all ${
                    inputMode === 'direct'
                      ? 'bg-secondary text-on-secondary border-secondary shadow-sm'
                      : 'bg-surface-container-low text-on-surface-variant border-outline-variant hover:border-secondary'
                  }`}
                >
                  <span className="material-symbols-outlined text-[15px]">edit_note</span>
                  <span>Direct Input</span>
                </button>
              </div>
            </div>

            <div className="flex flex-col gap-1.5">
              <label className="font-label-md text-xs font-semibold text-on-surface">
                {dataPlane === 'document' ? 'Document Classification' : 'Entity / Record Type'}
              </label>
              {dataPlane === 'document' ? (
                <div className="relative">
                  <select
                    value={blockType}
                    onChange={e => setBlockType(e.target.value as any)}
                    className="w-full h-10 px-3 pr-8 rounded-xl border border-outline-variant bg-surface-container-lowest text-on-surface text-xs focus:outline-none focus:border-secondary appearance-none shadow-sm"
                  >
                    <option value="policy">Standard Operating Procedure (SOP)</option>
                    <option value="guideline">Regulatory Guideline</option>
                    <option value="standard">Quality Standard</option>
                    <option value="amendment">Formulation Amendment</option>
                  </select>
                  <span className="material-symbols-outlined absolute right-2.5 top-2.5 text-[18px] text-outline pointer-events-none">
                    expand_more
                  </span>
                </div>
              ) : (
                <input
                  type="text"
                  placeholder="e.g. batch_specification, equipment_calibration"
                  value={entityType}
                  onChange={e => setEntityType(e.target.value)}
                  className="w-full h-10 px-3 rounded-xl border border-outline-variant bg-surface-container-lowest text-on-surface text-xs focus:outline-none focus:border-secondary shadow-sm"
                />
              )}
            </div>
          </div>

          {/* Input payload: File upload zone OR direct text */}
          {inputMode === 'file' ? (
            <div className="flex flex-col gap-1.5">
              <label className="font-label-md text-xs font-semibold text-on-surface">
                Select File ({dataPlane === 'document' ? '.pdf, .docx, .txt, .md' : '.csv, .json'})
              </label>
              <div
                onClick={() => fileInputRef.current?.click()}
                className={`border-2 border-dashed rounded-xl p-6 text-center cursor-pointer transition-all flex flex-col items-center justify-center gap-2 ${
                  file
                    ? 'border-secondary bg-secondary-container/20'
                    : 'border-outline-variant hover:border-secondary bg-surface-container-low'
                }`}
              >
                <div className="w-10 h-10 rounded-full bg-secondary-container/40 flex items-center justify-center text-secondary">
                  <span className="material-symbols-outlined text-[24px]">cloud_upload</span>
                </div>
                <div>
                  <div className="font-semibold text-xs text-on-surface">
                    {file ? file.name : 'Click to select or drag and drop a file'}
                  </div>
                  <div className="text-[11px] text-on-surface-variant mt-0.5">
                    {file
                      ? `${(file.size / 1024).toFixed(1)} KB — ready for extraction & semantic vector chunking`
                      : 'Native PDF & DOCX text extraction with sliding-window overlap'}
                  </div>
                </div>
                <input
                  type="file"
                  ref={fileInputRef}
                  className="hidden"
                  accept={
                    dataPlane === 'document'
                      ? '.pdf,.docx,.txt,.md'
                      : dataPlane === 'record'
                      ? '.csv,.json'
                      : '.json,.csv'
                  }
                  onChange={e => {
                    if (e.target.files && e.target.files[0]) {
                      const selected = e.target.files[0];
                      setFile(selected);
                      if (!title) setTitle(selected.name.replace(/\.[^/.]+$/, ''));
                    }
                  }}
                />
              </div>
            </div>
          ) : (
            <div className="flex flex-col gap-1.5">
              <div className="flex justify-between items-center">
                <label className="font-label-md text-xs font-semibold text-on-surface">
                  {dataPlane === 'document'
                    ? 'Document Content (Markdown / Plaintext)'
                    : dataPlane === 'record'
                    ? 'Structured Records (CSV Rows or JSON Array)'
                    : 'Transaction Event Payload (JSON Array or CSV)'}
                </label>
                {dataPlane === 'document' && content.length > 0 && (
                  <span className="text-[11px] text-on-surface-variant font-mono">
                    {content.length} chars • ~{estimatedChunks} semantic chunks
                  </span>
                )}
              </div>
              <textarea
                rows={6}
                placeholder={
                  dataPlane === 'document'
                    ? 'Enter SOP clauses, clinical protocol specs, or regulatory guidelines...'
                    : dataPlane === 'record'
                    ? '[{"equipment_id": "EQ-402", "calibration_status": "VALID", "tolerance": "+/-0.05mg"}]'
                    : '[{"event_type": "SIGNATURE_RECORD", "actor": "qa_lead@novavita.bio", "target": "BATCH-8902", "verdict": "RELEASED"}]'
                }
                value={content}
                onChange={e => setContent(e.target.value)}
                required
                className="w-full p-3 rounded-xl border border-outline-variant bg-surface-container-lowest text-on-surface font-mono text-xs focus:outline-none focus:border-secondary shadow-sm resize-none"
              />
            </div>
          )}

          {/* Title / Identifier */}
          <div className="flex flex-col gap-1.5">
            <label className="font-label-md text-xs font-semibold text-on-surface">
              Ingestion Identifier / Title
            </label>
            <input
              type="text"
              placeholder="e.g. SOP-801 Cleanroom Gowning Protocol or Batch Spec Q4"
              value={title}
              onChange={e => setTitle(e.target.value)}
              required={dataPlane === 'document'}
              className="w-full h-10 px-3.5 rounded-xl border border-outline-variant bg-surface-container-lowest text-on-surface text-xs focus:outline-none focus:border-secondary shadow-sm"
            />
          </div>

          {/* Direct Publish override for Admins */}
          {selectedUser?.is_org_admin && (
            <div className="flex items-start gap-3 p-3.5 rounded-xl border border-outline-variant bg-surface-container-low">
              <input
                type="checkbox"
                id="directPushCheck"
                checked={directPush}
                onChange={e => setDirectPush(e.target.checked)}
                className="mt-1 rounded text-secondary focus:ring-secondary"
              />
              <label htmlFor="directPushCheck" className="text-xs text-on-surface cursor-pointer leading-relaxed">
                <span className="font-semibold block">Publish Directly (Bypass Approval Queue)</span>
                <span className="text-[11px] text-on-surface-variant block mt-0.5">
                  Immediately release and make searchable across the workspace. Leave unchecked to submit for independent four-eyes review and electronic signature.
                </span>
              </label>
            </div>
          )}

          {/* Footer Actions */}
          <div className="flex items-center justify-end gap-3 pt-3 border-t border-outline-variant/60 flex-shrink-0">
            <Button variant="ghost" type="button" onClick={onClose} disabled={isSubmitting}>
              Cancel
            </Button>
            <Button
              variant="primary"
              type="submit"
              icon="cloud_upload"
              loading={isSubmitting}
              disabled={isSubmitting}
            >
              {directPush ? 'Publish Directly' : 'Submit for Review'}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
};
