import axios from 'axios';

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/+$/, '') || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 120000, // Allow enough time for first-time embedding model load when indexing
});

export function extractApiError(error) {
  if (error.response?.data?.detail) {
    const detail = error.response.data.detail;
    return typeof detail === 'string' ? detail : JSON.stringify(detail);
  }
  if (error.request) {
    return 'Could not reach the backend API. Make sure FastAPI is running on ' + API_BASE_URL;
  }
  return error.message || 'An unexpected error occurred.';
}

export async function checkHealth() {
  const { data } = await api.get('/api/health');
  return data;
}

export async function analyzeResumeFile(file) {
  const formData = new FormData();
  formData.append('file', file);
  const { data } = await api.post('/api/resume/analyze', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
}

export async function askCareerQuestion(
  question,
  skills = [],
  targetRole = null,
  resumeContext = null,
  topK = 4
) {
  const { data } = await api.post('/api/career/ask', {
    question,
    skills,
    target_role: targetRole,
    resume_context: resumeContext,
    top_k: topK,
  });
  return data;
}

export async function semanticSearchKnowledgeBase(query, topK = 4, roleId = null) {
  const { data } = await api.post('/api/career/search', {
    query,
    top_k: topK,
    role_id: roleId,
  });
  return data;
}

export async function getCareerRoles() {
  const { data } = await api.get('/api/career/roles');
  return data;
}

export async function getKnowledgeBaseStatus() {
  const { data } = await api.get('/api/career/knowledge-base/status');
  return data;
}

export async function indexKnowledgeBase(reset = false) {
  const { data } = await api.post('/api/career/knowledge-base/index', { reset });
  return data;
}

export async function getGeminiStatus() {
  const { data } = await api.get('/api/career/gemini/status');
  return data;
}

export async function generateCareerRoadmap(targetRole, skills = [], missingSkills = []) {
  const { data } = await api.post('/api/career/roadmap', {
    target_role: targetRole,
    skills,
    missing_skills: missingSkills,
  });
  return data;
}

export default api;
