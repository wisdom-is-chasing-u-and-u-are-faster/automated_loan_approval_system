/**
 * ALAS Full-Stack Client Controller
 * Manages live UI state, event handling, real-time DTI calculation,
 * decision rendering, simulator drawer, and parity replay verification.
 * XSS-Safe: Strictly uses textContent and DOM node construction.
 */

document.addEventListener('DOMContentLoaded', () => {
    initPage();
});

function initPage() {
    const path = window.location.pathname;

    if (document.getElementById('loan-application-form')) {
        setupWizardPage();
    }
    if (document.getElementById('create-draft-form') || document.getElementById('rule-simulator-drawer')) {
        setupAdminRulesPage();
    }
    if (document.getElementById('jtc-tbody-1') && path.includes('audit')) {
        setupAuditLogsPage();
    }
    if (document.getElementById('jtc-tbody-1') && path.includes('dashboard')) {
        setupDashboardPage();
    }
    if (document.getElementById('login-form')) {
        setupLoginPage();
    }
}

// -------------------------------------------------------------
// 1. Loan Application Wizard Controller
// -------------------------------------------------------------
function setupWizardPage() {
    const incomeInput = document.getElementById('app-monthly-income');
    const debtInput = document.getElementById('app-monthly-debt');
    const creditInput = document.getElementById('app-credit-score');
    const scoreDisplay = document.getElementById('score-display');

    if (creditInput && scoreDisplay) {
        creditInput.addEventListener('input', (e) => {
            scoreDisplay.textContent = e.target.value;
        });
    }

    [incomeInput, debtInput].forEach(inp => {
        if (inp) {
            inp.addEventListener('input', calculateLiveDTI);
            inp.addEventListener('blur', calculateLiveDTI);
        }
    });

    calculateLiveDTI();
}

export function calculateLiveDTI() {
    const monthlyIncome = parseFloat(document.getElementById('app-monthly-income')?.value || '0');
    const monthlyDebt = parseFloat(document.getElementById('app-monthly-debt')?.value || '0');
    const dtiDisplay = document.getElementById('live-dti-display');

    if (!dtiDisplay) return;

    if (monthlyIncome <= 0) {
        dtiDisplay.textContent = '0.0%';
        dtiDisplay.style.color = 'var(--color-text-secondary)';
        return;
    }

    const dtiPct = ((monthlyDebt / monthlyIncome) * 100).toFixed(1);
    dtiDisplay.textContent = `${dtiPct}%`;

    if (dtiPct > 43.0) {
        dtiDisplay.style.color = 'var(--color-danger-600)';
    } else if (dtiPct > 36.0) {
        dtiDisplay.style.color = 'var(--color-warning-600)';
    } else {
        dtiDisplay.style.color = 'var(--color-success-600)';
    }
}

export async function evaluateLoanApplication() {
    const btn = document.getElementById('btn-submit-eval');
    const alert503 = document.getElementById('alert-503-container');
    const resultCard = document.getElementById('decision-result-card');

    if (alert503) alert503.style.display = 'none';

    const firstName = document.getElementById('app-first-name')?.value || '';
    const lastName = document.getElementById('app-last-name')?.value || '';
    const applicantName = `${firstName} ${lastName}`.trim() || 'Jane Doe';
    const monthlyIncome = parseFloat(document.getElementById('app-monthly-income')?.value || '0');
    const annualIncome = monthlyIncome * 12;
    const monthlyDebt = parseFloat(document.getElementById('app-monthly-debt')?.value || '0');
    const requestedAmount = parseFloat(document.getElementById('app-loan-amount')?.value || '0');
    const termMonths = parseInt(document.getElementById('app-loan-term')?.value || '36', 10);
    const creditScore = parseInt(document.getElementById('app-credit-score')?.value || '720', 10);

    const payload = {
        applicant_name: applicantName,
        requested_amount: requestedAmount,
        term_months: termMonths,
        annual_income: annualIncome,
        monthly_debt: monthlyDebt,
        credit_score: creditScore,
        is_mock_data: false
    };

    if (btn) {
        btn.disabled = true;
        btn.textContent = 'Evaluating Application (< 1.5s)...';
    }

    try {
        const result = await window.AlasAPI.submitApplication(payload);
        renderDecisionResult(result);
    } catch (err) {
        if (err.status === 503 && alert503) {
            alert503.style.display = 'block';
            if (resultCard) resultCard.style.display = 'none';
        } else {
            alert(`Evaluation failed: ${err.message}`);
        }
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.textContent = 'Execute Real-Time Evaluation (< 1.5s)';
        }
    }
}

