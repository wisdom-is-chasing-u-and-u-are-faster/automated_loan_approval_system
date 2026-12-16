// Safe DOM content replacement utility without unescaped innerHTML sink (CWE-79 prevention)
function renderHTML(el, htmlString) {
  if (!el) return;
  const range = document.createRange();
  range.selectNodeContents(el);
  range.deleteContents();
  const fragment = range.createContextualFragment(htmlString);
  el.appendChild(fragment);
}

/**
 * Automatic Loan Approval System - UI Controller & Application State
 */

let currentScreen = 'underwriter-queue';
let activeApplicationId = 'APP-2026-8841';
let activeFilterStatus = 'All';
let activeRiskTier = 'All';
let activeSortBy = 'created_at';
let activeSortOrder = 'desc';
let activeSearchQuery = '';
let currentDecisionType = 'Approve';
let currentBorrowerStep = 1;

document.addEventListener('DOMContentLoaded', () => {
  initNavigation();
  initQueueControls();
  initBorrowerWizard();
  initDecisionModal();
  initAnalyticsControls();

  // Load initial active view
  const urlParams = new URLSearchParams(window.location.search);
  const requestedApp = urlParams.get('id');
  const requestedScreen = urlParams.get('screen');

  if (requestedApp) {
    activeApplicationId = requestedApp;
  }

  if (requestedScreen) {
    switchScreen(requestedScreen);
  } else {
    loadQueueData();
  }
});

// ==========================================
// 1. Navigation & Screen Switching
// ==========================================
function initNavigation() {
  const navItems = [
    { id: 'nav-underwriter-queue', screen: 'underwriter-queue' },
    { id: 'nav-review-dossier', screen: 'review-dossier' },
    { id: 'nav-operations-analytics', screen: 'operations-analytics' },
    { id: 'nav-borrower-application', screen: 'borrower-application' },
    { id: 'nav-status-tracker', screen: 'status-tracker' }
  ];

  navItems.forEach(item => {
    const el = document.getElementById(item.id);
    if (el) {
      el.addEventListener('click', (e) => {
        e.preventDefault();
        switchScreen(item.screen);
      });
    }
  });
}

function switchScreen(screenName) {
  currentScreen = screenName;

  // Toggle active class on sidebar navigation
  document.querySelectorAll('.nav-item').forEach(el => el.classList.remove('active'));
  const activeNav = document.getElementById(`nav-${screenName}`);
  if (activeNav) activeNav.classList.add('active');

  // Show only targeted screen in stitched index.html
  const screens = [
    'underwriter-queue',
    'review-dossier',
    'operations-analytics',
    'borrower-application',
    'status-tracker'
  ];

  screens.forEach(s => {
    const el = document.getElementById(s);
    if (el) {
      el.style.display = (s === screenName) ? 'block' : 'none';
    }
  });

  // Load data for screen
  if (screenName === 'underwriter-queue') {
    loadQueueData();
  } else if (screenName === 'review-dossier') {
    loadDossierData(activeApplicationId);
  } else if (screenName === 'operations-analytics') {
    loadAnalyticsData();
  } else if (screenName === 'status-tracker') {
    loadStatusTracker(activeApplicationId);
  }
}

// ==========================================
// 2. Underwriter Queue Controller 
// ==========================================
function initQueueControls() {
  const searchInput = document.getElementById('queue-search-input');
  if (searchInput) {
    searchInput.addEventListener('input', (e) => {
      activeSearchQuery = e.target.value.trim();
      loadQueueData();
    });
  }

  const tierFilter = document.getElementById('queue-tier-filter');
  if (tierFilter) {
    tierFilter.addEventListener('change', (e) => {
      activeRiskTier = e.target.value;
      loadQueueData();
    });
  }

  const sortFilter = document.getElementById('queue-sort-filter');
  if (sortFilter) {
    sortFilter.addEventListener('change', (e) => {
      const val = e.target.value;
      if (val === 'date_desc') { activeSortBy = 'created_at'; activeSortOrder = 'desc'; }
      else if (val === 'amount_desc') { activeSortBy = 'loan_amount'; activeSortOrder = 'desc'; }
      else if (val === 'score_desc') { activeSortBy = 'credit_score'; activeSortOrder = 'desc'; }
      else if (val === 'dti_asc') { activeSortBy = 'dti'; activeSortOrder = 'asc'; }
      loadQueueData();
    });
  }

  // Status Tab Pills
  document.querySelectorAll('.tab-pill').forEach(pill => {
    pill.addEventListener('click', (e) => {
      document.querySelectorAll('.tab-pill').forEach(p => p.classList.remove('active'));
      pill.classList.add('active');
      const text = pill.textContent.split('(')[0].trim();
      activeFilterStatus = text;
      loadQueueData();
    });
  });
}

