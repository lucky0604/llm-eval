const API_BASE = '/api';

function getToken(): string | null {
  return localStorage.getItem('token');
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> || {}),
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  if (!(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
  }
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (res.status === 401) {
    localStorage.removeItem('token');
    window.location.href = '/login';
    throw new Error('Unauthorized');
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || res.statusText);
  }
  return res.json();
}

// Auth
export const auth = {
  login: (email: string, password: string) =>
    request<{ access_token: string }>('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  me: () => request<{ id: string; email: string; role: string; tenant_id: string | null }>('/auth/me'),
};

// Tenants
export const tenants = {
  list: () => request<{ id: string; name: string; status: string }[]>('/tenants'),
  create: (name: string) => request<{ id: string; name: string; status: string }>('/tenants', { method: 'POST', body: JSON.stringify({ name }) }),
};

// Projects
export const projects = {
  list: () => request<{ id: string; tenant_id: string; name: string; key: string; description: string | null }[]>('/projects'),
  create: (data: { tenant_id: string; name: string; key: string; description?: string }) =>
    request('/projects', { method: 'POST', body: JSON.stringify(data) }),
  get: (id: string) => request(`/projects/${id}`),
  addMember: (projectId: string, userId: string, role: string) =>
    request(`/projects/${projectId}/members`, { method: 'POST', body: JSON.stringify({ user_id: userId, role }) }),
};

// Models
export const models = {
  list: () => request<any[]>('/models'),
  create: (data: any) => request('/models', { method: 'POST', body: JSON.stringify(data) }),
  update: (id: string, data: any) => request(`/models/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  delete: (id: string) => request(`/models/${id}`, { method: 'DELETE' }),
};

// Judge Models
export const judgeModels = {
  list: () => request<any[]>('/judge-models'),
  create: (data: any) => request('/judge-models', { method: 'POST', body: JSON.stringify(data) }),
  update: (id: string, data: any) => request(`/judge-models/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  delete: (id: string) => request(`/judge-models/${id}`, { method: 'DELETE' }),
};

// Datasets
export const datasets = {
  list: (projectId?: string) => request<any[]>(`/datasets${projectId ? `?project_id=${projectId}` : ''}`),
  create: (data: any) => request('/datasets', { method: 'POST', body: JSON.stringify(data) }),
  get: (id: string) => request(`/datasets/${id}`),
  uploadVersion: (datasetId: string, file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    return request(`/datasets/${datasetId}/versions`, { method: 'POST', body: formData });
  },
  listVersions: (datasetId: string) => request<any[]>(`/datasets/${datasetId}/versions`),
  previewVersion: (versionId: string) => request(`/datasets/versions/${versionId}/preview`),
  delete: (id: string) => request(`/datasets/${id}`, { method: 'DELETE' }),
};

// Eval Configs
export const evalConfigs = {
  list: (projectId?: string) => request<any[]>(`/eval-configs${projectId ? `?project_id=${projectId}` : ''}`),
  create: (data: any) => request('/eval-configs', { method: 'POST', body: JSON.stringify(data) }),
  get: (id: string) => request(`/eval-configs/${id}`),
  update: (id: string, data: any) => request(`/eval-configs/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  delete: (id: string) => request(`/eval-configs/${id}`, { method: 'DELETE' }),
};

// Evaluations
export const evaluations = {
  list: (projectId?: string) => request<any[]>(`/evaluations${projectId ? `?project_id=${projectId}` : ''}`),
  create: (configId: string, datasetVersionId: string) =>
    request('/evaluations', { method: 'POST', body: JSON.stringify({ config_id: configId, dataset_version_id: datasetVersionId }) }),
  get: (id: string) => request<any>(`/evaluations/${id}`),
  cancel: (id: string) => request(`/evaluations/${id}/cancel`, { method: 'POST' }),
  metrics: (id: string) => request<any>(`/evaluations/${id}/metrics`),
  samples: (id: string, offset = 0, limit = 50) =>
    request<any[]>(`/evaluations/${id}/samples?offset=${offset}&limit=${limit}`),
  langfuseLink: (id: string) => request(`/evaluations/${id}/langfuse-link`),
};

// Admin
export const admin = {
  getSettings: () => request<any>('/admin/settings'),
  updateSettings: (data: any) => request('/admin/settings', { method: 'PUT', body: JSON.stringify(data) }),
};
