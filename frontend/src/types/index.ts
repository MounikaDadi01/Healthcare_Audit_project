export interface AuditSession {
  audit_id: string;
  filename: string;
  question_count: number;
  completed_count: number;
  status: string;
  created_at: string;
}

export interface AuditQuestion {
  id: number;
  audit_id: string;
  question_number: number;
  question_text: string;
  reference: string;
  status: 'pending' | 'analyzing' | 'completed' | 'error';
  compliance: 'yes' | 'no' | 'partial' | null;
  confidence: number | null;
  citation: string | null;
  evidence_snippets: EvidenceSnippet[] | null;
  source_policies: string[] | null;
  reasoning: string | null;
  analyzed_at: string | null;
}

export interface EvidenceSnippet {
  text: string;
  source_file: string;
  page_number: number;
  category: string;
}

export interface ProgressEvent {
  type: 'progress' | 'question_result' | 'error' | 'complete' | 'stopped';
  current?: number;
  total?: number;
  question_number?: number;
  compliance?: string;
  confidence?: number;
  citation?: string;
  source_policy?: string;
  reasoning?: string;
  error?: string;
  met?: number;
  not_met?: number;
  partial?: number;
}

export interface PolicyStatus {
  total_files: number;
  indexed_files: number;
  total_chunks: number;
  chunk_count: number;
  status: string;
}

export interface Settings {
  llm_provider: string;
  llm_model: string;
  ollama_url: string;
  has_openai_key: boolean;
  has_gemini_key: boolean;
}
