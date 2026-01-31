const BASE = '/api';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options?.headers },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Request failed');
  }
  return res.json();
}

export async function uploadAudit(file: File) {
  const form = new FormData();
  form.append('file', file);
  const res = await fetch(`${BASE}/audit/upload`, { method: 'POST', body: form });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Upload failed');
  }
  return res.json();
}

export async function getAudit(auditId: string) {
  return request<any>(`/audit/${auditId}`);
}

export async function getQuestions(auditId: string) {
  return request<{ questions: any[] }>(`/audit/${auditId}/questions`);
}

export async function startAnalysis(auditId: string, categories?: string[]) {
  return request<any>(`/audit/${auditId}/analyze`, {
    method: 'POST',
    body: JSON.stringify({ policy_categories: categories || null }),
  });
}

export async function stopAnalysis(auditId: string) {
  return request<any>(`/audit/${auditId}/stop-analysis`, { method: 'POST' });
}

export async function reanalyzeQuestion(auditId: string, questionNumber: number) {
  return request<any>(`/audit/${auditId}/questions/${questionNumber}/reanalyze`, {
    method: 'POST',
    body: JSON.stringify({}),
  });
}

export function streamAnalysis(
  auditId: string,
  onEvent: (event: any) => void,
  onError?: (err: Event) => void,
): EventSource {
  const es = new EventSource(`${BASE}/audit/${auditId}/stream`);
  for (const type of ['progress', 'question_result', 'error', 'complete', 'stopped']) {
    es.addEventListener(type, (e) => {
      onEvent(JSON.parse((e as MessageEvent).data));
    });
  }
  es.onerror = (e) => {
    onError?.(e);
    es.close();
  };
  return es;
}

export async function getPolicies() {
  return request<any>('/policies');
}

export async function getPolicyStatus() {
  return request<any>('/policies/status');
}

export async function triggerIndex() {
  return request<any>('/policies/index', { method: 'POST' });
}

export async function getSettings() {
  return request<any>('/settings');
}

export async function updateSettings(data: any) {
  return request<any>('/settings', {
    method: 'PUT',
    body: JSON.stringify(data),
  });
}

export async function testLlm() {
  return request<any>('/settings/test-llm', { method: 'POST' });
}

export async function getHealth() {
  return request<any>('/health');
}

export async function getPartialQuestions(auditId: string) {
  return request<any>(`/audit/${auditId}/partial-questions`);
}

export async function overrideQuestion(auditId: string, questionNumber: number, userOverride: string, note: string = '') {
  return request<any>(`/audit/${auditId}/questions/${questionNumber}/override`, {
    method: 'PUT',
    body: JSON.stringify({ user_override: userOverride, override_note: note }),
  });
}

export async function bulkOverridePartial(auditId: string, overrideValue: string) {
  return request<any>(`/audit/${auditId}/bulk-override-partial`, {
    method: 'POST',
    body: JSON.stringify({ override_value: overrideValue }),
  });
}

// Follow-up
export async function generateFollowups(auditId: string) {
  return request<any>(`/audit/${auditId}/generate-followups`, { method: 'POST' });
}

export async function submitFollowup(auditId: string, questionNumber: number, answer: string, followupQuestion: string) {
  return request<any>(`/audit/${auditId}/questions/${questionNumber}/followup`, {
    method: 'POST',
    body: JSON.stringify({ answer, followup_question: followupQuestion }),
  });
}

// RAG Debug
export async function ragQuery(query: string, topK: number = 10) {
  return request<any>('/rag/query', {
    method: 'POST',
    body: JSON.stringify({ query, top_k: topK }),
  });
}

export async function ragTestAudit(auditId: string) {
  return request<any>(`/rag/test-audit/${auditId}`, { method: 'POST' });
}

export async function ragStats() {
  return request<any>('/rag/stats');
}
