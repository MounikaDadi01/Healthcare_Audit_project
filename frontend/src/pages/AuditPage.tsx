import { useState, useEffect, useCallback, useRef } from 'react';
import { useParams } from 'react-router-dom';
import type { AuditQuestion, ProgressEvent } from '../types';
import { getQuestions, startAnalysis, stopAnalysis, streamAnalysis, reanalyzeQuestion, getAudit, generateFollowups } from '../api/client';
import ComplianceSummary from '../components/ComplianceSummary';
import QuestionList from '../components/QuestionList';
import QuestionDetail from '../components/QuestionDetail';
import PartialReviewModal from '../components/PartialReviewModal';
import { Play, Square, Download } from 'lucide-react';

export default function AuditPage() {
  const { auditId } = useParams<{ auditId: string }>();
  const [questions, setQuestions] = useState<AuditQuestion[]>([]);
  const [selected, setSelected] = useState<AuditQuestion | null>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [progress, setProgress] = useState<{ current: number; total: number } | undefined>();
  const [reanalyzing, setReanalyzing] = useState(false);
  const [auditInfo, setAuditInfo] = useState<any>(null);
  const [showPartialReview, setShowPartialReview] = useState(false);
  const [partialQuestions, setPartialQuestions] = useState<any[]>([]);
  const esRef = useRef<EventSource | null>(null);

  useEffect(() => {
    if (!auditId) return;
    getAudit(auditId).then(setAuditInfo).catch(() => {});
    getQuestions(auditId).then(data => {
      setQuestions(data.questions);
      if (data.questions.length > 0) setSelected(data.questions[0]);
    });
  }, [auditId]);

  const handleStartAnalysis = useCallback(async () => {
    if (!auditId) return;
    setIsAnalyzing(true);
    await startAnalysis(auditId);

    const es = streamAnalysis(
      auditId,
      (event: ProgressEvent) => {
        if (event.type === 'progress') {
          setProgress({ current: event.current!, total: event.total! });
          setQuestions(prev =>
            prev.map(q =>
              q.question_number === event.question_number
                ? { ...q, status: 'analyzing' as const }
                : q
            )
          );
        }
        if (event.type === 'question_result') {
          setQuestions(prev =>
            prev.map(q =>
              q.question_number === event.question_number
                ? {
                    ...q,
                    status: 'completed' as const,
                    compliance: event.compliance as AuditQuestion['compliance'],
                    confidence: event.confidence ?? null,
                    citation: event.citation ?? null,
                    reasoning: event.reasoning ?? null,
                  }
                : q
            )
          );
          // Update selected if it's the current one
          setSelected(prev =>
            prev && prev.question_number === event.question_number
              ? {
                  ...prev,
                  status: 'completed' as const,
                  compliance: event.compliance as AuditQuestion['compliance'],
                  confidence: event.confidence ?? null,
                  citation: event.citation ?? null,
                  reasoning: event.reasoning ?? null,
                }
              : prev
          );
        }
        if (event.type === 'complete') {
          setIsAnalyzing(false);
          setProgress(undefined);
          // Refresh full data
          getQuestions(auditId).then(data => {
            setQuestions(data.questions);
            setSelected(prev => {
              if (!prev) return data.questions[0] || null;
              return data.questions.find(q => q.question_number === prev.question_number) || prev;
            });

            // Generate AI follow-up questions for partial results
            generateFollowups(auditId).then(followupData => {
              if (followupData.total_partial > 0) {
                setPartialQuestions(followupData.questions);
                setShowPartialReview(true);
              }
            }).catch(() => {});
          });
        }
        if (event.type === 'stopped') {
          setIsAnalyzing(false);
          setProgress(undefined);
          // Refresh to show which questions were completed vs still pending
          getQuestions(auditId).then(data => {
            setQuestions(data.questions);
            setSelected(prev => {
              if (!prev) return data.questions[0] || null;
              return data.questions.find(q => q.question_number === prev.question_number) || prev;
            });
          });
        }
        if (event.type === 'error') {
          setQuestions(prev =>
            prev.map(q =>
              q.question_number === event.question_number
                ? { ...q, status: 'error' as const }
                : q
            )
          );
        }
      },
      () => {
        setIsAnalyzing(false);
      }
    );
    esRef.current = es;
  }, [auditId]);

  const handleStop = useCallback(async () => {
    if (!auditId) return;
    try {
      await stopAnalysis(auditId);
    } catch {
      // If stop fails, just let SSE handle cleanup
    }
  }, [auditId]);

  const handleReanalyze = useCallback(async () => {
    if (!auditId || !selected) return;
    setReanalyzing(true);
    try {
      await reanalyzeQuestion(auditId, selected.question_number);
      // Refresh questions
      const data = await getQuestions(auditId);
      setQuestions(data.questions);
      const updated = data.questions.find(q => q.question_number === selected.question_number);
      if (updated) setSelected(updated);
    } catch {
    } finally {
      setReanalyzing(false);
    }
  }, [auditId, selected]);

  const handleExport = useCallback(() => {
    const rows = [
      ['Question #', 'Question Text', 'Reference', 'AI Compliance', 'User Override', 'Final Compliance', 'Confidence in Decision Made', 'Citation', 'Reasoning', 'Override Note', 'Source Policies'],
      ...questions.map(q => {
        const finalCompliance = (q as any).user_override || q.compliance || '';
        return [
          q.question_number,
          `"${q.question_text.replace(/"/g, '""')}"`,
          q.reference,
          q.compliance || '',
          (q as any).user_override || '',
          finalCompliance,
          q.confidence !== null ? Math.round(q.confidence * 100) + '%' : '',
          `"${(q.citation || '').replace(/"/g, '""')}"`,
          `"${(q.reasoning || '').replace(/"/g, '""')}"`,
          `"${((q as any).override_note || '').replace(/"/g, '""')}"`,
          (q.source_policies || []).join('; '),
        ];
      }),
    ];
    const csv = rows.map(r => r.join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `audit-results-${auditId}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }, [questions, auditId]);

  const handleSelectQuestion = useCallback((q: AuditQuestion) => {
    // If the question is completed, fetch latest data
    setSelected(q);
    if (q.status === 'completed' && auditId) {
      getQuestions(auditId).then(data => {
        const updated = data.questions.find(qq => qq.question_number === q.question_number);
        if (updated) setSelected(updated);
      });
    }
  }, [auditId]);

  const handlePartialReviewUpdate = useCallback(() => {
    if (!auditId) return;
    getQuestions(auditId).then(data => {
      setQuestions(data.questions);
      setSelected(prev => {
        if (!prev) return data.questions[0] || null;
        return data.questions.find(q => q.question_number === prev.question_number) || prev;
      });
    });
  }, [auditId]);

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-gray-900">
            Audit Review {auditInfo?.filename && <span className="text-gray-400 font-normal text-base ml-2">- {auditInfo.filename}</span>}
          </h1>
          <p className="text-sm text-gray-500">{questions.length} questions</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={handleExport}
            className="flex items-center gap-1 px-3 py-2 text-sm bg-white border border-gray-300 rounded-lg hover:bg-gray-50"
            disabled={questions.every(q => q.status === 'pending')}
          >
            <Download size={16} />
            Export CSV
          </button>
          {isAnalyzing ? (
            <button
              onClick={handleStop}
              className="flex items-center gap-1 px-4 py-2 text-sm bg-red-600 text-white rounded-lg hover:bg-red-700"
            >
              <Square size={16} />
              Stop Analysis
            </button>
          ) : (
            <button
              onClick={handleStartAnalysis}
              disabled={questions.length === 0}
              className="flex items-center gap-1 px-4 py-2 text-sm bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 disabled:opacity-50"
            >
              <Play size={16} />
              {questions.some(q => q.status === 'completed') && questions.some(q => q.status === 'pending')
                ? 'Resume Analysis'
                : 'Start Analysis'}
            </button>
          )}
        </div>
      </div>

      {/* Summary */}
      <ComplianceSummary
        questions={questions}
        isAnalyzing={isAnalyzing}
        progress={progress}
      />

      {/* Main content: split panel */}
      <div className="grid grid-cols-1 lg:grid-cols-5 gap-4" style={{ height: 'calc(100vh - 320px)' }}>
        {/* Question list - left panel */}
        <div className="lg:col-span-2 bg-white border border-gray-200 rounded-lg overflow-hidden flex flex-col">
          <QuestionList
            questions={questions}
            selectedId={selected?.question_number ?? null}
            onSelect={handleSelectQuestion}
          />
        </div>

        {/* Detail panel - right */}
        <div className="lg:col-span-3 bg-white border border-gray-200 rounded-lg overflow-y-auto">
          {selected ? (
            <QuestionDetail
              question={selected}
              onReanalyze={handleReanalyze}
              reanalyzing={reanalyzing}
            />
          ) : (
            <div className="flex items-center justify-center h-full text-gray-400 text-sm">
              Select a question to view details
            </div>
          )}
        </div>
      </div>

      {/* Partial Review Modal */}
      {showPartialReview && partialQuestions.length > 0 && (
        <PartialReviewModal
          auditId={auditId!}
          partialQuestions={partialQuestions}
          onClose={() => setShowPartialReview(false)}
          onUpdate={handlePartialReviewUpdate}
        />
      )}
    </div>
  );
}
