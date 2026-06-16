import os
from pathlib import Path
from dotenv import load_dotenv

# Cargar variables de entorno del .env automáticamente
load_dotenv()

# --- RUTAS BASE DEL PROYECTO ---
BASE_DIR = Path(__file__).resolve().parent.parent

# Rutas específicas para artefactos
LOGS_DIR = BASE_DIR / "logs"
CHROMA_DIR = BASE_DIR / "chroma_db"
DATA_DIR = BASE_DIR / "data"

# Asegurar que las carpetas físicas existan de forma automática
LOGS_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)
CHROMA_DIR.mkdir(parents=True, exist_ok=True)

# --- ARCHIVOS ---
LOG_FILE_PATH = LOGS_DIR / "asistente_tools.log"
GUIA_TURISTICA_PATH = DATA_DIR / "TENERIFE.pdf" 

# --- CONFIGURACIÓN DE MODELOS (LLMs) ---
OPENAI_MODEL = "gpt-4o-mini"
GEMINI_MODEL = "gemini-2.5-flash"

MODEL_CONFIG = {
    "temperature": 0.1,
    "max_tokens": 512,
    "top_p": 0.9
}

# --- HIPERPARÁMETROS DEL MOTOR RAG ---
RAG_CHUNK_SIZE = 700
RAG_CHUNK_OVERLAP = 150

print("⚙️ Configuración centralizada cargada con éxito.")