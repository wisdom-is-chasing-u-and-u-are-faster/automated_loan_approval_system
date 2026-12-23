-- Baseline Seeds for ALAS Platform
-- Users, Active Rule Version, Sample Application, and Audit Record

INSERT OR IGNORE INTO users_directory (user_id, oidc_sub, role, email_masked)
VALUES
('usr-applicant-01', 'oidc|applicant_01', 'loan_applicant', 'e****@example.com'),
('usr-admin-01', 'oidc|admin_01', 'loan_administrator', 'a****@alas-bank.internal');

INSERT OR IGNORE INTO rule_versions (
    rule_version_id, version_number, status, max_loan_amount, min_annual_income,
    max_dti_ratio, min_credit_score, base_interest_rate, borderline_credit_min,
    borderline_credit_max, formula_config, config_checksum, created_by
) VALUES (
    'rule-v1-active-0001', 1, 'ACTIVE', 100000.00, 30000.00,
    0.4000, 650, 6.5000, 650,
    669, '{"tier_adjustments": []}', 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'usr-admin-01'
);

INSERT OR IGNORE INTO loan_applications (
    application_id, applicant_name, applicant_user_id, requested_amount, term_months,
    annual_income, monthly_debt, credit_score, is_mock_data, decision_status,
    approved_apr, dti_ratio, credit_score_used, rule_version_id, outcome_checksum,
    decision_reasons, rule_trace
) VALUES (
    'APP-2025-0819', 'Elena Rostova', 'usr-applicant-01', 25000.00, 36,
    95000.00, 1200.00, 740, 0, 'APPROVED',
    6.5000, 0.1516, 740, 'rule-v1-active-0001', 'd8e03d50dfcfc079798b98272c803e58a170bba31281d3ee6512381ada8deb13',
    '["ELIGIBILITY_CRITERIA_MET"]', '{"dti_passed": true, "credit_score": 740}'
);

INSERT OR IGNORE INTO evaluation_audit_logs (
    audit_id, application_id, rule_version_id, input_snapshot, rule_trace,
    decision_outcome, computed_apr, outcome_checksum
) VALUES (
    'audit-0819-001', 'APP-2025-0819', 'rule-v1-active-0001',
    '{"applicant_name": "Elena Rostova", "requested_amount": "25000.00", "term_months": 36, "annual_income": "95000.00", "monthly_debt": "1200.00", "credit_score": 740}',
    '{"dti_passed": true, "credit_score": 740}',
    'APPROVED', 6.5000, 'd8e03d50dfcfc079798b98272c803e58a170bba31281d3ee6512381ada8deb13'
);
