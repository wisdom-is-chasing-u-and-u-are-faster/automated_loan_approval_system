-- SQL DML Seed Data (sqlite)
-- Initial Realistic Seed Dataset for Automatic Loan Approval System

INSERT OR IGNORE INTO applications (
    id, first_name, last_name, email, phone, ssn, employer,
    annual_income, monthly_debt, requested_amount, loan_term_months, loan_purpose,
    status, risk_tier, credit_score, dti_ratio, decision, monthly_payment, created_at, updated_at
) VALUES
  ('APP-2026-8841', 'Marcus', 'Sterling', 'm.sterling@apexglobal.com', '+1-555-0192', 'XXX-XX-4819', 'Apex Global Logistics', 185000.0, 3820.0, 450000.0, 60, 'Commercial Expansion', 'Under Review', 'Tier A', 785, 24.8, 'Referred to Desk', 9340.0, '2026-12-16 09:14:22', '2026-12-16 09:14:22'),
  ('APP-2026-8842', 'Sarah', 'Jenkins', 's.jenkins@innovatetech.io', '+1-555-0144', 'XXX-XX-3921', 'Innovate Tech Labs', 120000.0, 3120.0, 125000.0, 36, 'Working Capital', 'Auto-Approved', 'Tier A', 740, 31.2, 'Instant Auto-Approval', 3800.0, '2026-12-16 10:02:15', '2026-12-16 10:02:15'),
  ('APP-2026-8843', 'David', 'Rodriguez', 'david.r@sunbeltcold.com', '+1-555-0187', 'XXX-XX-8822', 'Sunbelt Cold Storage', 95000.0, 3050.0, 85000.0, 48, 'Equipment Lease', 'Pending Documents', 'Tier B', 680, 38.5, 'Conditional Referral', 2080.0, '2026-12-16 10:45:00', '2026-12-16 10:45:00'),
  ('APP-2026-8844', 'Elena', 'Rostova', 'elena@vanguardcapital.org', '+1-555-0133', 'XXX-XX-1194', 'Vanguard Advisory', 240000.0, 5600.0, 350000.0, 60, 'Real Estate Acquisition', 'Auto-Approved', 'Tier A', 760, 28.0, 'Instant Auto-Approval', 7260.0, '2026-12-16 11:15:30', '2026-12-16 11:15:30'),
  ('APP-2026-8845', 'Michael', 'Chang', 'mchang@pacificretail.com', '+1-555-0176', 'XXX-XX-7731', 'Pacific Retail Group', 78000.0, 2890.0, 210000.0, 36, 'Inventory Financing', 'Rejected', 'Tier C', 620, 44.5, 'Automated Rejection', 6680.0, '2026-12-16 11:38:10', '2026-12-16 11:38:10'),
  ('APP-2026-8846', 'Amanda', 'Wright', 'amanda.wright@frontier.net', '+1-555-0155', 'XXX-XX-6029', 'Frontier Hospitality', 52000.0, 2080.0, 65000.0, 24, 'Bridge Loan', 'Rejected', 'Tier D', 580, 48.0, 'Automated Rejection', 2980.0, '2026-12-16 12:05:44', '2026-12-16 12:05:44');

INSERT OR IGNORE INTO credit_bureau_scores (
    application_id, equifax_score, experian_score, transunion_score, average_score, open_credit_lines, derogatory_marks, inquiries_last_6m
) VALUES
  ('APP-2026-8841', 782, 785, 788, 785, 14, 0, 1),
  ('APP-2026-8842', 735, 740, 745, 740, 9, 0, 0),
  ('APP-2026-8843', 675, 680, 685, 680, 7, 0, 2),
  ('APP-2026-8844', 755, 760, 765, 760, 18, 0, 1),
  ('APP-2026-8845', 615, 620, 625, 620, 6, 2, 4),
  ('APP-2026-8846', 575, 580, 585, 580, 4, 3, 5);

