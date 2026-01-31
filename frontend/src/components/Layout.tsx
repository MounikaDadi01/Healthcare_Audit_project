import { Link, useLocation } from 'react-router-dom';
import { Shield, Settings, Upload, FlaskConical } from 'lucide-react';

export default function Layout({ children }: { children: React.ReactNode }) {
  const location = useLocation();

  return (
    <div className="min-h-screen bg-gray-50">
      <nav className="bg-white border-b border-gray-200 px-6 py-3">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2 text-indigo-700 font-bold text-lg">
            <Shield size={24} />
            Compliance Audit Tool
          </Link>
          <div className="flex items-center gap-4">
            <Link
              to="/"
              className={`flex items-center gap-1 px-3 py-1.5 rounded text-sm ${
                location.pathname === '/' ? 'bg-indigo-50 text-indigo-700' : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              <Upload size={16} />
              Upload
            </Link>
            <Link
              to="/rag-test"
              className={`flex items-center gap-1 px-3 py-1.5 rounded text-sm ${
                location.pathname === '/rag-test' ? 'bg-indigo-50 text-indigo-700' : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              <FlaskConical size={16} />
              RAG Test
            </Link>
            <Link
              to="/settings"
              className={`flex items-center gap-1 px-3 py-1.5 rounded text-sm ${
                location.pathname === '/settings' ? 'bg-indigo-50 text-indigo-700' : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              <Settings size={16} />
              Settings
            </Link>
          </div>
        </div>
      </nav>
      <main className="max-w-7xl mx-auto px-6 py-6">{children}</main>
    </div>
  );
}