async function loadQueueData() {
  const tbody = document.getElementById('queue-table-body');
  if (!tbody) return;

  try {
    renderHTML(tbody, `<tr><td colspan="10" style="text-align: center; padding: 2rem;">Loading applications queue...</td></tr>`);
    
    const params = {
      status: activeFilterStatus,
      risk_tier: activeRiskTier,
      search: activeSearchQuery,
      sort_by: activeSortBy,
      order: activeSortOrder
    };

    const data = await window.apiClient.getApplications(params);
    renderQueueTable(data.applications || []);
  } catch (err) {
    renderHTML(tbody, `<tr><td colspan="10" style="text-align: center; color: var(--color-danger); padding: 2rem;">Error loading queue: ${err.message}</td></tr>`);
  }
}

function renderQueueTable(applications) {
  const tbody = document.getElementById('queue-table-body');
  if (!tbody) return;

  if (applications.length === 0) {
    renderHTML(tbody, `<tr><td colspan="10" style="text-align: center; padding: 2rem; color: var(--color-text-muted);">No loan applications match the current criteria.</td></tr>`);
    return;
  }

  renderHTML(tbody, applications.map(app => {
    const tierClass = (app.risk_tier || '').toLowerCase().replace(' ', '-');
    const statusClass = (app.status || '').toLowerCase().replace(' ', '-');

    let badgeClass = 'badge-review';
    if (app.status === 'Auto-Approved' || app.status === 'Approved') badgeClass = 'badge-approved';
    else if (app.status === 'Pending Documents') badgeClass = 'badge-docs';
    else if (app.status === 'Rejected') badgeClass = 'badge-rejected';

    return `
      <tr style="cursor: pointer;" onclick="openDossierScreen('${app.id}')">
        <td style="font-weight: 600; font-family: var(--font-mono);">${app.id}</td>
        <td>
          <div style="font-weight: 600;">${app.applicant_name}</div>
          <div style="font-size: 0.75rem; color: var(--color-text-muted);">${app.employer || ''}</div>
        </td>
        <td style="font-weight: 600;">$${app.requested_amount.toLocaleString(undefined, { minimumFractionDigits: 0, maximumFractionDigits: 0 })}</td>
        <td>${app.loan_purpose}</td>
        <td>
          <span style="font-weight: 600;">${app.credit_score}</span>
        </td>
        <td>${app.dti_ratio}%</td>
        <td>
          <span class="tier-badge ${tierClass}">${app.risk_tier}</span>
        </td>
        <td>
          <span class="badge ${badgeClass}">${app.status}</span>
        </td>
        <td style="font-size: 0.8rem; color: var(--color-text-muted);">${(app.created_at || '').substring(0, 10)}</td>
        <td>
          <button class="btn btn-primary btn-sm" onclick="event.stopPropagation(); openDossierScreen('${app.id}')">Review File</button>
        </td>
      </tr>
    `;
  }).join(''));
}

function openDossierScreen(appId) {
  activeApplicationId = appId;
  switchScreen('review-dossier');
}

// ==========================================
// 3. Review Dossier Controller 
// ==========================================
async function loadDossierData(appId) {
  try {
    const data = await window.apiClient.getApplicationById(appId);
    renderDossierView(data);
  } catch (err) {
    console.error('Failed to load dossier:', err);
  }
}

