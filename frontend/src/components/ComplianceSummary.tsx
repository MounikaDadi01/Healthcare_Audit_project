import type { AuditQuestion } from '../types';

interface Props {
  questions: AuditQuestion[];
  isAnalyzing: boolean;
  progress?: { current: number; total: number };
}

export default function ComplianceSummary({ questions, isAnalyzing, progress }: Props) {
  const total = questions.length;
  const completed = questions.filter(q => q.status === 'completed').length;
  const met = questions.filter(q => q.compliance === 'yes').length;
  const notMet = questions.filter(q => q.compliance === 'no').length;
  const partial = questions.filter(q => q.compliance === 'partial').length;
  const pending = questions.filter(q => q.status === 'pending').length;

  const pctComplete = total > 0 ? Math.round((completed / total) * 100) : 0;

  return (
    <div className="bg-white border border-gray-200 rounded-lg p-4">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-semibold text-gray-800">Compliance Summary</h3>
        <span className="text-sm text-gray-500">{completed}/{total} reviewed</span>
      </div>

      {/* Progress bar */}
      <div className="w-full bg-gray-200 rounded-full h-2.5 mb-3">
        <div
          className="h-2.5 rounded-full transition-all duration-300 bg-indigo-600"
          style={{ width: `${pctComplete}%` }}
        />
      </div>

      {isAnalyzing && progress && (
        <p className="text-xs text-indigo-600 mb-3">
          Analyzing question {progress.current} of {progress.total}...
        </p>
      )}

      {/* Stats */}
      <div className="grid grid-cols-4 gap-2 text-center">
        <div className="bg-green-50 rounded p-2">
          <div className="text-lg font-bold text-green-700">{met}</div>
          <div className="text-xs text-green-600">Met</div>
        </div>
        <div className="bg-red-50 rounded p-2">
          <div className="text-lg font-bold text-red-700">{notMet}</div>
          <div className="text-xs text-red-600">Not Met</div>
        </div>
        <div className="bg-yellow-50 rounded p-2">
          <div className="text-lg font-bold text-yellow-700">{partial}</div>
          <div className="text-xs text-yellow-600">Partial</div>
        </div>
        <div className="bg-gray-50 rounded p-2">
          <div className="text-lg font-bold text-gray-700">{pending}</div>
          <div className="text-xs text-gray-600">Pending</div>
        </div>
      </div>
    </div>
  );
}
