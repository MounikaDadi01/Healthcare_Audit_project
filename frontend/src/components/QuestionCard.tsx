import type { AuditQuestion } from '../types';
import StatusBadge from './StatusBadge';

interface Props {
  question: AuditQuestion;
  selected: boolean;
  onClick: () => void;
}

export default function QuestionCard({ question, selected, onClick }: Props) {
  return (
    <button
      onClick={onClick}
      className={`w-full text-left p-3 border-b border-gray-100 hover:bg-gray-50 transition-colors ${
        selected ? 'bg-indigo-50 border-l-2 border-l-indigo-500' : ''
      }`}
    >
      <div className="flex items-start justify-between gap-2">
        <span className="text-xs font-bold text-gray-400 mt-0.5">Q{question.question_number}</span>
        <p className="flex-1 text-sm text-gray-800 line-clamp-2">
          {question.question_text}
        </p>
        <StatusBadge status={question.status} compliance={question.compliance} />
      </div>
      {question.status === 'completed' && (
        <div className="mt-1 ml-6">
          <span className="text-xs text-gray-400">
            {question.confidence !== null
              ? `Confidence of Decision: ${Math.round(question.confidence * 100)}%`
              : ''}
          </span>
        </div>
      )}
    </button>
  );
}