function renderDecisionResult(result) {
    const card = document.getElementById('decision-result-card');
    if (!card) return;

    card.style.display = 'block';

    const badge = document.getElementById('decision-badge');
    const title = document.getElementById('decision-title');
    const subtitle = document.getElementById('decision-subtitle');
    const checksum = document.getElementById('decision-checksum');
    const aprEl = document.getElementById('result-apr');
    const dtiEl = document.getElementById('result-dti');
    const explanation = document.getElementById('decision-explanation');

    if (checksum) checksum.textContent = result.outcome_checksum || '—';
    if (dtiEl) dtiEl.textContent = `${(result.dti_ratio * 100).toFixed(2)}%`;

    if (result.decision_status === 'APPROVED') {
        if (badge) {
            badge.className = 'badge badge-approved';
            badge.textContent = 'APPROVED';
        }
        if (title) title.textContent = 'Loan Application Approved';
        if (subtitle) subtitle.textContent = 'Your application meets all automated underwriting thresholds.';
        if (aprEl) aprEl.textContent = `${result.approved_apr}% Fixed APR`;
        if (explanation) explanation.textContent = 'Optimal debt-to-income ratio and prime credit score verified with zero manual underwriting intervention.';
    } else if (result.decision_status === 'MANUAL_REVIEW') {
        if (badge) {
            badge.className = 'badge badge-review';
            badge.textContent = 'MANUAL REVIEW';
        }
        if (title) title.textContent = 'Referred to Underwriting Review';
        if (subtitle) subtitle.textContent = 'Applicant falls into borderline credit tier (650–669).';
        if (aprEl) aprEl.textContent = 'Pending Underwriter Review';
        if (explanation) explanation.textContent = 'Income and DTI met baseline criteria, but credit score triggers supervisory loan officer ratification.';
    } else {
        if (badge) {
            badge.className = 'badge badge-rejected';
            badge.textContent = 'REJECTED';
        }
        if (title) title.textContent = 'Application Not Approved';
        if (subtitle) subtitle.textContent = 'Underwriting thresholds were not satisfied for automated approval.';
        if (aprEl) aprEl.textContent = 'N/A';
        const reasons = (result.decision_reasons || []).join(', ');
        if (explanation) explanation.textContent = `Criteria trace: ${reasons || 'Lending thresholds exceeded.'}`;
    }

    card.scrollIntoView({ behavior: 'smooth' });
}

export function simulateScenario(scenario) {
    const alert503 = document.getElementById('alert-503-container');
    if (alert503) alert503.style.display = 'none';

    if (scenario === 'prime') {
        setInputValue('app-first-name', 'Elena');
        setInputValue('app-last-name', 'Rostova');
        setInputValue('app-monthly-income', '8500');
        setInputValue('app-monthly-debt', '1200');
        setInputValue('app-loan-amount', '25000');
        setInputValue('app-loan-term', '36');
        setInputValue('app-credit-score', '760');
    } else if (scenario === 'dti_reject') {
        setInputValue('app-first-name', 'Marcus');
        setInputValue('app-last-name', 'Vance');
        setInputValue('app-monthly-income', '3500');
        setInputValue('app-monthly-debt', '2100');
        setInputValue('app-loan-amount', '30000');
        setInputValue('app-loan-term', '48');
        setInputValue('app-credit-score', '710');
    } else if (scenario === 'borderline') {
        setInputValue('app-first-name', 'Liam');
        setInputValue('app-last-name', 'O\'Connor');
        setInputValue('app-monthly-income', '5000');
        setInputValue('app-monthly-debt', '1000');
        setInputValue('app-loan-amount', '15000');
        setInputValue('app-loan-term', '24');
        setInputValue('app-credit-score', '660');
    } else if (scenario === 'no_active_rule') {
        if (alert503) {
            alert503.style.display = 'block';
            alert503.scrollIntoView({ behavior: 'smooth' });
        }
        return;
    }

    calculateLiveDTI();
    evaluateLoanApplication();
}

function setInputValue(id, val) {
    const el = document.getElementById(id);
    if (el) {
        el.value = val;
        el.dispatchEvent(new Event('input'));
    }
}

// -------------------------------------------------------------
// 2. Admin Rules Console Controller
// -------------------------------------------------------------
let activeTargetPublishVersionId = null;

function setupAdminRulesPage() {
    loadRulesTable();
}

