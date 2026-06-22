import os
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("graph_queries")

# JSON Graph database path
JSON_GRAPH_PATH = os.path.join(os.path.dirname(__file__), "../../database/graph_db.json")

class GraphQueries:
    def __init__(self, builder=None):
        self.builder = builder
        # If builder is provided, share its driver and fallback state, else check environment
        if builder:
            self.driver = builder.driver
            self.use_mock = builder.use_mock
        else:
            from backend.knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
            builder_instance = KnowledgeGraphBuilder()
            self.driver = builder_instance.driver
            self.use_mock = builder_instance.use_mock
            
    def get_equipment_failure_history(self, eq_id: str):
        """Returns incidents connected to the specified equipment."""
        if not self.use_mock:
            try:
                with self.driver.session() as session:
                    result = session.run(
                        """
                        MATCH (e:Equipment {id: $eq_id})-[:EXPERIENCED_INCIDENT]->(i:Incident)
                        RETURN i.id AS id, i.date AS date, i.type AS type, i.severity AS severity, i.description AS description, i.root_cause AS root_cause
                        ORDER BY i.date DESC
                        """,
                        eq_id=eq_id
                    )
                    return [record.data() for record in result]
            except Exception as e:
                logger.error(f"Neo4j get_equipment_failure_history failed: {str(e)}")
                
        # Mock Fallback
        return self._mock_get_connected_nodes(eq_id, "EXPERIENCED_INCIDENT")

    def get_equipment_maintenance_logs(self, eq_id: str):
        """Returns maintenance logs connected to the specified equipment."""
        if not self.use_mock:
            try:
                with self.driver.session() as session:
                    result = session.run(
                        """
                        MATCH (e:Equipment {id: $eq_id})-[:HAS_MAINTENANCE_LOG]->(m:MaintenanceLog)
                        RETURN m.id AS id, m.date AS date, m.type AS type, m.description AS description, m.cost AS cost, m.performed_by AS performed_by
                        ORDER BY m.date DESC
                        """,
                        eq_id=eq_id
                    )
                    return [record.data() for record in result]
            except Exception as e:
                logger.error(f"Neo4j get_equipment_maintenance_logs failed: {str(e)}")

        # Mock Fallback
        return self._mock_get_connected_nodes(eq_id, "HAS_MAINTENANCE_LOG")

    def get_equipment_compliance(self, eq_id: str):
        """Returns compliance standards connected to the equipment."""
        if not self.use_mock:
            try:
                with self.driver.session() as session:
                    result = session.run(
                        """
                        MATCH (e:Equipment {id: $eq_id})-[:REQUIRES_COMPLIANCE]->(c:ComplianceStandard)
                        RETURN c.id AS id, c.title AS title, c.type AS type
                        """,
                        eq_id=eq_id
                    )
                    return [record.data() for record in result]
            except Exception as e:
                logger.error(f"Neo4j get_equipment_compliance failed: {str(e)}")

        # Mock Fallback
        return self._mock_get_connected_nodes(eq_id, "REQUIRES_COMPLIANCE")

    def get_full_graph(self):
        """Loads and returns all nodes and relationships."""
        if not self.use_mock:
            try:
                with self.driver.session() as session:
                    nodes_result = session.run("MATCH (n) RETURN id(n) AS identity, labels(n)[0] AS label, properties(n) AS properties")
                    links_result = session.run("MATCH (s)-[r]->(t) RETURN id(s) AS source, id(t) AS target, type(r) AS type")
                    
                    nodes = []
                    # Map Neo4j internal IDs to string IDs
                    id_map = {}
                    for rec in nodes_result:
                        internal_id = rec["identity"]
                        lbl = rec["label"]
                        props = rec["properties"]
                        # Find a reasonable visual identifier
                        node_id = props.get("id") or props.get("name") or props.get("title") or f"node-{internal_id}"
                        id_map[internal_id] = str(node_id)
                        
                        nodes.append({
                            "id": str(node_id),
                            "label": lbl,
                            "properties": props
                        })
                        
                    links = []
                    for rec in links_result:
                        src_internal = rec["source"]
                        tgt_internal = rec["target"]
                        if src_internal in id_map and tgt_internal in id_map:
                            links.append({
                                "source": id_map[src_internal],
                                "target": id_map[tgt_internal],
                                "type": rec["type"]
                            })
                            
                    return {"nodes": nodes, "links": links}
            except Exception as e:
                logger.error(f"Neo4j get_full_graph failed: {str(e)}")

        # Mock Fallback
        if os.path.exists(JSON_GRAPH_PATH):
            with open(JSON_GRAPH_PATH, "r") as f:
                return json.load(f)
        return {"nodes": [], "links": []}

    def _mock_get_connected_nodes(self, eq_id: str, rel_type: str):
        """Helper to scan mock json DB for relations."""
        if not os.path.exists(JSON_GRAPH_PATH):
            return []
            
        with open(JSON_GRAPH_PATH, "r") as f:
            data = json.load(f)
            
        # Find target nodes
        target_ids = []
        for link in data["links"]:
            if link["source"] == eq_id and link["type"] == rel_type:
                target_ids.append(link["target"])
                
        connected_nodes = []
        for node in data["nodes"]:
            if node["id"] in target_ids:
                props = node["properties"].copy()
                props["id"] = node["id"]
                connected_nodes.append(props)
                
        return connected_nodes

if __name__ == "__main__":
    queries = GraphQueries()
    res = queries.get_equipment_failure_history("P-101")
    print(f"P-101 Incidents count: {len(res)}")
    print(f"Full graph has {len(queries.get_full_graph()['nodes'])} nodes.")
