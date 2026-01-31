import { useState, useEffect } from 'react';
import { ragQuery, ragStats, ragTestAudit } from '../api/client';
import { Search, Database, FlaskConical, ChevronDown, ChevronRight, FileText, ExternalLink } from 'lucide-react';

const GRADE_COLORS: Record<string, string> = {
  STRONG: 'bg-green-100 text-green-800',
  MODERATE: 'bg-yellow-100 text-yellow-800',
  WEAK: 'bg-orange-100 text-orange-800',
  VERY_WEAK: 'bg-red-100 text-red-800',
  NO_EVIDENCE: 'bg-gray-100 text-gray-800',
};

function PdfLink({ filename, label }: { filename: string; label?: string }) {
  const url = `/api/rag/pdf/${encodeURIComponent(filename)}`;
  return (
    <a
      href={url}
      target="_blank"
      rel="noopener noreferrer"
      className="inline-flex items-center gap-1 text-indigo-600 hover:text-indigo-800 hover:underline"
      title={`Open ${filename}`}
    >
      {label || filename}
      <ExternalLink size={10} className="shrink-0" />
    </a>
  );
}

function SimilarityBar({ value }: { value: number }) {
  const pct = Math.round(value * 100);
  const color = value >= 0.6 ? 'bg-green-500' : value >= 0.4 ? 'bg-yellow-500' : value >= 0.25 ? 'bg-orange-500' : 'bg-red-500';
  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 bg-gray-200 rounded-full h-1.5 max-w-[120px]">
        <div className={`h-1.5 rounded-full ${color}`} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs font-mono text-gray-600">{pct}%</span>
    </div>
  );
}

