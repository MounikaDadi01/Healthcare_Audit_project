import type { AuditQuestion } from '../types';
import StatusBadge from './StatusBadge';
import { RefreshCw, FileText, BookOpen } from 'lucide-react';

interface Props {
  question: AuditQuestion;
  onReanalyze?: () => void;
  reanalyzing?: boolean;
}

export default function QuestionDetail({ question, onReanalyze, reanalyzing }: Props) {
  return (
    <div className="p-5 space-y-5">
      {/* Header */}
      <div>
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-gray-900">
            Question {question.question_number}
          </h2>
          <StatusBadge status={question.status} compliance={question.compliance} size="md" />
        </div>
        <p className="mt-2 text-sm text-gray-700 leading-relaxed">{question.question_text}</p>
        <p className="mt-1 text-xs text-gray-400">Reference: {question.reference}</p>
      </div>

      {/* Compliance Result */}
      {question.status === 'completed' && (
        <>
          {/* Confidence */}
          {question.confidence !== null && (
            <div>
              <p className="text-xs font-medium text-gray-500 mb-1">Confidence of Decision</p>
              <div className="flex items-center gap-2">
                <div className="flex-1 bg-gray-200 rounded-full h-2">
                  <div
                    className={`h-2 rounded-full ${
                      question.confidence >= 0.7 ? 'bg-green-500' :
                      question.confidence >= 0.4 ? 'bg-yellow-500' : 'bg-red-500'
                    }`}
                    style={{ width: `${question.confidence * 100}%` }}
                  />
                </div>
                <span className="text-sm font-medium text-gray-700">
                  {Math.round(question.confidence * 100)}%
                </span>
              </div>
            </div>
          )}

          {/* Citation */}
          {question.citation && (
            <div>
              <div className="flex items-center gap-1 mb-1">
                <BookOpen size={14} className="text-indigo-500" />
                <p className="text-xs font-medium text-gray-500">Citation / Evidence</p>
              </div>
              <blockquote className="bg-green-50 border-l-3 border-green-500 p-3 text-sm text-gray-700 italic rounded-r">
                "{question.citation}"
              </blockquote>
            </div>
          )}

          {/* Reasoning */}
          {question.reasoning && (
            <div>
              <p className="text-xs font-medium text-gray-500 mb-1">AI Reasoning</p>
              <p className="text-sm text-gray-600 bg-gray-50 p-3 rounded">{question.reasoning}</p>
            </div>
          )}

          {/* Source Policies */}
          {question.source_policies && question.source_policies.length > 0 && (
            <div>
              <p className="text-xs font-medium text-gray-500 mb-1">Source Policies</p>
              <div className="flex flex-wrap gap-1">
                {question.source_policies.map((p, i) => (
                  <span key={i} className="inline-flex items-center gap-1 px-2 py-0.5 bg-indigo-50 text-indigo-700 rounded text-xs">
                    <FileText size={12} />
                    {p}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Evidence Snippets */}
          {question.evidence_snippets && question.evidence_snippets.length > 0 && (
            <details className="group">
              <summary className="text-xs font-medium text-gray-500 cursor-pointer hover:text-gray-700">
                View Retrieved Evidence ({question.evidence_snippets.length} passages)
              </summary>
              <div className="mt-2 space-y-2 max-h-64 overflow-y-auto">
                {question.evidence_snippets.map((snippet, i) => (
                  <div key={i} className="bg-gray-50 p-2 rounded text-xs text-gray-600">
                    <p className="font-medium text-gray-700 mb-1">
                      {snippet.source_file} (p. {snippet.page_number})
                    </p>
                    <p className="line-clamp-4">{snippet.text}</p>
                  </div>
                ))}
              </div>
            </details>
          )}
        </>
      )}

      {question.status === 'pending' && (
        <p className="text-sm text-gray-400">
          This question has not been analyzed yet. Start the analysis to check compliance.
        </p>
      )}

      {question.status === 'analyzing' && (
        <div className="flex items-center gap-2 text-sm text-blue-600">
          <RefreshCw size={16} className="animate-spin" />
          Analyzing this question...
        </div>
      )}

      {/* Re-analyze button */}
      {question.status === 'completed' && onReanalyze && (
        <button
          onClick={onReanalyze}
          disabled={reanalyzing}
          className="flex items-center gap-1 px-3 py-1.5 text-xs bg-gray-100 hover:bg-gray-200 rounded transition-colors text-gray-700 disabled:opacity-50"
        >
          <RefreshCw size={14} className={reanalyzing ? 'animate-spin' : ''} />
          Re-analyze
        </button>
      )}
    </div>
  );
}
