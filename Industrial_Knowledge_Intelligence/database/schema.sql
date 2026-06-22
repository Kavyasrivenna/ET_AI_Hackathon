-- PostgreSQL Database Schema for Industrial Knowledge Intelligence

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Users Table
CREATE TABLE IF NOT EXISTS users (
    user_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'operator', -- operator, engineer, inspector, admin
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Documents Ingestion Table
CREATE TABLE IF NOT EXISTS documents (
    document_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    filename VARCHAR(255) NOT NULL,
    file_type VARCHAR(10) NOT NULL, -- PDF, DOCX, CSV, XLSX, PNG, JPG
    file_path VARCHAR(512) NOT NULL,
    file_size INT NOT NULL,
    uploaded_by UUID REFERENCES users(user_id) ON DELETE SET NULL,
    uploaded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20) NOT NULL DEFAULT 'pending', -- pending, processing, completed, failed
    extracted_text TEXT,
    metadata JSONB
);

-- Equipment Master Table
CREATE TABLE IF NOT EXISTS equipment (
    equipment_id VARCHAR(50) PRIMARY KEY, -- e.g., P-101, M-205
    name VARCHAR(100) NOT NULL,
    type VARCHAR(50) NOT NULL, -- Pump, Motor, Compressor, Valve, Boiler, etc.
    model VARCHAR(100),
    manufacturer VARCHAR(100),
    installation_date DATE,
    location VARCHAR(100) NOT NULL,
    criticality VARCHAR(20) NOT NULL DEFAULT 'medium', -- low, medium, high, critical
    max_temperature_c NUMERIC(6, 2),
    operating_pressure_bar NUMERIC(6, 2),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Maintenance Logs Table
CREATE TABLE IF NOT EXISTS maintenance_logs (
    log_id SERIAL PRIMARY KEY,
    equipment_id VARCHAR(50) REFERENCES equipment(equipment_id) ON DELETE CASCADE,
    maintenance_date DATE NOT NULL,
    maintenance_type VARCHAR(50) NOT NULL, -- Corrective, Preventive, Predictive
    description TEXT NOT NULL,
    performed_by VARCHAR(100) NOT NULL,
    cost NUMERIC(10, 2),
    downtime_hours NUMERIC(5, 2) NOT NULL DEFAULT 0.0,
    outcome VARCHAR(50) NOT NULL, -- Successful, Failed, Incomplete
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Inspection Reports Table
CREATE TABLE IF NOT EXISTS inspection_reports (
    report_id SERIAL PRIMARY KEY,
    equipment_id VARCHAR(50) REFERENCES equipment(equipment_id) ON DELETE CASCADE,
    inspection_date DATE NOT NULL,
    inspector VARCHAR(100) NOT NULL,
    parameters_checked JSONB NOT NULL, -- e.g., {"temperature": 75, "pressure": 12, "vibration": 2.4}
    status VARCHAR(20) NOT NULL, -- Pass, Fail, Warning
    findings TEXT,
    actions_required TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Incidents and Near-Misses Table
CREATE TABLE IF NOT EXISTS incidents (
    incident_id SERIAL PRIMARY KEY,
    incident_date DATE NOT NULL,
    equipment_id VARCHAR(50) REFERENCES equipment(equipment_id) ON DELETE CASCADE,
    incident_type VARCHAR(50) NOT NULL, -- Near Miss, Minor Incident, Major Accident, Regulatory Breach
    severity VARCHAR(20) NOT NULL, -- Low, Medium, High, Critical
    description TEXT NOT NULL,
    root_cause TEXT,
    action_taken TEXT,
    reported_by VARCHAR(100) NOT NULL,
    regulatory_notified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Compliance Records Table
CREATE TABLE IF NOT EXISTS compliance_records (
    record_id SERIAL PRIMARY KEY,
    title VARCHAR(100) NOT NULL,
    regulation_type VARCHAR(50) NOT NULL, -- Factory Act, OISD standards, PESO regulations
    reference_section VARCHAR(50),
    status VARCHAR(20) NOT NULL, -- Compliant, Non-Compliant, Under Review
    last_audit_date DATE,
    next_audit_date DATE,
    findings TEXT,
    actions_required TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Indices for performance
CREATE INDEX IF NOT EXISTS idx_maintenance_logs_equipment ON maintenance_logs(equipment_id);
CREATE INDEX IF NOT EXISTS idx_inspection_reports_equipment ON inspection_reports(equipment_id);
CREATE INDEX IF NOT EXISTS idx_incidents_equipment ON incidents(equipment_id);
CREATE INDEX IF NOT EXISTS idx_documents_status ON documents(status);
CREATE INDEX IF NOT EXISTS idx_compliance_records_status ON compliance_records(status);
