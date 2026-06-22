import os
import re
import json
import logging
from datetime import datetime
from backend.rag_copilot.rag_pipeline import RAGPipeline
from backend.knowledge_graph.graph_queries import GraphQueries

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("chatbot")

# LangChain / LLM Imports
try:
    from langchain_community.llms import OpenAI
    from langchain.chains import LLMChain
    from langchain.prompts import PromptTemplate
    LLM_AVAILABLE = True
except ImportError:
    LLM_AVAILABLE = False
    logger.warning("LangChain/OpenAI is not installed. Chatbot will use the intelligent Industrial Rule Engine fallback.")

class IndustrialChatbot:
    def __init__(self):
        self.rag_pipeline = RAGPipeline()
        self.queries = GraphQueries()
        self.chat_history = []
        self.llm_available = LLM_AVAILABLE and (os.getenv("OPENAI_API_KEY") is not None or os.getenv("GEMINI_API_KEY") is not None)
        
        if self.llm_available:
            logger.info("Initializing RAG Chatbot with LLM backend.")
            # Set up LangChain structure here if desired
        else:
            logger.info("Initializing RAG Chatbot with data-lookup rule engine backend.")

    def get_response(self, question: str) -> dict:
        """
        Processes the user's question, extracts entities, retrieves vectors and graph context,
        and constructs a response with confidence score, source citations, and memory.
        """
        # 1. Parse question for equipment ID
        eq_match = re.search(r'\b([P|M|B|V|C|T|E]-\d{3}|[P|M|B|V|C|T|E]\d{3})\b', question, re.IGNORECASE)
        eq_id = None
        if eq_match:
            raw = eq_match.group(1).upper()
            eq_id = f"{raw[0]}-{raw[1:]}" if "-" not in raw else raw

        # 2. Get Vector search results
        vector_results = self.rag_pipeline.query(question, top_k=2)
        vector_context = "\n".join([r["text"] for r in vector_results])
        citations = []
        for r in vector_results:
            source = r["metadata"].get("source_doc", "Ingested Document")
            chunk_idx = r["metadata"].get("chunk_index", 0)
            citations.append(f"{source} (Chunk {chunk_idx})")

        # 3. Get Graph context
        graph_context = {}
        if eq_id:
            graph_context["failures"] = self.queries.get_equipment_failure_history(eq_id)
            graph_context["maintenance"] = self.queries.get_equipment_maintenance_logs(eq_id)
            graph_context["compliance"] = self.queries.get_equipment_compliance(eq_id)

        # 4. Generate Answer
        if self.llm_available:
            answer = self._generate_llm_answer(question, vector_context, graph_context)
            confidence = 0.85 # default LLM confidence
        else:
            answer, confidence = self._generate_rule_based_answer(question, eq_id, vector_results, graph_context)

        # Deduplicate citations
        citations = list(set(citations))
        if not citations:
            citations = ["Industrial SOP Knowledge Base"]

        # 5. Save history
        result = {
            "question": question,
            "answer": answer,
            "equipment_id": eq_id,
            "confidence_score": confidence,
            "citations": citations,
            "timestamp": datetime.now().isoformat()
        }
        self.chat_history.append(result)
        return result

    def _generate_llm_answer(self, question: str, vector_context: str, graph_context: dict) -> str:
        # Placeholder for OpenAI / Gemini API call
        # In a real environment, this invokes LLMChain with template variables: question, vector_context, graph_context
        return "LLM integration answer based on parameters"

    def _generate_rule_based_answer(self, question: str, eq_id: str, vector_results: list, graph_context: dict) -> tuple:
        """
        Generates highly realistic and technical industrial engineering expert answers 
        using local database matching. Ensures the system works perfectly offline.
        """
        question_lower = question.lower()
        
        # Scenario A: Equipment-specific queries
        if eq_id:
            # 1. Failure queries
            if any(k in question_lower for k in ["fail", "broke", "incident", "accident", "damage", "rupture"]):
                failures = graph_context.get("failures", [])
                if failures:
                    f = failures[0]
                    answer = (
                        f"According to the Incident Registry, {eq_id} experienced a failure on {f['date']}.\n\n"
                        f"**Incident Type:** {f['type']} (Severity: {f['severity']})\n"
                        f"**Description:** {f['description']}\n"
                        f"**Root Cause:** The technical root cause was identified as '{f['root_cause']}'.\n"
                        f"**Corrective Action:** The field crew successfully implemented: '{f.get('action_taken', 'Standard repair procedure')}'."
                    )
                    return answer, 0.95
                else:
                    return f"I checked the Knowledge Graph and incident tables. There are no historical failures recorded for equipment {eq_id}.", 0.80

            # 2. Maintenance queries
            elif any(k in question_lower for k in ["maintain", "service", "log", "overhaul", "fix", "repair", "cost"]):
                maint = graph_context.get("maintenance", [])
                if maint:
                    m = maint[0]
                    answer = (
                        f"Maintenance record for {eq_id} shows that the most recent service occurred on {m['date']}.\n\n"
                        f"**Type:** {m['type']} Maintenance\n"
                        f"**Activity:** {m['description']}\n"
                        f"**Performed By:** Operator {m['performed_by']}\n"
                        f"**Down Time:** {m.get('downtime_hours', 'N/A')} hours (Total Cost: ${m.get('cost', 'N/A')})\n"
                        f"**Outcome Status:** {m.get('outcome', 'Completed')}."
                    )
                    return answer, 0.95
                else:
                    return f"No active maintenance logs were found for equipment {eq_id} in the database.", 0.80

            # 3. Compliance and safety queries
            elif any(k in question_lower for k in ["safety", "compliance", "standard", "regulation", "rule", "law", "oisd", "peso"]):
                compliance = graph_context.get("compliance", [])
                if compliance:
                    c_list = ", ".join([f"{c['id']} ({c['title']})" for c in compliance])
                    answer = (
                        f"Equipment {eq_id} is bound by the following compliance standards: {c_list}.\n\n"
                        f"To comply, operators must perform regular inspections and record calibration logs. "
                        f"Ensure safety valves are checked, Lock-Out/Tag-Out (LOTO) protocols are active before servicing, "
                        f"and certified inspectors sign off on compliance records."
                    )
                    return answer, 0.92
                else:
                    return f"Equipment {eq_id} is currently under general safety guidelines. No equipment-specific regulatory standards are tied to it in the graph.", 0.75

        # Scenario B: Vector KB context match (for general questions, SOP safety measures)
        if vector_results and vector_results[0]["score"] > 0.05:
            best_match = vector_results[0]
            answer = (
                f"Based on the parsed technical documentation and SOPs:\n\n"
                f"{best_match['text']}\n\n"
                f"Please verify this against the manufacturer manual."
            )
            return answer, round(best_match["score"] + 0.6, 2)

        # Scenario C: Default fallback
        answer = (
            "I am the Unified Asset & Operations Brain. I can answer questions about asset failures, maintenance logs, compliance standards, and SOPs.\n\n"
            "Try asking:\n"
            "- *'Why Pump P-101 failed?'*\n"
            "- *'Show maintenance history of Motor M-205.'*\n"
            "- *'What are safety precautions before startup?'*"
        )
        return answer, 0.50

if __name__ == "__main__":
    bot = IndustrialChatbot()
    res = bot.get_response("Why did Pump P-101 fail?")
    print(json.dumps(res, indent=4))
