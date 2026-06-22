// Neo4j Cypher Schema & Constraints for Industrial Knowledge Graph

// 1. Constraints (Ensure uniqueness of IDs)
CREATE CONSTRAINT equipment_id_unique IF NOT EXISTS FOR (e:Equipment) REQUIRE e.id IS UNIQUE;
CREATE CONSTRAINT log_id_unique IF NOT EXISTS FOR (m:MaintenanceLog) REQUIRE m.id IS UNIQUE;
CREATE CONSTRAINT report_id_unique IF NOT EXISTS FOR (i:InspectionReport) REQUIRE i.id IS UNIQUE;
CREATE CONSTRAINT incident_id_unique IF NOT EXISTS FOR (inc:Incident) REQUIRE inc.id IS UNIQUE;
CREATE CONSTRAINT operator_name_unique IF NOT EXISTS FOR (o:Operator) REQUIRE o.name IS UNIQUE;
CREATE CONSTRAINT standard_id_unique IF NOT EXISTS FOR (c:ComplianceStandard) REQUIRE c.id IS UNIQUE;

// 2. Node Types & Property Reference:
// - Equipment: {id: "P-101", name: "Centrifugal Pump", type: "Pump", location: "Unit-1", criticality: "High"}
// - MaintenanceLog: {id: 105, date: "2026-03-15", type: "Preventive", cost: 1200, downtime: 4.5}
// - InspectionReport: {id: 42, date: "2026-05-10", status: "Pass", inspector: "John Doe"}
// - Incident: {id: 8, date: "2026-04-12", severity: "High", type: "Near Miss"}
// - Operator: {name: "Alice Smith", role: "Maintenance Engineer"}
// - ComplianceStandard: {id: "OISD-117", title: "Fire Protection Facilities", type: "OISD"}

// 3. Relationships Examples:
// (:Equipment)-[:HAS_MAINTENANCE_LOG]->(:MaintenanceLog)
// (:Equipment)-[:EXPERIENCED_INCIDENT]->(:Incident)
// (:Equipment)-[:REQUIRES_COMPLIANCE]->(:ComplianceStandard)
// (:MaintenanceLog)-[:MAINTAINED_BY]->(:Operator)
// (:InspectionReport)-[:INSPECTED_BY]->(:Operator)
// (:Incident)-[:REPORTED_BY]->(:Operator)

// Sample Cypher to construct relations:
// MATCH (e:Equipment {id: $equipment_id}), (o:Operator {name: $operator_name})
// MERGE (e)-[:OPERATED_BY]->(o);