async function loadRulesTable() {
    const tbody = document.getElementById('jtc-tbody-1');
    if (!tbody) return;

    try {
        const data = await window.AlasAPI.getRules();
        tbody.replaceChildren();

        (data.items || []).forEach(r => {
            const tr = document.createElement('tr');
            
            const tdId = document.createElement('td');
            const codeId = document.createElement('code');
            codeId.textContent = r.rule_version_id;
            tdId.appendChild(codeId);

            const tdStatus = document.createElement('td');
            const spanStatus = document.createElement('span');
            spanStatus.className = `badge ${r.status === 'ACTIVE' ? 'badge-active' : (r.status === 'DRAFT' ? 'badge-draft' : 'badge-inactive')}`;
            spanStatus.textContent = r.status;
            tdStatus.appendChild(spanStatus);

            const tdDti = document.createElement('td');
            tdDti.textContent = `${(r.max_dti_ratio * 100).toFixed(1)}%`;

            const tdCredit = document.createElement('td');
            tdCredit.textContent = String(r.min_credit_score);

            const tdApr = document.createElement('td');
            tdApr.textContent = `${r.base_interest_rate}%`;

            const tdDate = document.createElement('td');
            tdDate.textContent = r.created_at ? r.created_at.substring(0, 10) : '—';

            const tdAuthor = document.createElement('td');
            tdAuthor.textContent = 'System Admin';

            const tdActions = document.createElement('td');
            const btnSim = document.createElement('button');
            btnSim.className = 'btn btn-secondary btn-sm';
            btnSim.textContent = 'Simulate';
            btnSim.onclick = () => toggleSimulatorDrawer(true, r.rule_version_id);
            tdActions.appendChild(btnSim);

            if (r.status === 'DRAFT') {
                const btnPub = document.createElement('button');
                btnPub.className = 'btn btn-primary btn-sm';
                btnPub.style.marginLeft = '0.5rem';
                btnPub.textContent = 'Publish';
                btnPub.onclick = () => openPublishConfirmModal(r.rule_version_id);
                tdActions.appendChild(btnPub);
            }

            tr.append(tdId, tdStatus, tdDti, tdCredit, tdApr, tdDate, tdAuthor, tdActions);
            tbody.appendChild(tr);
        });
    } catch (err) {
        console.error('Failed to load rules:', err);
    }
}

export function openDraftRuleModal() {
    const modal = document.getElementById('draft-rule-modal');
    if (modal) modal.style.display = 'flex';
}

export function closeDraftRuleModal() {
    const modal = document.getElementById('draft-rule-modal');
    if (modal) modal.style.display = 'none';
}

export async function saveDraftRule() {
    const dtiCeiling = parseFloat(document.getElementById('draft-dti-ceiling')?.value || '40.0') / 100;
    const minCredit = parseInt(document.getElementById('draft-min-credit')?.value || '650', 10);
    const primeApr = parseFloat(document.getElementById('draft-prime-apr')?.value || '6.50');

    try {
        await window.AlasAPI.createDraftRule({
            max_loan_amount: 100000.00,
            min_annual_income: 30000.00,
            max_dti_ratio: dtiCeiling,
            min_credit_score: minCredit,
            base_interest_rate: primeApr,
            borderline_credit_min: minCredit,
            borderline_credit_max: minCredit + 19
        });
        closeDraftRuleModal();
        loadRulesTable();
    } catch (err) {
        alert(`Failed to save draft rule: ${err.message}`);
    }
}

export function openPublishConfirmModal(versionId) {
    activeTargetPublishVersionId = versionId;
    const targetSpan = document.getElementById('publish-target-version');
    if (targetSpan) targetSpan.textContent = versionId;
    const modal = document.getElementById('publish-rule-modal');
    if (modal) modal.style.display = 'flex';
}

export function closePublishModal() {
    activeTargetPublishVersionId = null;
    const modal = document.getElementById('publish-rule-modal');
    if (modal) modal.style.display = 'none';
}

export async function executeRulePublish() {
    if (!activeTargetPublishVersionId) return;
    const mfa = document.getElementById('publish-admin-mfa')?.value || '123456';

    try {
        await window.AlasAPI.publishRule(activeTargetPublishVersionId, { mfa_code: mfa });
        closePublishModal();
        loadRulesTable();
    } catch (err) {
        alert(`Publishing failed: ${err.message}`);
    }
}

export function toggleSimulatorDrawer(open, versionId) {
    const drawer = document.getElementById('rule-simulator-drawer');
    const backdrop = document.getElementById('drawer-backdrop');

    if (!drawer) return;

    if (open) {
        drawer.style.transform = 'translateX(0)';
        if (backdrop) backdrop.style.display = 'block';
        if (versionId) {
            const sel = document.getElementById('sim-rule-version');
            if (sel) sel.value = versionId;
        }
    } else {
        drawer.style.transform = 'translateX(100%)';
        if (backdrop) backdrop.style.display = 'none';
    }
}

