-- SQL DDL Schema Definition (sqlite)
-- Automatic Loan Approval System Database Schema

CREATE TABLE IF NOT EXISTS applications (
    id TEXT PRIMARY KEY,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT,
    ssn TEXT,
    employer TEXT,
    annual_income REAL DEFAULT 0.0,
    monthly_debt REAL DEFAULT 0.0,
    requested_amount REAL DEFAULT 0.0,
    loan_term_months INTEGER DEFAULT 36,
    loan_purpose TEXT,
    status TEXT DEFAULT 'Under Review',
    risk_tier TEXT DEFAULT 'Tier B',
    credit_score INTEGER DEFAULT 700,
    dti_ratio REAL DEFAULT 0.0,
    decision TEXT DEFAULT 'Pending Review',
    monthly_payment REAL DEFAULT 0.0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS credit_bureau_scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    application_id TEXT NOT NULL,
    equifax_score INTEGER,
    experian_score INTEGER,
    transunion_score INTEGER,
    average_score INTEGER,
    open_credit_lines INTEGER DEFAULT 5,
    derogatory_marks INTEGER DEFAULT 0,
    inquiries_last_6m INTEGER DEFAULT 1,
    report_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (application_id) REFERENCES applications (id)
);

CREATE TABLE IF NOT EXISTS automated_rule_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    application_id TEXT NOT NULL,
    rule_name TEXT NOT NULL,
    rule_category TEXT NOT NULL,
    rule_result TEXT NOT NULL,
    details TEXT,
    evaluated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (application_id) REFERENCES applications (id)
);

CREATE TABLE IF NOT EXISTS verified_documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    application_id TEXT NOT NULL,
    document_type TEXT NOT NULL,
    filename TEXT NOT NULL,
    file_size_bytes INTEGER DEFAULT 0,
    verification_status TEXT DEFAULT 'Verified',
    ocr_extracted_data TEXT,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (application_id) REFERENCES applications (id)
);

CREATE TABLE IF NOT EXISTS audit_trail (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    application_id TEXT NOT NULL,
    action TEXT NOT NULL,
    actor TEXT NOT NULL,
    rationale TEXT,
    metadata_json TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (application_id) REFERENCES applications (id)
);

CREATE TABLE IF NOT EXISTS analytics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    metric_date TEXT DEFAULT CURRENT_DATE,
    total_applications INTEGER DEFAULT 0,
    auto_approval_rate_percent REAL DEFAULT 0.0,
    under_review_count INTEGER DEFAULT 0,
    average_sla_turnaround_hours REAL DEFAULT 0.0,
    risk_tier_distribution TEXT,
    hourly_throughput TEXT,
    status_counts TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