export default function RAGTestPage() {
  const [query, setQuery] = useState('');
  const [topK, setTopK] = useState(10);
  const [queryResults, setQueryResults] = useState<any>(null);
  const [stats, setStats] = useState<any>(null);
  const [auditId, setAuditId] = useState('');
  const [auditResults, setAuditResults] = useState<any>(null);
  const [loading, setLoading] = useState('');
  const [expandedQ, setExpandedQ] = useState<number | null>(null);

  useEffect(() => {
    ragStats().then(setStats).catch(() => {});
  }, []);

  const handleQuery = async () => {
    if (!query.trim()) return;
    setLoading('query');
    try {
      const res = await ragQuery(query, topK);
      setQueryResults(res);
    } catch (e: any) {
      alert(e.message);
    } finally {
      setLoading('');
    }
  };

  const handleTestAudit = async () => {
    if (!auditId.trim()) return;
    setLoading('audit');
    setAuditResults(null);
    try {
      const res = await ragTestAudit(auditId);
      setAuditResults(res);
    } catch (e: any) {
      alert(e.message);
    } finally {
      setLoading('');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-gray-900">RAG Validation Tool</h1>
        <p className="text-sm text-gray-500">
          Test the vector store retrieval to validate that evidence exists for audit questions.
        </p>
      </div>

      {/* Stats */}
      {stats && (
        <div className="bg-white border border-gray-200 rounded-lg p-4">
          <h3 className="text-sm font-semibold text-gray-800 mb-3 flex items-center gap-1">
            <Database size={16} />
            Vector Store Stats
          </h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-center">
            <div className="bg-indigo-50 rounded p-2">
              <div className="text-lg font-bold text-indigo-700">{stats.total_chunks}</div>
              <div className="text-xs text-indigo-600">Total Chunks</div>
            </div>
            <div className="bg-indigo-50 rounded p-2">
              <div className="text-lg font-bold text-indigo-700">{stats.unique_sources}</div>
              <div className="text-xs text-indigo-600">Source Documents</div>
            </div>
            <div className="bg-indigo-50 rounded p-2 col-span-2">
              <div className="text-xs text-indigo-600 mb-1">Categories</div>
              <div className="flex flex-wrap gap-1 justify-center">
                {Object.entries(stats.categories || {}).map(([cat, count]) => (
                  <span key={cat} className="px-2 py-0.5 bg-white rounded text-xs text-indigo-700">
                    {cat}: {count as number}
                  </span>
                ))}
              </div>
            </div>
          </div>
          {stats.sources && stats.sources.length > 0 && (
            <details className="mt-3">
              <summary className="text-xs text-gray-500 cursor-pointer hover:text-gray-700">
                View all source documents ({stats.unique_sources})
              </summary>
              <div className="mt-2 max-h-40 overflow-y-auto space-y-1">
                {stats.sources.map((s: any, i: number) => (
                  <div key={i} className="flex items-center gap-2 text-xs text-gray-600">
                    <FileText size={12} className="text-gray-400" />
                    <span className="flex-1"><PdfLink filename={s.file} /></span>
                    <span className="text-gray-400">{s.chunks} chunks</span>
                  </div>
                ))}
              </div>
            </details>
          )}
        </div>
      )}

      {/* Free-text query */}
      <div className="bg-white border border-gray-200 rounded-lg p-4">
        <h3 className="text-sm font-semibold text-gray-800 mb-3 flex items-center gap-1">
          <Search size={16} />
          Free-Text RAG Query
        </h3>
        <div className="flex gap-2">
          <input
            type="text"
            value={query}
            onChange={e => setQuery(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && handleQuery()}
            placeholder="Enter a question or search term..."
            className="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
          />
          <input
            type="number"
            value={topK}
            onChange={e => setTopK(Number(e.target.value))}
            min={1}
            max={50}
            className="w-16 px-2 py-2 border border-gray-300 rounded-lg text-sm text-center"
            title="Top K"
          />
          <button
            onClick={handleQuery}
            disabled={loading === 'query'}
            className="px-4 py-2 bg-indigo-600 text-white rounded-lg text-sm hover:bg-indigo-700 disabled:opacity-50"
          >
            {loading === 'query' ? 'Searching...' : 'Search'}
          </button>
        </div>

        {queryResults && (
          <div className="mt-4">
            <p className="text-xs text-gray-500 mb-2">
              Found {queryResults.results_returned} chunks (out of {queryResults.total_chunks_in_store} total)
            </p>
            <div className="space-y-2 max-h-96 overflow-y-auto">
              {queryResults.results.map((r: any, i: number) => (
                <div key={i} className="border border-gray-100 rounded p-3 bg-gray-50">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-xs font-medium text-gray-700">
                      <PdfLink filename={r.source_file} /> (p. {r.page_number})
                    </span>
                    <SimilarityBar value={r.similarity} />
                  </div>
                  <p className="text-xs text-gray-600 whitespace-pre-wrap">{r.text}</p>
                  <span className="inline-block mt-1 text-xs text-gray-400">{r.category}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Audit test */}
      <div className="bg-white border border-gray-200 rounded-lg p-4">
        <h3 className="text-sm font-semibold text-gray-800 mb-3 flex items-center gap-1">
          <FlaskConical size={16} />
          Test Audit Questions Against RAG
        </h3>
        <p className="text-xs text-gray-500 mb-3">
          Runs every question from an audit through the RAG retrieval (no LLM) and grades evidence quality.
        </p>
        <div className="flex gap-2">
          <input
            type="text"
            value={auditId}
            onChange={e => setAuditId(e.target.value)}
            placeholder="Paste audit ID..."
            className="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm font-mono focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
          />
          <button
            onClick={handleTestAudit}
            disabled={loading === 'audit'}
            className="px-4 py-2 bg-indigo-600 text-white rounded-lg text-sm hover:bg-indigo-700 disabled:opacity-50"
          >
            {loading === 'audit' ? 'Testing...' : 'Run Test'}
          </button>
        </div>

        {auditResults && (
          <div className="mt-4">
            {/* Summary */}
            <div className="grid grid-cols-3 md:grid-cols-6 gap-2 text-center mb-4">
              <div className="bg-gray-50 rounded p-2">
                <div className="text-lg font-bold text-gray-700">{auditResults.total_questions}</div>
                <div className="text-xs text-gray-500">Questions</div>
              </div>
              <div className="bg-green-50 rounded p-2">
                <div className="text-lg font-bold text-green-700">{auditResults.summary.strong}</div>
                <div className="text-xs text-green-600">Strong</div>
              </div>
              <div className="bg-yellow-50 rounded p-2">
                <div className="text-lg font-bold text-yellow-700">{auditResults.summary.moderate}</div>
                <div className="text-xs text-yellow-600">Moderate</div>
              </div>
              <div className="bg-orange-50 rounded p-2">
                <div className="text-lg font-bold text-orange-700">{auditResults.summary.weak}</div>
                <div className="text-xs text-orange-600">Weak</div>
              </div>
              <div className="bg-red-50 rounded p-2">
                <div className="text-lg font-bold text-red-700">{auditResults.summary.very_weak}</div>
                <div className="text-xs text-red-600">Very Weak</div>
              </div>
              <div className="bg-gray-50 rounded p-2">
                <div className="text-lg font-bold text-gray-700">{auditResults.summary.no_evidence}</div>
                <div className="text-xs text-gray-500">No Evidence</div>
              </div>
            </div>

            <p className="text-xs text-gray-500 mb-2">
              Average top similarity: {Math.round(auditResults.summary.avg_top_similarity * 100)}% | Top-K: {auditResults.retrieval_top_k} | Store: {auditResults.total_chunks_in_store} chunks
            </p>

            {/* Question-by-question */}
            <div className="space-y-1 max-h-[500px] overflow-y-auto">
              {auditResults.questions.map((q: any) => (
                <div key={q.question_number} className="border border-gray-100 rounded">
                  <button
                    onClick={() => setExpandedQ(expandedQ === q.question_number ? null : q.question_number)}
                    className="w-full text-left p-3 flex items-center gap-2 hover:bg-gray-50"
                  >
                    {expandedQ === q.question_number ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                    <span className="text-xs font-bold text-gray-400 w-8">Q{q.question_number}</span>
                    <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${GRADE_COLORS[q.grade]}`}>
                      {q.grade.replace('_', ' ')}
                    </span>
                    <SimilarityBar value={q.top_similarity} />
                    <span className="flex-1 text-xs text-gray-600 truncate">{q.question_text}</span>
                  </button>
                  {expandedQ === q.question_number && (
                    <div className="px-3 pb-3 border-t border-gray-100">
                      <p className="text-sm text-gray-700 py-2">{q.question_text}</p>
                      <div className="text-xs text-gray-400 mb-2">
                        Reference: {q.reference} | Top: {Math.round(q.top_similarity * 100)}% Avg: {Math.round(q.avg_similarity * 100)}%
                        {q.source_files.length > 0 && (
                          <div className="mt-1">Sources: {q.source_files.map((f: string, i: number) => (
                            <span key={f}>{i > 0 && ', '}<PdfLink filename={f} /></span>
                          ))}</div>
                        )}
                      </div>
                      {q.chunks.length > 0 ? (
                        <div className="space-y-2">
                          {q.chunks.map((c: any, i: number) => (
                            <div key={i} className="bg-gray-50 rounded p-2">
                              <div className="flex items-center justify-between mb-1">
                                <span className="text-xs font-medium text-gray-600">
                                  <PdfLink filename={c.source_file} /> (p. {c.page_number})
                                </span>
                                <SimilarityBar value={c.similarity} />
                              </div>
                              <p className="text-xs text-gray-500 whitespace-pre-wrap">{c.text}</p>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <p className="text-xs text-red-500">No evidence found in vector store for this question.</p>
                      )}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