INSERT OR IGNORE INTO automated_rule_logs (
    application_id, rule_name, rule_category, rule_result, details
) VALUES
  ('APP-2026-8841', 'Credit Score Minimum (>= 660)', 'Credit Risk', 'PASS', 'Experian score is 785 (exceeds 660 threshold)'),
  ('APP-2026-8841', 'Debt-to-Income Cap (<= 43%)', 'DTI Ratio', 'PASS', 'Calculated DTI is 24.8% (well within 43% cap)'),
  ('APP-2026-8841', 'OFAC & Regulatory Screening', 'Compliance', 'PASS', 'No sanctions or watchlist matches found'),
  ('APP-2026-8841', 'Large Loan Amount Threshold (> $250k)', 'Underwriting Desk', 'REVIEW', 'Requested amount $450k exceeds $250k auto-approval limit; routed for underwriter review'),
  ('APP-2026-8842', 'Credit Score Minimum (>= 660)', 'Credit Risk', 'PASS', 'Experian score is 740 (Tier A)'),
  ('APP-2026-8842', 'Debt-to-Income Cap (<= 43%)', 'DTI Ratio', 'PASS', 'DTI is 31.2%'),
  ('APP-2026-8842', 'Auto-Approval Eligibility', 'Rule Engine', 'PASS', 'All automated criteria satisfied; loan instantly auto-approved'),
  ('APP-2026-8845', 'Debt-to-Income Cap (<= 43%)', 'DTI Ratio', 'FAIL', 'DTI 44.5% exceeds statutory 43% underwriting limit');

INSERT OR IGNORE INTO verified_documents (
    application_id, document_type, filename, file_size_bytes, verification_status, ocr_extracted_data
) VALUES
  ('APP-2026-8841', 'Articles of Incorporation', 'apex_articles_of_inc.pdf', 2451000, 'Verified', '{"entity_name":"Apex Global Logistics Inc","incorporation_state":"DE","tax_id":"XX-XXX9102"}'),
  ('APP-2026-8841', 'Audited Financial Statements 2024-2025', 'sterling_audited_financials.pdf', 4812000, 'Verified', '{"gross_revenue":1850000,"ebitda":420000,"verified":true}'),
  ('APP-2026-8841', 'Commercial Lease Agreement', 'sterling_lease_warehouse.pdf', 1820000, 'Verified', '{"premises":"Industrial Logistics Hub Port 4","term_months":84,"active":true}'),
  ('APP-2026-8843', 'Equipment Quotation', 'refrigeration_unit_spec.pdf', 890000, 'Pending', '{"supplier":"Carrier Commercial","amount":85000}');

INSERT OR IGNORE INTO audit_trail (
    application_id, action, actor, rationale, metadata_json
) VALUES
  ('APP-2026-8841', 'Application Ingested', 'System', 'Borrower completed multi-step digital application wizard', '{"source":"borrower_portal","ip":"192.168.1.10"}'),
  ('APP-2026-8841', 'Credit Bureau Ingestion', 'System (Experian Gateway)', 'Tri-bureau credit score pulled: 785 average', '{"bureau":"Tri-Bureau","score":785}'),
  ('APP-2026-8841', 'Automated Rule Evaluation', 'Decision Engine (REQ-B-007)', 'Tier A classification; routed to Desk review due to $450k loan volume', '{"status":"Under Review","risk_tier":"Tier A"}'),
  ('APP-2026-8842', 'Instant Auto-Approval', 'Decision Engine (REQ-B-007)', 'All automated underwriting criteria met', '{"status":"Auto-Approved","risk_tier":"Tier A"}');

INSERT OR IGNORE INTO analytics (
    metric_date, total_applications, auto_approval_rate_percent, under_review_count,
    average_sla_turnaround_hours, risk_tier_distribution, hourly_throughput, status_counts
) VALUES
  (CURRENT_DATE, 128, 67.2, 24, 2.4,
   '{"Tier A":86,"Tier B":24,"Tier C":12,"Tier D":6}',
   '[{"hour":"08:00","count":12},{"hour":"10:00","count":28},{"hour":"12:00","count":34},{"hour":"14:00","count":29},{"hour":"16:00","count":25}]',
   '{"Auto-Approved":86,"Under Review":24,"Pending Documents":18,"Rejected":12}');
