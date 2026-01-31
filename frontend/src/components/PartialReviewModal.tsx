import { useState } from 'react';
import { X, CheckCircle, XCircle, SkipForward, Send, Loader2, MessageSquare, Bot, User } from 'lucide-react';
import { overrideQuestion, bulkOverridePartial, submitFollowup } from '../api/client';

interface FollowupEntry {
  question: string;
  answer: string;
  resultCompliance?: string;
  resultConfidence?: number;
}

interface PartialQuestion {
  question_number: number;
  question_text: string;
  reference?: string;
  reasoning?: string;
  citation?: string;
  confidence?: number;
  source_policies?: string[];
  followup_question: string;
}

interface PartialReviewModalProps {
  auditId: string;
  partialQuestions: PartialQuestion[];
  onClose: () => void;
  onUpdate: () => void;
}

export default function PartialReviewModal({
  auditId,
  partialQuestions,
  onClose,
  onUpdate,
}: PartialReviewModalProps) {
  const [currentIndex, setCurrentIndex] = useState(0);
  const [answer, setAnswer] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [history, setHistory] = useState<FollowupEntry[]>([]);
  const [currentFollowup, setCurrentFollowup] = useState(
    partialQuestions[0]?.followup_question || ''
  );
  const [resolved, setResolved] = useState<Set<number>>(new Set());
  const [resolvedAs, setResolvedAs] = useState<Record<number, string>>({});

  const current = partialQuestions[currentIndex];
  const remaining = partialQuestions.filter(q => !resolved.has(q.question_number));

  const advanceToNext = () => {
    setAnswer('');
    setHistory([]);
    const nextUnresolved = partialQuestions.findIndex(
      (q, i) => i > currentIndex && !resolved.has(q.question_number)
    );
    if (nextUnresolved >= 0) {
      setCurrentIndex(nextUnresolved);
      setCurrentFollowup(partialQuestions[nextUnresolved].followup_question);
    } else {
      const firstUnresolved = partialQuestions.findIndex(
        q => !resolved.has(q.question_number)
      );
      if (firstUnresolved >= 0) {
        setCurrentIndex(firstUnresolved);
        setCurrentFollowup(partialQuestions[firstUnresolved].followup_question);
      } else {
        onUpdate();
        onClose();
      }
    }
  };

  const handleSubmitAnswer = async () => {
    if (!answer.trim() || !current) return;
    setSubmitting(true);

    try {
      const result = await submitFollowup(
        auditId,
        current.question_number,
        answer.trim(),
        currentFollowup,
      );

      const newEntry: FollowupEntry = {
        question: currentFollowup,
        answer: answer.trim(),
        resultCompliance: result.compliance,
        resultConfidence: result.confidence,
      };
      setHistory(prev => [...prev, newEntry]);
      setAnswer('');

      if (result.compliance !== 'partial') {
        setResolved(prev => new Set([...prev, current.question_number]));
        setResolvedAs(prev => ({
          ...prev,
          [current.question_number]: result.compliance === 'yes' ? 'Met' : 'Not Met',
        }));
        onUpdate();
        setTimeout(() => advanceToNext(), 1500);
      } else {
        setCurrentFollowup(result.followup_question || '');
      }
    } catch (e: any) {
      alert('Error submitting follow-up: ' + e.message);
    }

    setSubmitting(false);
  };

  const handleOverride = async (decision: 'yes' | 'no') => {
    setSubmitting(true);
    try {
      await overrideQuestion(auditId, current.question_number, decision, 'Manual override from follow-up review');
      setResolved(prev => new Set([...prev, current.question_number]));
      setResolvedAs(prev => ({
        ...prev,
        [current.question_number]: decision === 'yes' ? 'Met (override)' : 'Not Met (override)',
      }));
      onUpdate();
      setTimeout(() => advanceToNext(), 500);
    } catch (e: any) {
      alert('Error saving override: ' + e.message);
    }
    setSubmitting(false);
  };

  const handleSkip = () => advanceToNext();

  const handleAutoAssignAll = async () => {
    if (!confirm('Auto-assign all remaining partial questions to "Not Met"? This skips follow-up review for all unresolved questions.')) return;
    setSubmitting(true);
    try {
      await bulkOverridePartial(auditId, 'no');
      onUpdate();
      onClose();
    } catch (e: any) {
      alert('Error auto-assigning: ' + e.message);
    }
    setSubmitting(false);
  };

  if (!current) return null;
  const isResolved = resolved.has(current.question_number);

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-lg shadow-xl max-w-4xl w-full max-h-[90vh] overflow-hidden flex flex-col">
        {/* Header */}
        <div className="p-4 border-b border-gray-200 flex items-center justify-between bg-indigo-50">
          <div>
            <h2 className="text-lg font-bold text-gray-900 flex items-center gap-2">
              <MessageSquare size={20} />
              Follow-Up Review
            </h2>
            <p className="text-sm text-gray-600 mt-0.5">
              Q{current.question_number} &middot; {currentIndex + 1} of {partialQuestions.length} &middot; {remaining.length} remaining
            </p>
          </div>
          <button onClick={onClose} className="p-1 hover:bg-gray-200 rounded">
            <X size={24} />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {/* Original question */}
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
            <p className="font-semibold text-gray-900 mb-1">
              Audit Question #{current.question_number}
            </p>
            <p className="text-sm text-gray-800">{current.question_text}</p>
            {current.reference && (
              <p className="text-xs text-gray-500 mt-1">Reference: {current.reference}</p>
            )}
          </div>

          {/* AI's original analysis */}
          <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
            <p className="text-xs font-semibold text-yellow-800 mb-1">AI Analysis (Partial)</p>
            <p className="text-sm text-gray-700">{current.reasoning}</p>
            {current.citation && (
              <div className="mt-2 p-2 bg-white border border-yellow-300 rounded text-sm">
                <p className="text-xs font-medium text-gray-600 mb-1">Closest Evidence:</p>
                <p className="text-gray-700 italic text-xs">&quot;{current.citation}&quot;</p>
                {current.source_policies && current.source_policies.length > 0 && (
                  <p className="text-xs text-gray-500 mt-1">
                    Source: {current.source_policies.join(', ')}
                  </p>
                )}
              </div>
            )}
          </div>

          {/* Follow-up conversation history */}
          {history.length > 0 && (
            <div className="space-y-3">
              <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide">Follow-up History</p>
              {history.map((entry, i) => (
                <div key={i} className="space-y-2">
                  <div className="flex gap-2">
                    <div className="flex-shrink-0 w-6 h-6 rounded-full bg-indigo-100 flex items-center justify-center">
                      <Bot size={14} className="text-indigo-600" />
                    </div>
                    <div className="flex-1 bg-indigo-50 rounded-lg p-3">
                      <p className="text-sm text-gray-800">{entry.question}</p>
                    </div>
                  </div>
                  <div className="flex gap-2">
                    <div className="flex-shrink-0 w-6 h-6 rounded-full bg-green-100 flex items-center justify-center">
                      <User size={14} className="text-green-600" />
                    </div>
                    <div className="flex-1 bg-green-50 rounded-lg p-3">
                      <p className="text-sm text-gray-800">{entry.answer}</p>
                    </div>
                  </div>
                  {entry.resultCompliance && (
                    <div className="ml-8">
                      <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium ${
                        entry.resultCompliance === 'yes' ? 'bg-green-100 text-green-700' :
                        entry.resultCompliance === 'no' ? 'bg-red-100 text-red-700' :
                        'bg-yellow-100 text-yellow-700'
                      }`}>
                        {entry.resultCompliance === 'partial' ? 'Still Partial' :
                         entry.resultCompliance === 'yes' ? 'Resolved: Met' : 'Resolved: Not Met'}
                        {entry.resultConfidence !== undefined && (
                          <span className="opacity-70 ml-1">({Math.round(entry.resultConfidence * 100)}%)</span>
                        )}
                      </span>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}

          {/* Success state */}
          {isResolved && (
            <div className="bg-green-50 border border-green-200 rounded-lg p-4 text-center">
              <CheckCircle size={24} className="mx-auto text-green-600 mb-2" />
              <p className="text-sm font-medium text-green-800">
                Resolved as: {resolvedAs[current.question_number]}
              </p>
              <p className="text-xs text-green-600 mt-1">Moving to next question...</p>
            </div>
          )}

          {/* Current follow-up question + answer input */}
          {!isResolved && currentFollowup && (
            <div className="space-y-3">
              <div className="flex gap-2">
                <div className="flex-shrink-0 w-6 h-6 rounded-full bg-indigo-100 flex items-center justify-center">
                  <Bot size={14} className="text-indigo-600" />
                </div>
                <div className="flex-1 bg-indigo-50 rounded-lg p-3">
                  <p className="text-sm text-gray-800">{currentFollowup}</p>
                </div>
              </div>

              <div className="flex gap-2">
                <div className="flex-shrink-0 w-6 h-6 rounded-full bg-gray-100 flex items-center justify-center">
                  <User size={14} className="text-gray-500" />
                </div>
                <div className="flex-1">
                  <textarea
                    value={answer}
                    onChange={e => setAnswer(e.target.value)}
                    onKeyDown={e => {
                      if (e.key === 'Enter' && !e.shiftKey) {
                        e.preventDefault();
                        handleSubmitAnswer();
                      }
                    }}
                    placeholder="Type your answer..."
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                    rows={3}
                    disabled={submitting}
                  />
                  <button
                    onClick={handleSubmitAnswer}
                    disabled={submitting || !answer.trim()}
                    className="mt-2 flex items-center gap-2 px-4 py-2 bg-indigo-600 text-white rounded-lg text-sm hover:bg-indigo-700 disabled:opacity-50"
                  >
                    {submitting ? (
                      <>
                        <Loader2 size={16} className="animate-spin" />
                        Re-analyzing...
                      </>
                    ) : (
                      <>
                        <Send size={16} />
                        Submit Answer
                      </>
                    )}
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        {!isResolved && (
          <div className="p-4 border-t border-gray-200 bg-gray-50">
            <p className="text-xs text-gray-500 mb-3">Or resolve manually:</p>
            <div className="flex items-center gap-2">
              <button
                onClick={() => handleOverride('yes')}
                disabled={submitting}
                className="flex items-center gap-1 px-3 py-2 bg-green-600 text-white rounded-lg text-sm hover:bg-green-700 disabled:opacity-50"
              >
                <CheckCircle size={16} />
                Mark Met
              </button>
              <button
                onClick={() => handleOverride('no')}
                disabled={submitting}
                className="flex items-center gap-1 px-3 py-2 bg-red-600 text-white rounded-lg text-sm hover:bg-red-700 disabled:opacity-50"
              >
                <XCircle size={16} />
                Mark Not Met
              </button>
              <button
                onClick={handleSkip}
                disabled={submitting}
                className="flex items-center gap-1 px-3 py-2 bg-white border border-gray-300 text-gray-700 rounded-lg text-sm hover:bg-gray-50 disabled:opacity-50"
              >
                <SkipForward size={16} />
                Skip
              </button>
              <div className="flex-1" />
              <button
                onClick={handleAutoAssignAll}
                disabled={submitting}
                className="px-3 py-2 bg-white border border-gray-300 text-gray-500 rounded-lg text-xs hover:bg-gray-50 disabled:opacity-50"
              >
                Auto-assign all remaining to Not Met
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
