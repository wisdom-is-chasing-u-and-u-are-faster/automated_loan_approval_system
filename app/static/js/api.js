/**
 * Automatic Loan Approval System - REST API Client Module
 * Connects frontend UI views to backend REST endpoints.
 */

const API_BASE_URL = '/api/v1';

const apiClient = {
  /**
   * Health and readiness probe
   */
  async getHealth() {
    const res = await fetch('/health');
    if (!res.ok) throw new Error(`Health check failed: ${res.status}`);
    return await res.json();
  },

  /**
   * Query underwriter applications queue with filters
   * @param {Object} params - { status, risk_tier, search, sort_by, order }
   */
  async getApplications(params = {}) {
    const query = new URLSearchParams();
    if (params.status && params.status !== 'All') query.append('status', params.status);
    if (params.risk_tier && params.risk_tier !== 'All') query.append('risk_tier', params.risk_tier);
    if (params.search) query.append('search', params.search);
    if (params.sort_by) query.append('sort_by', params.sort_by);
    if (params.order) query.append('order', params.order);

    const res = await fetch(`${API_BASE_URL}/applications?${query.toString()}`);
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Failed to fetch applications (${res.status})`);
    }
    return await res.json();
  },

  /**
   * Retrieve single application detail and credit dossier
   * @param {string} appId
   */
  async getApplicationById(appId) {
    const res = await fetch(`${API_BASE_URL}/applications/${encodeURIComponent(appId)}`);
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Failed to fetch application ${appId}`);
    }
    return await res.json();
  },

  /**
   * Submit multi-step borrower application
   * @param {Object} data
   */
  async createApplication(data) {
    const res = await fetch(`${API_BASE_URL}/applications`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Submission failed (${res.status})`);
    }
    return await res.json();
  },

  /**
   * Submit underwriter decision override with mandatory rationale
   * @param {string} appId
   * @param {Object} decisionData - { decision, rationale, requested_document_type, compliance_acknowledgment }
   */
  async submitDecision(appId, decisionData) {
    const res = await fetch(`${API_BASE_URL}/applications/${encodeURIComponent(appId)}/decision`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(decisionData)
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Failed to submit decision (${res.status})`);
    }
    return await res.json();
  },

  /**
   * Upload and process applicant document with automated OCR
   * @param {string} appId
   * @param {Object} docData - { document_type, filename, file_content_base64, file_size_bytes }
   */
  async uploadDocument(appId, docData) {
    const res = await fetch(`${API_BASE_URL}/applications/${encodeURIComponent(appId)}/documents`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(docData)
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Document upload failed (${res.status})`);
    }
    return await res.json();
  },

  /**
   * Retrieve operations and risk analytics metrics
   */
  async getAnalyticsMetrics() {
    const res = await fetch(`${API_BASE_URL}/analytics/metrics`);
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Failed to fetch analytics (${res.status})`);
    }
    return await res.json();
  }
};

window.apiClient = apiClient;