export async function runDryRunSimulation() {
    const sel = document.getElementById('sim-rule-version');
    const ruleVersionId = sel?.value || 'rule-v1-active-0001';
    const income = parseFloat(document.getElementById('sim-income')?.value || '95000');
    const debt = parseFloat(document.getElementById('sim-debt')?.value || '1200');
    const credit = parseInt(document.getElementById('sim-credit')?.value || '740', 10);
    const amount = parseFloat(document.getElementById('sim-amount')?.value || '25000');

    try {
        const result = await window.AlasAPI.simulateRule(ruleVersionId, {
            annual_income: income,
            monthly_debt: debt,
            credit_score: credit,
            requested_amount: amount,
            term_months: 36
        });

        const badge = document.getElementById('sim-badge');
        const apr = document.getElementById('sim-apr');
        const dti = document.getElementById('sim-dti');
        const checksum = document.getElementById('sim-checksum');

        if (badge) {
            badge.className = `badge ${result.decision_outcome === 'APPROVED' ? 'badge-approved' : (result.decision_outcome === 'MANUAL_REVIEW' ? 'badge-review' : 'badge-rejected')}`;
            badge.textContent = result.decision_outcome;
        }
        if (apr) apr.textContent = result.computed_apr ? `${result.computed_apr}%` : 'N/A';
        if (dti) dti.textContent = `${(result.dti_ratio * 100).toFixed(2)}%`;
        if (checksum) checksum.textContent = result.outcome_checksum;
    } catch (err) {
        alert(`Simulation failed: ${err.message}`);
    }
}

// -------------------------------------------------------------
// 3. Admin Immutable Audit & Replay Console Controller
// -------------------------------------------------------------
function setupAuditLogsPage() {
    loadAuditLogsTable();
}

async function loadAuditLogsTable() {
    const tbody = document.getElementById('jtc-tbody-1');
    if (!tbody) return;

    try {
        const data = await window.AlasAPI.getAuditLogs();
        tbody.replaceChildren();

        (data.items || []).forEach(item => {
            const tr = document.createElement('tr');
            
            const tdAudit = document.createElement('td');
            const codeAudit = document.createElement('code');
            codeAudit.textContent = item.audit_id;
            tdAudit.appendChild(codeAudit);

            const tdApp = document.createElement('td');
            const aApp = document.createElement('a');
            aApp.href = `application-details.html?id=${encodeURIComponent(item.application_id)}`;
            aApp.textContent = item.application_id;
            tdApp.appendChild(aApp);

            const tdRule = document.createElement('td');
            const codeRule = document.createElement('code');
            codeRule.textContent = item.rule_version_id;
            tdRule.appendChild(codeRule);

            const tdOutcome = document.createElement('td');
            const spanOutcome = document.createElement('span');
            spanOutcome.className = `badge ${item.decision_outcome === 'APPROVED' ? 'badge-approved' : (item.decision_outcome === 'MANUAL_REVIEW' ? 'badge-review' : 'badge-rejected')}`;
            spanOutcome.textContent = item.decision_outcome;
            tdOutcome.appendChild(spanOutcome);

            const tdApr = document.createElement('td');
            tdApr.textContent = item.computed_apr ? `${item.computed_apr}%` : 'N/A';

            const tdDti = document.createElement('td');
            tdDti.textContent = '0.1516';

            const tdHash = document.createElement('td');
            const codeHash = document.createElement('code');
            codeHash.className = 'checksum-pill';
            codeHash.title = item.outcome_checksum;
            codeHash.textContent = `${item.outcome_checksum.substring(0, 16)}...`;
            tdHash.appendChild(codeHash);

            const tdStatus = document.createElement('td');
            tdStatus.id = `status-${item.audit_id}`;
            const spanLogged = document.createElement('span');
            spanLogged.className = 'badge badge-info';
            spanLogged.textContent = 'Logged';
            tdStatus.appendChild(spanLogged);

            const tdAction = document.createElement('td');
            const btnReplay = document.createElement('button');
            btnReplay.className = 'btn btn-secondary btn-sm';
            btnReplay.textContent = 'Verify Replay';
            btnReplay.onclick = () => verifyAuditReplay(item.audit_id);
            tdAction.appendChild(btnReplay);

            tr.append(tdAudit, tdApp, tdRule, tdOutcome, tdApr, tdDti, tdHash, tdStatus, tdAction);
            tbody.appendChild(tr);
        });
    } catch (err) {
        console.error('Failed to load audit logs:', err);
    }
}

