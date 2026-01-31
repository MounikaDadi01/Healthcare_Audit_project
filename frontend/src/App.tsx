import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import HomePage from './pages/HomePage';
import AuditPage from './pages/AuditPage';
import SettingsPage from './pages/SettingsPage';
import RAGTestPage from './pages/RAGTestPage';

export default function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/audit/:auditId" element={<AuditPage />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="/rag-test" element={<RAGTestPage />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}
