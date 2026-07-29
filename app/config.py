import os

from dotenv import load_dotenv

load_dotenv()

MICROSERVICIOS = {
    "identidad": {
        "url": os.getenv("IDENTIDAD_URL", "http://localhost:8001"),
        "user": os.getenv("IDENTIDAD_USER", ""),
        "pass": os.getenv("IDENTIDAD_PASS", ""),
    },
    "catastro": {
        "url": os.getenv("CATASTRO_URL", "http://localhost:8002"),
        "user": os.getenv("CATASTRO_USER", ""),
        "pass": os.getenv("CATASTRO_PASS", ""),
    },
    "documentos": {
        "url": os.getenv("DOCUMENTOS_URL", "http://localhost:8003"),
        "user": os.getenv("DOCUMENTOS_USER", ""),
        "pass": os.getenv("DOCUMENTOS_PASS", ""),
    },
    "tramites": {
        "url": os.getenv("TRAMITES_URL", "http://localhost:8004"),
        "user": os.getenv("TRAMITES_USER", ""),
        "pass": os.getenv("TRAMITES_PASS", ""),
    },
}

MODO_MOCK = os.getenv("MODO_MOCK", "true").lower() == "true"
BACKEND_PORT = int(os.getenv("BACKEND_PORT", "8000"))
SIGNING_KEY = os.getenv("SIGNING_KEY", "")
FIRMA_DESTINO_URL = os.getenv("FIRMA_DESTINO_URL", "http://localhost:8005/api/firmas")
CORS_ORIGINS = [
    "http://localhost:5173",
    "http://localhost:4173",
]