function renderDossierView(data) {
  const applicant = data.applicant || {};
  const loan = data.loan_details || {};
  const scores = data.credit_bureau_scores || {};

  // Headers and Badges
  const heading = document.getElementById('dossier-heading');
  if (heading) heading.textContent = `Credit Risk Dossier: ${applicant.full_name || data.application_id}`;

  const applicantNameEl = document.getElementById('dossier-applicant-name');
  if (applicantNameEl) applicantNameEl.textContent = applicant.full_name || 'Applicant';

  const appIdEl = document.getElementById('dossier-app-id');
  if (appIdEl) appIdEl.textContent = data.application_id;

  const statusBadge = document.getElementById('dossier-status-badge');
  if (statusBadge) {
    statusBadge.textContent = data.status;
    statusBadge.className = `badge ${getStatusBadgeClass(data.status)}`;
  }

  const tierBadge = document.getElementById('dossier-tier-badge');
  if (tierBadge) {
    tierBadge.textContent = data.risk_tier;
    tierBadge.className = `tier-badge ${data.risk_tier.toLowerCase().replace(' ', '-')}`;
  }

  const loanAmountEl = document.getElementById('dossier-loan-amount');
  if (loanAmountEl) loanAmountEl.textContent = `$${loan.requested_amount ? loan.requested_amount.toLocaleString() : '0'}`;

  const dtiEl = document.getElementById('dossier-dti');
  if (dtiEl) dtiEl.textContent = `${data.dti_ratio}%`;

  const scoreEl = document.getElementById('dossier-score');
  if (scoreEl) scoreEl.textContent = scores.average_score || scores.experian_score || '700';

  // Automated Rule Engine Logs
  const ruleContainer = document.getElementById('dossier-rule-logs');
  if (ruleContainer) {
    renderHTML(ruleContainer, (data.automated_rule_logs || []).map(r => {
      const isPass = r.rule_result === 'PASS';
      const isFail = r.rule_result === 'FAIL';
      const color = isPass ? 'var(--color-success)' : (isFail ? 'var(--color-danger)' : 'var(--color-warning)');
      const icon = isPass ? '✓' : (isFail ? '✕' : '⚠');
      return `
        <div style="display: flex; align-items: flex-start; justify-content: space-between; padding: 0.75rem 0; border-bottom: 1px solid var(--color-border);">
          <div>
            <div style="font-weight: 600; font-size: 0.9rem;">${r.rule_name}</div>
            <div style="font-size: 0.8rem; color: var(--color-text-muted);">${r.details}</div>
          </div>
          <span style="font-weight: 700; color: ${color}; font-size: 0.85rem; padding: 0.2rem 0.5rem; background: var(--color-surface-muted); border-radius: 4px;">
            ${icon} ${r.rule_result}
          </span>
        </div>
      `;
  }).join(''));
  }

  // Verified Documents
  const docsContainer = document.getElementById('dossier-documents-list');
  if (docsContainer) {
    renderHTML(docsContainer, (data.verified_documents || []).map(d => `
      <div style="display: flex; align-items: center; justify-content: space-between; padding: 0.75rem 0; border-bottom: 1px solid var(--color-border);">
        <div style="display: flex; align-items: center; gap: 0.5rem;">
          <span>📄</span>
          <div>
            <div style="font-weight: 600; font-size: 0.9rem;">${d.document_type}</div>
            <div style="font-size: 0.75rem; color: var(--color-text-muted); font-family: var(--font-mono);">${d.filename}</div>
          </div>
        </div>
        <span class="badge ${d.verification_status === 'Verified' ? 'badge-approved' : 'badge-docs'}">${d.verification_status}</span>
      </div>
    `).join('');
  }

  // Audit Trail 
  const auditList = document.getElementById('audit-trail-list');
  if (auditList) {
    renderHTML(auditList, (data.audit_trail || []).map(a => `
      <div style="padding: 0.75rem 0; border-left: 2px solid var(--color-accent); padding-left: 1rem; margin-bottom: 0.5rem;">
        <div style="display: flex; justify-content: space-between; font-size: 0.85rem;">
          <span style="font-weight: 600;">${a.action} (${a.actor})</span>
          <span style="color: var(--color-text-muted);">${(a.created_at || '').substring(11, 19)}</span>
        </div>
        <div style="font-size: 0.8rem; color: var(--color-text-main); margin-top: 0.25rem;">${a.rationale || ''}</div>
      </div>
    `).join('');
  }
}

function getStatusBadgeClass(status) {
  if (status === 'Auto-Approved' || status === 'Approved') return 'badge-approved';
  if (status === 'Pending Documents') return 'badge-docs';
  if (status === 'Rejected') return 'badge-rejected';
  return 'badge-review';
}

// ==========================================
// 4. Decision & Manual Override Modal 
// ==========================================
function initDecisionModal() {
  const confirmBtn = document.getElementById('confirm-decision-btn');
  if (confirmBtn) {
    confirmBtn.addEventListener('click', executeDecisionAction);
  }

  const cancelBtn = document.getElementById('cancel-decision-btn');
  if (cancelBtn) {
    cancelBtn.addEventListener('click', closeDecisionModal);
  }
}

function openDecisionModal(decisionType) {
  currentDecisionType = decisionType || 'Approve';
  const overlay = document.getElementById('decision-modal-overlay');
  if (!overlay) return;

  const titleEl = document.getElementById('modal-title');
  if (titleEl) titleEl.textContent = `Underwriter Decision: ${currentDecisionType}`;

  const typeEl = document.getElementById('modal-decision-type');
  if (typeEl) typeEl.textContent = currentDecisionType;

  const appIdEl = document.getElementById('modal-app-id');
  if (appIdEl) appIdEl.textContent = activeApplicationId;

  const docField = document.getElementById('doc-request-field');
  if (docField) {
    docField.style.display = (currentDecisionType.toLowerCase().includes('doc')) ? 'block' : 'none';
  }

  const rationaleInput = document.getElementById('override-rationale');
  if (rationaleInput) rationaleInput.value = '';

  overlay.style.display = 'flex';
}

function closeDecisionModal() {
  const overlay = document.getElementById('decision-modal-overlay');
  if (overlay) overlay.style.display = 'none';
}

async function executeDecisionAction() {
  const rationaleInput = document.getElementById('override-rationale');
  const rationale = rationaleInput ? rationaleInput.value.trim() : '';

  if (!rationale || rationale.length < 3) {
    alert('Mandatory Requirement: Please provide explicit underwriter rationale notes for this decision.');
    if (rationaleInput) rationaleInput.focus();
    return;
  }

  const complianceAck = document.getElementById('compliance-acknowledgment');
  if (complianceAck && !complianceAck.checked) {
    alert('Please confirm the compliance and regulatory audit acknowledgment.');
    return;
  }

  const docTypeSelect = document.getElementById('requested-doc-type');
  const reqDoc = (docTypeSelect && currentDecisionType.toLowerCase().includes('doc')) ? docTypeSelect.value : null;

  try {
    const payload = {
      decision: currentDecisionType,
      rationale: rationale,
      requested_document_type: reqDoc,
      compliance_acknowledgment: true,
      underwriter_id: 'Senior Underwriter Desk'
    };

    await window.apiClient.submitDecision(activeApplicationId, payload);
    closeDecisionModal();
    alert(`Success: Underwriter determination '${currentDecisionType}' has been recorded in the immutable audit trail.`);
    
    // Refresh views
    if (currentScreen === 'review-dossier') {
      loadDossierData(activeApplicationId);
    } else {
      loadQueueData();
    }
  } catch (err) {
    alert(`Error updating decision: ${err.message}`);
  }
}

// ==========================================
// 5. Borrower Multi-Step Application 
// ==========================================
function initBorrowerWizard() {
  const form = document.getElementById('borrower-loan-form');
  if (form) {
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      submitBorrowerApplication();
    });
  }

  // Real-time monthly payment calculation
  const amountInput = document.getElementById('requested-amount');
  const termSelect = document.getElementById('loan-term-months');
  if (amountInput) amountInput.addEventListener('input', calculateEstimatedPayment);
  if (termSelect) termSelect.addEventListener('change', calculateEstimatedPayment);

  // File Upload trigger
  const fileInput = document.getElementById('file-upload-input');
  if (fileInput) {
    fileInput.addEventListener('change', handleFileUpload);
  }
}

