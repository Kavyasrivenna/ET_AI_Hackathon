import os
import shutil
import csv
import logging
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional

# App imports
from backend.config import UPLOAD_DIR, EQUIPMENT_CSV
from backend.document_ingestion.extract_pdf import extract_document
from backend.document_ingestion.entity_extractor import extract_entities
from backend.rag_copilot.chatbot import IndustrialChatbot
from backend.knowledge_graph.graph_queries import GraphQueries
from ai_agents.maintenance_agent import MaintenanceIntelligenceAgent
from ai_agents.compliance_agent import ComplianceIntelligenceAgent
from ai_agents.lessons_learned_agent import LessonsLearnedAgent
from ai_agents.rca_engine import RCAEngine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("main_server")

app = FastAPI(
    title="Industrial Knowledge Intelligence: Unified Asset & Operations Brain",
    description="Backend API for ET AI Hackathon 2026",
    version="1.0.0"
)

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize AI instances
chatbot = IndustrialChatbot()
graph_queries = GraphQueries()
maintenance_agent = MaintenanceIntelligenceAgent()
compliance_agent = ComplianceIntelligenceAgent()
lessons_agent = LessonsLearnedAgent()
rca_engine = RCAEngine()

# Pydantic Schemas
class ChatQuery(BaseModel):
    message: str

class MaintenanceQuery(BaseModel):
    equipment_id: str
    temperature: float
    pressure: float
    vibration: float
    historical_incidents: int = 0

class RCAMaintenanceQuery(BaseModel):
    incident_id: str
    description: str
    root_cause: str
    equipment_id: str
    date: str

@app.get("/")
def read_root():
    return {
        "status": "online",
        "service": "Industrial Knowledge Intelligence Platform",
        "timestamp": "2026-06-22T17:34:35"
    }

# 1. UNIVERSAL INGESTION ENDPOINT
@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    """Ingests, extracts, analyzes, and indexes a doc to PostgreSQL & ChromaDB."""
    try:
        # Save file to uploads folder
        file_path = os.path.join(UPLOAD_DIR, file.filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        logger.info(f"File saved to {file_path}")

        # Extract text content
        extracted = extract_document(file_path)
        
        # Extract entities using rule engine
        entities = extract_entities(extracted["content"])
        
        # Save to RAG vector database
        chatbot.rag_pipeline.add_document(
            doc_id=file.filename,
            text=extracted["content"],
            metadata={"file_type": extracted["file_type"]}
        )

        return {
            "status": "success",
            "filename": file.filename,
            "file_size": extracted["file_size"],
            "word_count": extracted["metadata"]["word_count"],
            "extracted_entities": entities,
            "message": "Document successfully ingested, metadata extracted, and vector indexed."
        }
    except Exception as e:
        logger.error(f"Upload failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# 2. RAG CHAT COPILOT ENDPOINT
@app.post("/chat")
def chat_copilot(query: ChatQuery):
    """Semantic search + Graph context + LLM chat response."""
    try:
        response = chatbot.get_response(query.message)
        return response
    except Exception as e:
        logger.error(f"Chat failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# 3. KNOWLEDGE GRAPH ENDPOINT
@app.get("/graph")
def get_knowledge_graph():
    """Returns nodes and links representation of the knowledge base."""
    try:
        graph = graph_queries.get_full_graph()
        return graph
    except Exception as e:
        logger.error(f"Graph query failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# 4. PREDICTIVE MAINTENANCE ENDPOINT
@app.post("/maintenance")
def predict_maintenance(query: MaintenanceQuery):
    """Predicts RUL, failure probability, and actions based on operating telemetry."""
    try:
        result = maintenance_agent.predict_equipment_health(
            eq_id=query.equipment_id,
            temperature=query.temperature,
            pressure=query.pressure,
            vibration=query.vibration,
            historical_incidents=query.historical_incidents
        )
        return result
    except Exception as e:
        logger.error(f"Maintenance prediction failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# 5. COMPLIANCE AUDIT ENDPOINT
@app.get("/compliance")
def check_compliance():
    """Runs standard compliance assessment over asset logs."""
    try:
        report = compliance_agent.run_compliance_check()
        return report
    except Exception as e:
        logger.error(f"Compliance run failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# 6. ROOT CAUSE ANALYSIS ENDPOINT
@app.post("/reports/rca")
def generate_rca(query: RCAMaintenanceQuery):
    """Generates 5 Whys and Fishbone root cause report for an incident."""
    try:
        report = rca_engine.generate_rca_report(
            incident_id=query.incident_id,
            description=query.description,
            raw_root_cause=query.root_cause,
            equipment_id=query.equipment_id,
            date=query.date
        )
        return report
    except Exception as e:
        logger.error(f"RCA generation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# 7. LESSONS LEARNED WARNING ENDPOINT
@app.get("/lessons")
def get_lessons_and_alerts():
    """Fetches recurring failure patterns and active operator safety push alerts."""
    try:
        analysis = lessons_agent.analyze_incident_patterns()
        return analysis
    except Exception as e:
        logger.error(f"Lessons learned analysis failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# 8. HELPERS: GET EQUIPMENT MASTER LIST
@app.get("/equipment")
def get_equipment_list():
    """Fetches lists of all registered equipment assets from master database."""
    try:
        if not os.path.exists(EQUIPMENT_CSV):
            raise HTTPException(status_code=404, detail="Equipment master dataset missing.")
        
        eq_list = []
        with open(EQUIPMENT_CSV, "r") as f:
            reader = csv.DictReader(f)
            for row in reader:
                eq_list.append(row)
        return eq_list
    except Exception as e:
        logger.error(f"Equipment fetch failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
