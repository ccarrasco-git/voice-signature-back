import uuid
import httpx
from httpx import BasicAuth

from app.config import MICROSERVICIOS, MODO_MOCK


class MicroserviceClient:
    def __init__(self, nombre, url, usuario="", password=""):
        self.nombre = nombre
        self.url = url
        self.auth = BasicAuth(usuario, password) if usuario and password else None

    async def post(self, path, json=None, files=None):
        if MODO_MOCK:
            return self._mock_response(path, json, files)

        async with httpx.AsyncClient(auth=self.auth) as client:
            if files:
                resp = await client.post(
                    f"{self.url}{path}",
                    files=files,
                    timeout=60,
                )
            else:
                resp = await client.post(
                    f"{self.url}{path}",
                    json=json,
                    timeout=30,
                )
            resp.raise_for_status()
            return resp.json()

    def _mock_response(self, path, json, files):
        raise NotImplementedError


class IdentidadClient(MicroserviceClient):
    def __init__(self):
        cfg = MICROSERVICIOS["identidad"]
        super().__init__("identidad", cfg["url"], cfg["user"], cfg["pass"])

    async def validar_persona(self, persona):
        return await self.post("/validar-persona", persona.model_dump())

    async def validar_familia(self, conyuge, hijos):
        payload = {
            "conyuge": conyuge.model_dump(),
            "hijos": [h.model_dump() for h in hijos],
        }
        return await self.post("/validar-familia", payload)

    def _mock_response(self, path, json, files):
        return {"valido": True, "observaciones": []}


class CatastroClient(MicroserviceClient):
    def __init__(self):
        cfg = MICROSERVICIOS["catastro"]
        super().__init__("catastro", cfg["url"], cfg["user"], cfg["pass"])

    async def validar_vivienda(self, vivienda):
        return await self.post("/validar-vivienda", vivienda.model_dump())

    def _mock_response(self, path, json, files):
        matricula = json.get("matriculaRpa", "N/D") if json else "N/D"
        return {"valido": True, "matricula": matricula}


class DocumentosClient(MicroserviceClient):
    def __init__(self):
        cfg = MICROSERVICIOS["documentos"]
        super().__init__("documentos", cfg["url"], cfg["user"], cfg["pass"])

    async def almacenar(self, archivos):
        files = [
            (name, (file_obj.filename, file_obj.file, file_obj.content_type))
            for name, file_obj in archivos.items()
        ]
        return await self.post("/almacenar", files=files)

    def _mock_response(self, path, json, files):
        count = len(files) if files else 0
        return {"almacenados": count, "estado": "ok"}


class TramitesClient(MicroserviceClient):
    def __init__(self):
        cfg = MICROSERVICIOS["tramites"]
        super().__init__("tramites", cfg["url"], cfg["user"], cfg["pass"])

    async def crear(self, payload):
        return await self.post("/crear", payload)

    def _mock_response(self, path, json, files):
        return {
            "numeroTramite": f"TR-{uuid.uuid4().hex[:8].upper()}",
            "estado": "INGRESADO",
            "mensaje": "Trámite registrado exitosamente",
        }
