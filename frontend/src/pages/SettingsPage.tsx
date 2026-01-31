import { useState, useEffect } from 'react';
import { getPolicyStatus, triggerIndex } from '../api/client';
import { Database, RefreshCw } from 'lucide-react';

export default function SettingsPage() {
  const [policyStatus, setPolicyStatus] = useState<any>(null);
  const [indexing, setIndexing] = useState(false);

  useEffect(() => {
    getPolicyStatus().then(setPolicyStatus).catch(() => {});
  }, []);

  const handleReindex = async () => {
    setIndexing(true);
    try {
      await triggerIndex();
      // Poll for updates
      const interval = setInterval(async () => {
        const status = await getPolicyStatus();
        setPolicyStatus(status);
        if (status.status !== 'indexing') {
          clearInterval(interval);
          setIndexing(false);
        }
      }, 3000);
    } catch (e: any) {
      setIndexing(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">Settings</h1>

      {/* Policy Index */}
      <div className="bg-white border border-gray-200 rounded-lg p-5 space-y-4">
        <h2 className="text-lg font-semibold text-gray-800 flex items-center gap-2">
          <Database size={20} className="text-indigo-500" />
          Policy Index
        </h2>

        {policyStatus && (
          <div className="text-sm text-gray-600 space-y-1">
            <p>Status: <span className="font-medium">{policyStatus.status || 'unknown'}</span></p>
            <p>Chunks indexed: <span className="font-medium">{(policyStatus.chunk_count || 0).toLocaleString()}</span></p>
          </div>
        )}

        <button
          onClick={handleReindex}
          disabled={indexing}
          className="flex items-center gap-1 px-4 py-2 text-sm bg-white border border-gray-300 rounded-lg hover:bg-gray-50 disabled:opacity-50"
        >
          <RefreshCw size={16} className={indexing ? 'animate-spin' : ''} />
          {indexing ? 'Indexing...' : 'Re-index Policies'}
        </button>
      </div>
    </div>
  );
}
