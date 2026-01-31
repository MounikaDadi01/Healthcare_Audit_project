import { useState } from 'react';
import type { AuditQuestion } from '../types';
import QuestionCard from './QuestionCard';

interface Props {
  questions: AuditQuestion[];
  selectedId: number | null;
  onSelect: (question: AuditQuestion) => void;
}

const FILTERS = [
  { label: 'All', value: 'all' },
  { label: 'Met', value: 'yes' },
  { label: 'Not Met', value: 'no' },
  { label: 'Partial', value: 'partial' },
  { label: 'Pending', value: 'pending' },
];

export default function QuestionList({ questions, selectedId, onSelect }: Props) {
  const [filter, setFilter] = useState('all');

  const filtered = questions.filter(q => {
    if (filter === 'all') return true;
    if (filter === 'pending') return q.status === 'pending' || q.status === 'analyzing';
    return q.compliance === filter;
  });

  return (
    <div className="flex flex-col h-full">
      <div className="p-3 border-b border-gray-200 flex gap-1 flex-wrap">
        {FILTERS.map(f => (
          <button
            key={f.value}
            onClick={() => setFilter(f.value)}
            className={`px-2.5 py-1 rounded-full text-xs font-medium transition-colors ${
              filter === f.value
                ? 'bg-indigo-600 text-white'
                : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
            }`}
          >
            {f.label}
            <span className="ml-1 opacity-70">
              ({f.value === 'all'
                ? questions.length
                : f.value === 'pending'
                  ? questions.filter(q => q.status === 'pending' || q.status === 'analyzing').length
                  : questions.filter(q => q.compliance === f.value).length
              })
            </span>
          </button>
        ))}
      </div>
      <div className="flex-1 overflow-y-auto">
        {filtered.map(q => (
          <QuestionCard
            key={q.question_number}
            question={q}
            selected={selectedId === q.question_number}
            onClick={() => onSelect(q)}
          />
        ))}
        {filtered.length === 0 && (
          <p className="p-4 text-sm text-gray-400 text-center">No questions match this filter</p>
        )}
      </div>
    </div>
  );
}
