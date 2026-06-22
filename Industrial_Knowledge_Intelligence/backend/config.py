import os

# Project root directory
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Upload directories
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Database Configurations (defaults to docker-compose settings or local mock files)
POSTGRES_USER = os.getenv("POSTGRES_USER", "postgres")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "postgres")
POSTGRES_DB = os.getenv("POSTGRES_DB", "industrial_brain")
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")
POSTGRES_PORT = os.getenv("POSTGRES_PORT", "5432")

POSTGRES_URI = f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"

# Neo4j Configurations
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")

# AI & Vector DB Configurations
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
VECTOR_DB_DIR = os.path.join(BASE_DIR, "database/chroma_db")

# Fallback datasets
EQUIPMENT_CSV = os.path.join(BASE_DIR, "datasets/equipment_master.csv")
MAINTENANCE_CSV = os.path.join(BASE_DIR, "datasets/maintenance_logs.csv")
INSPECTION_CSV = os.path.join(BASE_DIR, "datasets/inspection_reports.csv")
INCIDENT_CSV = os.path.join(BASE_DIR, "datasets/incidents.csv")