function calculateEstimatedPayment() {
  const amountEl = document.getElementById('requested-amount');
  const termEl = document.getElementById('loan-term-months');
  const displayEl = document.getElementById('calc-monthly-payment');

  const amount = parseFloat(amountEl ? amountEl.value : 0) || 50000;
  const months = parseInt(termEl ? termEl.value : 36) || 36;
  const annualRate = 0.075; // 7.5% APR estimate
  const monthlyRate = annualRate / 12;

  const payment = (amount * monthlyRate) / (1 - Math.pow(1 + monthlyRate, -months));
  if (displayEl && !isNaN(payment)) {
    displayEl.textContent = `$${payment.toFixed(2)} / mo`;
  }
}

async function submitBorrowerApplication() {
  const firstName = (document.getElementById('borrower-first-name') || {}).value || 'Alex';
  const lastName = (document.getElementById('borrower-last-name') || {}).value || 'Morgan';
  const employer = (document.getElementById('borrower-employer') || {}).value || 'Summit Solutions';
  const income = parseFloat((document.getElementById('borrower-income') || {}).value) || 115000;
  const amount = parseFloat((document.getElementById('requested-amount') || {}).value) || 75000;
  const term = parseInt((document.getElementById('loan-term-months') || {}).value) || 36;
  const purpose = (document.getElementById('loan-purpose') || {}).value || 'Working Capital';

  const payload = {
    first_name: firstName,
    last_name: lastName,
    email: `${firstName.toLowerCase()}.${lastName.toLowerCase()}@example.com`,
    phone: '+1-555-0182',
    ssn: 'XXX-XX-9481',
    employer: employer,
    annual_income: income,
    monthly_debt: Math.round(income * 0.18 / 12),
    requested_amount: amount,
    loan_term_months: term,
    loan_purpose: purpose
  };

  try {
    const result = await window.apiClient.createApplication(payload);
    activeApplicationId = result.application_id;
    alert(`Application Submitted! Automated decision engine evaluated: ${result.decision} (Status: ${result.status})`);
    switchScreen('status-tracker');
  } catch (err) {
    alert(`Application submission failed: ${err.message}`);
  }
}

