import { useCallback, useEffect, useState } from 'react';
import {
  analyzeResumeFile,
  checkHealth,
  extractApiError,
  getGeminiStatus,
  getKnowledgeBaseStatus,
} from './services/api.js';
import Navbar from './components/Navbar.jsx';
import Footer from './components/Footer.jsx';
import HomePage from './pages/HomePage.jsx';
import AnalyzerPage from './pages/AnalyzerPage.jsx';
import DashboardPage from './pages/DashboardPage.jsx';
import RecommendationsPage from './pages/RecommendationsPage.jsx';
import ChatbotPage from './pages/ChatbotPage.jsx';
import AboutPage from './pages/AboutPage.jsx';

export default function App() {
  const [activePage, setActivePage] = useState('home');
  const [health, setHealth] = useState(null);
  const [ragStatus, setRagStatus] = useState(null);
  const [ragError, setRagError] = useState('');
  const [geminiStatus, setGeminiStatus] = useState(null);
  const [result, setResult] = useState(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [uploadError, setUploadError] = useState('');

  const refreshRagStatus = useCallback(async () => {
    try {
      const data = await getKnowledgeBaseStatus();
      setRagStatus(data);
      setRagError('');
    } catch (err) {
      setRagError(extractApiError(err));
    }
  }, []);

  useEffect(() => {
    checkHealth()
      .then((data) => setHealth(data))
      .catch(() => setHealth(null));
    getGeminiStatus()
      .then((data) => setGeminiStatus(data))
      .catch(() => setGeminiStatus(null));
    refreshRagStatus();
  }, [refreshRagStatus]);

  const navigate = (pageId) => {
    setActivePage(pageId);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleAnalyze = async (file) => {
    setAnalyzing(true);
    setUploadError('');
    try {
      const data = await analyzeResumeFile(file);
      setResult(data);
      navigate('dashboard');
    } catch (err) {
      setResult(null);
      setUploadError(extractApiError(err));
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <div className="app-shell">
      <Navbar
        activePage={activePage}
        onNavigate={navigate}
        hasAnalysis={Boolean(result)}
        backendOnline={Boolean(health)}
        ragReady={Boolean(ragStatus?.rag_ready)}
        geminiReady={Boolean(geminiStatus?.gemini_ready)}
      />

      <main className="main-container">
        {activePage === 'home' && (
          <HomePage
            onNavigate={navigate}
            health={health}
            ragStatus={ragStatus}
            geminiStatus={geminiStatus}
          />
        )}

        {activePage === 'analyzer' && (
          <AnalyzerPage
            onAnalyze={handleAnalyze}
            isLoading={analyzing}
            errorMessage={uploadError}
            ragStatus={ragStatus}
            ragError={ragError}
            onRefreshRag={refreshRagStatus}
            hasResult={Boolean(result)}
            onOpenDashboard={() => navigate('dashboard')}
          />
        )}

        {activePage === 'dashboard' && (
          <DashboardPage result={result} onNavigate={navigate} />
        )}

        {activePage === 'recommendations' && (
          <RecommendationsPage result={result} onNavigate={navigate} />
        )}

        {activePage === 'chatbot' && (
          <ChatbotPage
            result={result}
            ragReady={Boolean(ragStatus?.rag_ready)}
            geminiReady={Boolean(geminiStatus?.gemini_ready)}
            onNavigate={navigate}
          />
        )}

        {activePage === 'about' && <AboutPage />}
      </main>

      <Footer onNavigate={navigate} />
    </div>
  );
}
