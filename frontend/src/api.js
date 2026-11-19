import axios from 'axios';

const api = axios.create({
  baseURL: '/auth',
  headers: { 'Content-Type': 'application/json' },
});

// Attach JWT token to every request if one is stored
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('rs_token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export const authApi = {
  register: (data) => api.post('/register', data),
  login: (data) => api.post('/login', data),
  me: () => api.get('/me'),
  forgotPassword: (email) => api.post('/forgot-password', { email }),
  resetPassword: (token, new_password) =>
    api.post('/reset-password', { token, new_password }),
};

export default api;
