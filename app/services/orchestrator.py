from fastapi import UploadFile

from app.models.schemas import TramitePayload, RespuestaTramite
from app.services.microservices import (
    IdentidadClient,
    CatastroClient,
    DocumentosClient,
    TramitesClient,
)


class OrquestadorTramite:
    def __init__(self):
        self.identidad = IdentidadClient()
        self.catastro = CatastroClient()
        self.documentos = DocumentosClient()
        self.tramites = TramitesClient()

    async def procesar(
        self,
        payload: TramitePayload,
        archivos: dict[str, UploadFile],
        archivos_hijos: dict[str, list[UploadFile]],
    ) -> RespuestaTramite:
        await self.identidad.validar_persona(payload.persona)

        if payload.conyuge.tiene or payload.hijos:
            await self.identidad.validar_familia(payload.conyuge, payload.hijos)

        await self.catastro.validar_vivienda(payload.vivienda)

        todos_los_archivos = dict(archivos)
        for key, file_list in archivos_hijos.items():
            for i, file_obj in enumerate(file_list):
                todos_los_archivos[f"{key}_{i}"] = file_obj
        if todos_los_archivos:
            await self.documentos.almacenar(todos_los_archivos)

        respuesta = await self.tramites.crear(payload.model_dump())

        return RespuestaTramite(**respuesta)
