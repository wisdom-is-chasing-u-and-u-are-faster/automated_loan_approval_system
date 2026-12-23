/**
 * ALAS Client API Service
 * Interacts with /api/v1 REST backend endpoints.
 */

const API_BASE = '/api/v1';

async function request(endpoint, options = {}) {
    const url = endpoint.startsWith('http') || endpoint.startsWith('/health') ? endpoint : `${API_BASE}${endpoint}`;
    const defaultHeaders = {
        'Content-Type': 'application/json',
        'Accept': 'application/json'
    };

    const config = {
        ...options,
        headers: {
            ...defaultHeaders,
            ...options.headers
        }
    };

    if (config.body && typeof config.body === 'object') {
        config.body = JSON.stringify(config.body);
    }

    try {
        const response = await fetch(url, config);
        const data = await response.json().catch(() => ({}));

        if (!response.ok) {
            const error = new Error(data.detail || data.title || `HTTP Error ${response.status}`);
            error.status = response.status;
            error.data = data;
            throw error;
        }

        return data;
    } catch (err) {
        console.error(`[API Error] ${options.method || 'GET'} ${url}:`, err);
        throw err;
    }
}

export const AlasAPI = {
    // Application Endpoints
    submitApplication: (data) => request('/applications', { method: 'POST', body: data }),
    getApplications: () => request('/applications', { method: 'GET' }),
    getApplication: (id) => request(`/applications/${encodeURIComponent(id)}`, { method: 'GET' }),

    // Rule Endpoints
    getRules: () => request('/rules', { method: 'GET' }),
    createDraftRule: (data) => request('/rules', { method: 'POST', body: data }),
    simulateRule: (ruleVersionId, data) => request(`/rules/${encodeURIComponent(ruleVersionId)}/simulate`, { method: 'POST', body: data }),
    publishRule: (ruleVersionId, data = {}) => request(`/rules/${encodeURIComponent(ruleVersionId)}/publish`, { method: 'POST', body: data }),

    // Audit Endpoints
    getAuditLogs: () => request('/audit-logs', { method: 'GET' }),
    replayAuditLog: (auditId) => request(`/audit-logs/${encodeURIComponent(auditId)}/replay`, { method: 'POST' }),

    // System Probes
    checkHealth: () => request('/health', { method: 'GET' }),
    checkReady: () => request('/health/ready', { method: 'GET' })
};

// Global attachment for vanilla script compatibility
if (typeof window !== 'undefined') {
    window.AlasAPI = AlasAPI;
}
