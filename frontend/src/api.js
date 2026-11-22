import axios from 'axios';

const api = axios.create({
  baseURL: 'http://localhost:8000',
  headers: { 'Content-Type': 'application/json' },
});

// Attach JWT token to every request if one is stored
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('rs_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const authApi = {
  register: (data) => api.post('/auth/register', data),
  login: (data) => api.post('/auth/login', data),
  me: () => api.get('/auth/me'),
  forgotPassword: (email) => api.post('/auth/forgot-password', { email }),
  resetPassword: (token, new_password) =>
    api.post('/auth/reset-password', { token, new_password }),
};

export const sitesApi = {
  list: () => api.get('/sites'),
  get: (id) => api.get(`/sites/${id}`),
  create: (data) => api.post('/sites', data),
  update: (id, data) => api.put(`/sites/${id}`, data),
  delete: (id) => api.delete(`/sites/${id}`),
};

export const keywordsApi = {
  list: (siteId) => api.get(`/sites/${siteId}/keywords`),
  add: (siteId, data) => api.post(`/sites/${siteId}/keywords`, data),
  delete: (siteId, keywordId) => api.delete(`/sites/${siteId}/keywords/${keywordId}`),
  addSnapshot: (siteId, keywordId, data) =>
    api.post(`/sites/${siteId}/keywords/${keywordId}/snapshots`, data),
  getHistory: (siteId, keywordId, limit = 30) =>
    api.get(`/sites/${siteId}/keywords/${keywordId}/history?limit=${limit}`),
};

export default api;
