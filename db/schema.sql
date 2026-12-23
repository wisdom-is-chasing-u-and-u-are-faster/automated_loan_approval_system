-- SQL DDL Schema Definition (ALAS Platform)
-- 3NF Tables: users_directory, rule_versions, loan_applications, evaluation_audit_logs

CREATE TABLE IF NOT EXISTS users_directory (
    user_id TEXT PRIMARY KEY,
    oidc_sub TEXT UNIQUE NOT NULL,
    role TEXT NOT NULL,
    email_masked TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS rule_versions (
    rule_version_id TEXT PRIMARY KEY,
    version_number INTEGER NOT NULL,
    status TEXT NOT NULL,
    max_loan_amount NUMERIC(14, 2) NOT NULL DEFAULT 100000.00,
    min_annual_income NUMERIC(14, 2) NOT NULL DEFAULT 30000.00,
    max_dti_ratio NUMERIC(5, 4) NOT NULL DEFAULT 0.4000,
    min_credit_score INTEGER NOT NULL DEFAULT 650,
    base_interest_rate NUMERIC(6, 4) NOT NULL DEFAULT 6.5000,
    borderline_credit_min INTEGER NOT NULL DEFAULT 650,
    borderline_credit_max INTEGER NOT NULL DEFAULT 669,
    formula_config TEXT DEFAULT '{}',
    config_checksum TEXT NOT NULL,
    created_by TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS loan_applications (
    application_id TEXT PRIMARY KEY,
    applicant_name TEXT NOT NULL,
    applicant_user_id TEXT,
    requested_amount NUMERIC(14, 2) NOT NULL,
    term_months INTEGER NOT NULL,
    annual_income NUMERIC(14, 2) NOT NULL,
    monthly_debt NUMERIC(14, 2) NOT NULL,
    credit_score INTEGER NOT NULL,
    is_mock_data INTEGER DEFAULT 0,
    decision_status TEXT NOT NULL,
    approved_apr NUMERIC(6, 4),
    dti_ratio NUMERIC(6, 4) NOT NULL,
    credit_score_used INTEGER NOT NULL,
    rule_version_id TEXT NOT NULL,
    outcome_checksum TEXT NOT NULL,
    decision_reasons TEXT DEFAULT '[]',
    rule_trace TEXT DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (rule_version_id) REFERENCES rule_versions (rule_version_id)
);

CREATE TABLE IF NOT EXISTS evaluation_audit_logs (
    audit_id TEXT PRIMARY KEY,
    application_id TEXT NOT NULL,
    rule_version_id TEXT NOT NULL,
    input_snapshot TEXT NOT NULL,
    rule_trace TEXT NOT NULL,
    decision_outcome TEXT NOT NULL,
    computed_apr NUMERIC(6, 4),
    outcome_checksum TEXT NOT NULL,
    evaluated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (application_id) REFERENCES loan_applications (application_id),
    FOREIGN KEY (rule_version_id) REFERENCES rule_versions (rule_version_id)
);
