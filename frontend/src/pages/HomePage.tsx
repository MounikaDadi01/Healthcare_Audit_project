import { useNavigate } from 'react-router-dom';
import { useEffect, useState } from 'react';
import FileUpload from '../components/FileUpload';
import { uploadAudit, getPolicyStatus } from '../api/client';
import { Database, CheckCircle2 } from 'lucide-react';

export default function HomePage() {
  const navigate = useNavigate();
  const [policyStatus, setPolicyStatus] = useState<any>(null);

  useEffect(() => {
    getPolicyStatus().then(setPolicyStatus).catch(() => {});
  }, []);

  const handleUpload = async (file: File) => {
    const result = await uploadAudit(file);
    navigate(`/audit/${result.audit_id}`);
  };

  return (
    <div className="max-w-2xl mx-auto mt-12">
      <div className="text-center mb-8">
        <h1 className="text-3xl font-bold text-gray-900">Healthcare Compliance Audit</h1>
        <p className="mt-2 text-gray-600">
          Upload a DHCS audit questionnaire PDF to check policy compliance
        </p>
      </div>

      <FileUpload onUpload={handleUpload} />

      {policyStatus && (
        <div className="mt-6 bg-white border border-gray-200 rounded-lg p-4 flex items-center gap-3">
          <Database size={20} className="text-indigo-500" />
          <div className="flex-1">
            <p className="text-sm font-medium text-gray-800">Policy Index</p>
            <p className="text-xs text-gray-500">
              {policyStatus.chunk_count > 0
                ? `${policyStatus.chunk_count.toLocaleString()} chunks indexed from policy documents`
                : 'No policies indexed yet. Go to Settings to index.'}
            </p>
          </div>
          {policyStatus.chunk_count > 0 && (
            <CheckCircle2 size={20} className="text-green-500" />
          )}
        </div>
      )}

      <div className="mt-8 bg-indigo-50 border border-indigo-100 rounded-lg p-4">
        <h3 className="text-sm font-semibold text-indigo-800">How it works</h3>
        <ol className="mt-2 text-sm text-indigo-700 space-y-1 list-decimal list-inside">
          <li>Upload a DHCS Submission Review Form (audit questions PDF)</li>
          <li>Questions are automatically extracted and structured</li>
          <li>AI analyzes each question against indexed policy documents</li>
          <li>Review compliance status and evidence citations for each requirement</li>
        </ol>
      </div>
    </div>
  );
}
