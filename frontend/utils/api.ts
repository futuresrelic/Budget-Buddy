import axios from 'axios';
import * as SecureStore from 'expo-secure-store';
import Constants from 'expo-constants';

const API_URL = Constants.expoConfig?.extra?.apiUrl || 'http://localhost:8000/api/v1';

// Create axios instance
export const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
api.interceptors.request.use(
  async (config) => {
    const token = await SecureStore.getItemAsync('accessToken');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      // Token expired, try to refresh
      // For now, just clear session
      await SecureStore.deleteItemAsync('accessToken');
      await SecureStore.deleteItemAsync('refreshToken');
    }
    return Promise.reject(error);
  }
);

// Auth API
export const authApi = {
  register: (data: { email: string; password: string; full_name: string }) =>
    api.post('/auth/register', data),

  login: (data: { email: string; password: string }) =>
    api.post('/auth/login', data),

  getMe: () =>
    api.get('/auth/me'),
};

// Plaid API
export const plaidApi = {
  createLinkToken: () =>
    api.post('/plaid/create-link-token'),

  exchangeToken: (publicToken: string) =>
    api.post('/plaid/exchange-token', { public_token: publicToken }),

  getAccounts: () =>
    api.get('/plaid/accounts'),

  syncTransactions: (accountId: number) =>
    api.post(`/plaid/sync-transactions/${accountId}`),
};

// Transactions API
export const transactionsApi = {
  getTransactions: (params?: any) =>
    api.get('/transactions', { params }),

  getSummary: (month?: number, year?: number) =>
    api.get('/transactions/summary', { params: { month, year } }),

  getTransaction: (id: number) =>
    api.get(`/transactions/${id}`),

  updateTransaction: (id: number, data: any) =>
    api.patch(`/transactions/${id}`, data),
};

// Insights API
export const insightsApi = {
  getInsights: () =>
    api.get('/insights'),

  predictCashFlow: (monthsAhead: number = 1) =>
    api.post('/insights/predict', null, { params: { months_ahead: monthsAhead } }),

  getSavingsTips: () =>
    api.get('/insights/savings-tips'),

  getRecurringTransactions: () =>
    api.get('/insights/recurring-transactions'),

  markInsightRead: (id: number) =>
    api.post(`/insights/insights/${id}/mark-read`),

  dismissInsight: (id: number) =>
    api.post(`/insights/insights/${id}/dismiss`),

  getAlerts: () =>
    api.get('/insights/alerts'),
};

// Subscription API
export const subscriptionApi = {
  createCheckoutSession: (plan: 'monthly' | 'yearly') =>
    api.post('/subscription/create-checkout-session', { plan }),

  getStatus: () =>
    api.get('/subscription/status'),

  cancel: () =>
    api.post('/subscription/cancel'),
};
