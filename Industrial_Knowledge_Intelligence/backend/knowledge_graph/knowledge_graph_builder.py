import os
import json
import logging
import csv

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("knowledge_graph_builder")

# Neo4j Imports
try:
    from neo4j import GraphDatabase
    NEO4J_AVAILABLE = True
except ImportError:
    NEO4J_AVAILABLE = False
    logger.warning("Neo4j driver is not installed. Knowledge Graph builder will fall back to JSON local database.")

# JSON Graph database path as a local fallback
JSON_GRAPH_PATH = os.path.join(os.path.dirname(__file__), "../../database/graph_db.json")

class KnowledgeGraphBuilder:
    def __init__(self):
        self.uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        self.user = os.getenv("NEO4J_USER", "neo4j")
        self.password = os.getenv("NEO4J_PASSWORD", "password")
        self.driver = None
        self.use_mock = True

        if NEO4J_AVAILABLE:
            try:
                # Test connection
                self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
                # Verify connection
                self.driver.verify_connectivity()
                self.use_mock = False
                logger.info("Connected to Neo4j database successfully.")
            except Exception as e:
                logger.error(f"Failed to connect to Neo4j. Using local JSON Graph database instead. Error: {str(e)}")
                self.use_mock = True
        else:
            self.use_mock = True

        if self.use_mock:
            self._init_mock_db()

    def _init_mock_db(self):
        """Initializes mock graph DB file if not exists."""
        os.makedirs(os.path.dirname(JSON_GRAPH_PATH), exist_ok=True)
        if not os.path.exists(JSON_GRAPH_PATH):
            initial_data = {"nodes": [], "links": []}
            with open(JSON_GRAPH_PATH, "w") as f:
                json.dump(initial_data, f, indent=4)
            logger.info("Initialized mock graph DB at " + JSON_GRAPH_PATH)

    def close(self):
        if self.driver:
            self.driver.close()

    def clear_graph(self):
        """Wipes the database."""
        if not self.use_mock:
            try:
                with self.driver.session() as session:
                    session.run("MATCH (n) DETACH DELETE n")
                logger.info("Cleared Neo4j graph database.")
            except Exception as e:
                logger.error(f"Error clearing Neo4j: {str(e)}")
        else:
            with open(JSON_GRAPH_PATH, "w") as f:
                json.dump({"nodes": [], "links": []}, f, indent=4)
            logger.info("Cleared mock graph database.")

    def add_equipment(self, id, name, type, location, criticality):
        if not self.use_mock:
            try:
                with self.driver.session() as session:
                    session.run(
                        """
                        MERGE (e:Equipment {id: $id})
                        SET e.name = $name, e.type = $type, e.location = $location, e.criticality = $criticality
                        """,
                        id=id, name=name, type=type, location=location, criticality=criticality
                    )
            except Exception as e:
                logger.error(f"Neo4j add_equipment failed: {str(e)}")
        else:
            self._add_mock_node(id, "Equipment", {"name": name, "type": type, "location": location, "criticality": criticality})

    def add_maintenance_log(self, eq_id, log_id, date, m_type, desc, cost, performer):
        if not self.use_mock:
            try:
                with self.driver.session() as session:
                    session.run(
                        """
                        MERGE (m:MaintenanceLog {id: $log_id})
                        SET m.date = $date, m.type = $m_type, m.description = $desc, m.cost = $cost, m.performed_by = $performer
                        WITH m
                        MATCH (e:Equipment {id: $eq_id})
                        MERGE (e)-[:HAS_MAINTENANCE_LOG]->(m)
                        MERGE (o:Operator {name: $performer})
                        MERGE (m)-[:MAINTAINED_BY]->(o)
                        """,
                        eq_id=eq_id, log_id=str(log_id), date=date, m_type=m_type, desc=desc, cost=cost, performer=performer
                    )
            except Exception as e:
                logger.error(f"Neo4j add_maintenance_log failed: {str(e)}")
        else:
            log_node_id = f"Log-{log_id}"
            operator_node_id = f"Op-{performer.replace(' ', '_')}"
            self._add_mock_node(log_node_id, "MaintenanceLog", {"date": date, "type": m_type, "description": desc, "cost": cost, "performed_by": performer})
            self._add_mock_node(operator_node_id, "Operator", {"name": performer})
            self._add_mock_link(eq_id, log_node_id, "HAS_MAINTENANCE_LOG")
            self._add_mock_link(log_node_id, operator_node_id, "MAINTAINED_BY")

    def add_incident(self, eq_id, inc_id, date, inc_type, severity, desc, root_cause):
        if not self.use_mock:
            try:
                with self.driver.session() as session:
                    session.run(
                        """
                        MERGE (i:Incident {id: $inc_id})
                        SET i.date = $date, i.type = $inc_type, i.severity = $severity, i.description = $desc, i.root_cause = $root_cause
                        WITH i
                        MATCH (e:Equipment {id: $eq_id})
                        MERGE (e)-[:EXPERIENCED_INCIDENT]->(i)
                        """,
                        eq_id=eq_id, inc_id=str(inc_id), date=date, inc_type=inc_type, severity=severity, desc=desc, root_cause=root_cause
                    )
            except Exception as e:
                logger.error(f"Neo4j add_incident failed: {str(e)}")
        else:
            inc_node_id = f"Inc-{inc_id}"
            self._add_mock_node(inc_node_id, "Incident", {"date": date, "type": inc_type, "severity": severity, "description": desc, "root_cause": root_cause})
            self._add_mock_link(eq_id, inc_node_id, "EXPERIENCED_INCIDENT")

    def add_compliance_link(self, eq_id, standard_id, title, type):
        if not self.use_mock:
            try:
                with self.driver.session() as session:
                    session.run(
                        """
                        MERGE (c:ComplianceStandard {id: $standard_id})
                        SET c.title = $title, c.type = $type
                        WITH c
                        MATCH (e:Equipment {id: $eq_id})
                        MERGE (e)-[:REQUIRES_COMPLIANCE]->(c)
                        """,
                        eq_id=eq_id, standard_id=standard_id, title=title, type=type
                    )
            except Exception as e:
                logger.error(f"Neo4j add_compliance_link failed: {str(e)}")
        else:
            self._add_mock_node(standard_id, "ComplianceStandard", {"title": title, "type": type})
            self._add_mock_link(eq_id, standard_id, "REQUIRES_COMPLIANCE")

    def _add_mock_node(self, node_id, label, properties):
        """Helper to add node to mock database."""
        try:
            with open(JSON_GRAPH_PATH, "r") as f:
                data = json.load(f)
            
            # Check if node already exists, if so update it
            exists = False
            for node in data["nodes"]:
                if node["id"] == node_id:
                    node["properties"].update(properties)
                    node["label"] = label
                    exists = True
                    break
            
            if not exists:
                data["nodes"].append({"id": node_id, "label": label, "properties": properties})
                
            with open(JSON_GRAPH_PATH, "w") as f:
                json.dump(data, f, indent=4)
        except Exception as e:
            logger.error(f"Error adding mock node: {str(e)}")

    def _add_mock_link(self, source, target, rel_type):
        """Helper to add relationship link to mock database."""
        try:
            with open(JSON_GRAPH_PATH, "r") as f:
                data = json.load(f)
                
            # Verify source and target exist
            node_ids = {n["id"] for n in data["nodes"]}
            if source not in node_ids or target not in node_ids:
                logger.warning(f"Source {source} or Target {target} node missing in mock DB.")
                
            # Add link if it doesn't exist
            link_exists = False
            for link in data["links"]:
                if link["source"] == source and link["target"] == target and link["type"] == rel_type:
                    link_exists = True
                    break
            
            if not link_exists:
                data["links"].append({"source": source, "target": target, "type": rel_type})
                
            with open(JSON_GRAPH_PATH, "w") as f:
                json.dump(data, f, indent=4)
        except Exception as e:
            logger.error(f"Error adding mock link: {str(e)}")

    def build_graph_from_csvs(self):
        """Populates the database from the generated dataset CSV files."""
        self.clear_graph()
        
        # Load Equipment
        eq_file = os.path.join(os.path.dirname(__file__), "../../datasets/equipment_master.csv")
        if os.path.exists(eq_file):
            with open(eq_file, "r") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    self.add_equipment(
                        row["equipment_id"], row["name"], row["type"], row["location"], row["criticality"]
                    )
                    # Create some default compliance standard links based on equipment types
                    if row["type"] in ["Pump", "Motor"]:
                        self.add_compliance_link(row["equipment_id"], "OISD-117", "Standard on Fire Protection", "OISD")
                    elif row["type"] == "Boiler":
                        self.add_compliance_link(row["equipment_id"], "Factory-Act-Sec-31", "Pressure Plant Safety Requirements", "Factory Act")
                    elif row["type"] == "Valve":
                        self.add_compliance_link(row["equipment_id"], "PESO-Rules-2002", "Gas Cylinder Rules & Storage Guidelines", "PESO")
            logger.info("Loaded equipment master to graph.")

        # Load Maintenance Logs
        maint_file = os.path.join(os.path.dirname(__file__), "../../datasets/maintenance_logs.csv")
        if os.path.exists(maint_file):
            with open(maint_file, "r") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    self.add_maintenance_log(
                        row["equipment_id"], row["log_id"], row["maintenance_date"],
                        row["maintenance_type"], row["description"], float(row["cost"]), row["performed_by"]
                    )
            logger.info("Loaded maintenance logs to graph.")

        # Load Incidents
        incident_file = os.path.join(os.path.dirname(__file__), "../../datasets/incidents.csv")
        if os.path.exists(incident_file):
            with open(incident_file, "r") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    self.add_incident(
                        row["equipment_id"], row["incident_id"], row["incident_date"],
                        row["incident_type"], row["severity"], row["description"], row["root_cause"]
                    )
            logger.info("Loaded incident logs to graph.")

if __name__ == "__main__":
    builder = KnowledgeGraphBuilder()
    builder.build_graph_from_csvs()
    builder.close()