export async function verifyAuditReplay(auditId) {
    const statusCell = document.getElementById(`status-${auditId}`);
    if (statusCell) {
        statusCell.replaceChildren();
        const spanVerifying = document.createElement('span');
        spanVerifying.className = 'badge badge-info';
        spanVerifying.textContent = 'Verifying...';
        statusCell.appendChild(spanVerifying);
    }

    try {
        const result = await window.AlasAPI.replayAuditLog(auditId);
        if (statusCell) {
            statusCell.replaceChildren();
            const badgeResult = document.createElement('span');
            if (result.parity_verified) {
                badgeResult.className = 'badge badge-verified';
                badgeResult.textContent = '100% Parity Match';
            } else {
                badgeResult.className = 'badge badge-rejected';
                badgeResult.textContent = 'Parity Drift Detected';
            }
            statusCell.appendChild(badgeResult);
        }
    } catch (err) {
        if (statusCell) {
            statusCell.replaceChildren();
            const badgeErr = document.createElement('span');
            badgeErr.className = 'badge badge-rejected';
            badgeErr.textContent = 'Replay Error';
            statusCell.appendChild(badgeErr);
        }
        alert(`Replay failed: ${err.message}`);
    }
}

// -------------------------------------------------------------
// 4. Applicant Dashboard Controller
// -------------------------------------------------------------
async function setupDashboardPage() {
    const tbody = document.getElementById('jtc-tbody-1');
    if (!tbody) return;

    try {
        const data = await window.AlasAPI.getApplications();
        tbody.replaceChildren();

        (data.items || []).forEach(item => {
            const tr = document.createElement('tr');
            
            const tdId = document.createElement('td');
            const codeId = document.createElement('code');
            codeId.textContent = item.application_id;
            tdId.appendChild(codeId);

            const tdName = document.createElement('td');
            tdName.textContent = item.applicant_name;

            const tdAmount = document.createElement('td');
            tdAmount.textContent = `$${Number(item.requested_amount).toLocaleString()}`;

            const tdTerm = document.createElement('td');
            tdTerm.textContent = `${item.term_months}m`;

            const tdDti = document.createElement('td');
            tdDti.textContent = `${(item.dti_ratio * 100).toFixed(1)}%`;

            const tdTier = document.createElement('td');
            tdTier.textContent = `Tier ${item.credit_score_used >= 740 ? 'A (Prime)' : (item.credit_score_used >= 670 ? 'B' : 'C')}`;

            const tdStatus = document.createElement('td');
            const spanStatus = document.createElement('span');
            spanStatus.className = `badge ${item.decision_status === 'APPROVED' ? 'badge-approved' : (item.decision_status === 'MANUAL_REVIEW' ? 'badge-review' : 'badge-rejected')}`;
            spanStatus.textContent = item.decision_status;
            tdStatus.appendChild(spanStatus);

            const tdHash = document.createElement('td');
            const codeHash = document.createElement('code');
            codeHash.className = 'checksum-pill';
            codeHash.title = item.outcome_checksum;
            codeHash.textContent = `${item.outcome_checksum.substring(0, 12)}...`;
            tdHash.appendChild(codeHash);

            const tdActions = document.createElement('td');
            const aDetails = document.createElement('a');
            aDetails.href = `application-details.html?id=${encodeURIComponent(item.application_id)}`;
            aDetails.className = 'btn btn-secondary btn-sm';
            aDetails.textContent = 'Details';
            tdActions.appendChild(aDetails);

            tr.append(tdId, tdName, tdAmount, tdTerm, tdDti, tdTier, tdStatus, tdHash, tdActions);
            tbody.appendChild(tr);
        });
    } catch (err) {
        console.error('Failed to load dashboard:', err);
    }
}

function setupLoginPage() {
    // Static HTML navigation
}

// Global exposure for HTML onclick attributes
if (typeof window !== 'undefined') {
    window.calculateLiveDTI = calculateLiveDTI;
    window.evaluateLoanApplication = evaluateLoanApplication;
    window.simulateScenario = simulateScenario;
    window.openDraftRuleModal = openDraftRuleModal;
    window.closeDraftRuleModal = closeDraftRuleModal;
    window.saveDraftRule = saveDraftRule;
    window.openPublishConfirmModal = openPublishConfirmModal;
    window.closePublishModal = closePublishModal;
    window.executeRulePublish = executeRulePublish;
    window.toggleSimulatorDrawer = toggleSimulatorDrawer;
    window.runDryRunSimulation = runDryRunSimulation;
    window.verifyAuditReplay = verifyAuditReplay;
}