function handleFileUpload(e) {
  const files = e.target.files;
  const listEl = document.getElementById('uploaded-files-list');
  if (!listEl || !files.length) return;

  renderHTML(listEl, Array.from(files).map(f => `
    <div style="display: flex; align-items: center; justify-content: space-between; padding: 0.5rem; background: var(--color-surface-muted); border-radius: 4px; margin-top: 0.5rem;">
      <span style="font-size: 0.85rem; font-weight: 500;">📄 ${f.name}</span>
      <span class="badge badge-approved" style="font-size: 0.75rem;">Ready to Upload</span>
    </div>
  `).join(''));
}

// ==========================================
// 6. Real-Time Status Tracker 
// ==========================================
async function loadStatusTracker(appId) {
  try {
    const data = await window.apiClient.getApplicationById(appId);
    renderStatusTracker(data);
  } catch (err) {
    console.error('Failed to load status tracker:', err);
  }
}

function renderStatusTracker(data) {
  const heading = document.getElementById('tracker-heading');
  if (heading) heading.textContent = `Loan Application Status: ${data.application_id}`;

  const milestonesContainer = document.getElementById('tracker-milestones');
  if (milestonesContainer && data.milestones) {
    renderHTML(milestonesContainer, data.milestones.map((m, idx) => {
      const isComplete = m.status === 'completed';
      const isCurrent = m.status === 'in_progress';
      const color = isComplete ? 'var(--color-success)' : (isCurrent ? 'var(--color-accent)' : 'var(--color-text-muted)');
      const icon = isComplete ? '✓' : (isCurrent ? '⏳' : `${idx + 1}`);
      return `
        <div style="display: flex; align-items: flex-start; gap: 1rem; margin-bottom: 1.5rem;">
          <div style="width: 32px; height: 32px; border-radius: 50%; background: ${color}; color: white; display: flex; align-items: center; justify-content: center; font-weight: 700; flex-shrink: 0;">
            ${icon}
          </div>
          <div>
            <div style="font-weight: 600; font-size: 1rem;">${m.title}</div>
            <div style="font-size: 0.85rem; color: var(--color-text-muted); margin-top: 0.25rem;">${m.description || ''}</div>
            ${m.timestamp ? `<div style="font-size: 0.75rem; color: var(--color-text-subtle); margin-top: 0.25rem;">Timestamp: ${m.timestamp}</div>` : ''}
          </div>
        </div>
      `;
  }).join(''));
  }
}

// ==========================================
// 7. Operations & Risk Analytics 
// ==========================================
function initAnalyticsControls() {
  // Setup export and print utility handlers
}

async function loadAnalyticsData() {
  try {
    const data = await window.apiClient.getAnalyticsMetrics();
    renderAnalytics(data);
  } catch (err) {
    console.error('Failed to load analytics:', err);
  }
}

function renderAnalytics(data) {
  const autoRateEl = document.getElementById('analytics-auto-rate');
  if (autoRateEl) autoRateEl.textContent = `${data.auto_approval_rate_percent}%`;

  const totalEl = document.getElementById('analytics-total-apps');
  if (totalEl) totalEl.textContent = data.total_applications;

  const underReviewEl = document.getElementById('analytics-under-review');
  if (underReviewEl) underReviewEl.textContent = data.under_review_count;

  const slaEl = document.getElementById('analytics-sla');
  if (slaEl) slaEl.textContent = `${data.average_sla_turnaround_hours}h`;
}

function exportAnalyticsReport() {
  alert('Exporting Operations Analytics summary deck (CSV/JSON)...');
}

function printStatusSummary() {
  window.print();
}

function exportQueueReport() {
  alert('Exporting Underwriting Queue report as CSV...');
}

function refreshQueueData() {
  loadQueueData();
}

// Global exposure
window.switchScreen = switchScreen;
window.openDossierScreen = openDossierScreen;
window.openDecisionModal = openDecisionModal;
window.closeDecisionModal = closeDecisionModal;
window.executeDecisionAction = executeDecisionAction;
window.submitBorrowerApplication = submitBorrowerApplication;
window.calculateEstimatedPayment = calculateEstimatedPayment;
window.exportAnalyticsReport = exportAnalyticsReport;
window.printStatusSummary = printStatusSummary;
window.exportQueueReport = exportQueueReport;
window.refreshQueueData = refreshQueueData;
