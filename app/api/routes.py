import json
import pathlib
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Form, UploadFile, File, HTTPException
from fastapi.responses import Response

from app.models.schemas import (
    TramitePayload,
    RespuestaTramite,
    ErrorResponse,
    TramiteItem,
    FraseFirmaResponse,
    FirmaResponse,
)
from app.services.orchestrator import OrquestadorTramite
from app.services.voice_embedding import (
    generar_palabras_clave,
    generar_frase,
    generar_embedding,
    verificar_frase,
)
from app.services.crypto_utils import encriptar_payload
from app.services.pdf_signer import (
    obtener_pdf,
    incrustar_firma_en_pdf,
    enviar_pdf_firmado,
)
from app.config import MODO_MOCK, BACKEND_PORT

router = APIRouter(prefix="/api/tramites", tags=["tramites"])


@router.post(
    "/afectacion-vivienda",
    response_model=RespuestaTramite,
    responses={
        400: {"model": ErrorResponse, "description": "Datos inválidos"},
        502: {"model": ErrorResponse, "description": "Error en microservicios"},
    },
)
async def crear_afectacion_vivienda(
    data: Annotated[str, Form(description="JSON con los datos del formulario")],
    dniTitular: Annotated[UploadFile, File()],
    actaMatrimonio: Annotated[UploadFile | None, File()] = None,
    dniConyuge: Annotated[UploadFile | None, File()] = None,
    escritura: Annotated[UploadFile | None, File()] = None,
    dniHijos: Annotated[list[UploadFile], File()] = [],
    actasNacimiento: Annotated[list[UploadFile], File()] = [],
):
    try:
        payload_dict = json.loads(data)
        payload = TramitePayload(**payload_dict)
    except (json.JSONDecodeError, ValueError) as e:
        raise HTTPException(
            status_code=400, detail=f"Datos del formulario inválidos: {str(e)}"
        )

    archivos = {"dniTitular": dniTitular}
    if actaMatrimonio is not None:
        archivos["actaMatrimonio"] = actaMatrimonio
    if dniConyuge is not None:
        archivos["dniConyuge"] = dniConyuge
    if escritura is not None:
        archivos["escritura"] = escritura

    archivos_hijos = {
        "dniHijos": dniHijos,
        "actasNacimiento": actasNacimiento,
    }

    try:
        orchestrator = OrquestadorTramite()
        respuesta = await orchestrator.procesar(payload, archivos, archivos_hijos)
        return respuesta
    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"Error al comunicarse con los servicios: {str(e)}",
        )


_TRAMITES_MOCK = [
    TramiteItem(
        numeroTramite="TR-A1B2C3D4",
        tipo="Afectación de Vivienda",
        estado="INGRESADO",
        fechaCreacion=datetime(2026, 7, 20, 10, 0, 0, tzinfo=timezone.utc),
    ),
    TramiteItem(
        numeroTramite="TR-E5F6G7H8",
        tipo="Afectación de Vivienda",
        estado="ASIGNADO",
        fechaCreacion=datetime(2026, 7, 15, 14, 30, 0, tzinfo=timezone.utc),
    ),
    TramiteItem(
        numeroTramite="TR-J9K0L1M2",
        tipo="Afectación de Vivienda",
        estado="APROBADO",
        fechaCreacion=datetime(2026, 6, 10, 9, 0, 0, tzinfo=timezone.utc),
    ),
    TramiteItem(
        numeroTramite="TR-N3O4P5Q6",
        tipo="Afectación de Vivienda",
        estado="RECHAZADO",
        fechaCreacion=datetime(2026, 5, 28, 16, 45, 0, tzinfo=timezone.utc),
    ),
    TramiteItem(
        numeroTramite="TR-R7S8T9U0",
        tipo="Afectación de Vivienda",
        estado="COMPLETADO",
        fechaCreacion=datetime(2026, 4, 5, 11, 20, 0, tzinfo=timezone.utc),
    ),
]


@router.get("", response_model=list[TramiteItem])
async def listar_tramites():
    return _TRAMITES_MOCK


@router.get("/{numero_tramite}/pdf")
async def descargar_pdf(numero_tramite: str):
    tramite = next(
        (t for t in _TRAMITES_MOCK if t.numeroTramite == numero_tramite), None
    )
    if tramite is None:
        raise HTTPException(status_code=404, detail="Trámite no encontrado")

    pdf_contenido = (
        f"%PDF-1.4\n"
        f"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
        f"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
        f"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        f"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n"
        f"4 0 obj\n<< /Length 44 >>\nstream\n"
        f"BT /F1 16 Tf 50 700 Td (Tramite: {numero_tramite}) Tj Td "
        f"(Estado: {tramite.estado}) Tj\nET\n"
        f"endstream\nendobj\n"
        f"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n"
        f"xref\n0 6\n"
        f"0000000000 65535 f \n"
        f"0000000009 00000 n \n"
        f"0000000058 00000 n \n"
        f"0000000115 00000 n \n"
        f"0000000266 00000 n \n"
        f"0000000360 00000 n \n"
        f"trailer\n<< /Size 6 /Root 1 0 R >>\n"
        f"startxref\n430\n%%EOF"
    )

    return Response(
        content=pdf_contenido,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"inline; filename=tramite-{numero_tramite}.pdf"
        },
    )


_FRASES_FIRMA = {}


@router.get("/{numero_tramite}/frase-firma", response_model=FraseFirmaResponse)
async def obtener_frase_firma(numero_tramite: str, nombre: str = ""):
    tramite = next(
        (t for t in _TRAMITES_MOCK if t.numeroTramite == numero_tramite), None
    )
    if tramite is None:
        raise HTTPException(status_code=404, detail="Trámite no encontrado")

    palabras = generar_palabras_clave(3)
    nombre_final = nombre or "Usuario"
    frase = generar_frase(nombre_final, palabras)
    _FRASES_FIRMA[numero_tramite] = frase

    return FraseFirmaResponse(frase=frase, tramite_id=numero_tramite)


@router.post("/{numero_tramite}/firmar", response_model=FirmaResponse)
async def firmar_tramite(
    numero_tramite: str,
    audio: UploadFile = File(...),
    phrase_text: str = Form(...),
):
    tramite = next(
        (t for t in _TRAMITES_MOCK if t.numeroTramite == numero_tramite), None
    )
    if tramite is None:
        raise HTTPException(status_code=404, detail="Trámite no encontrado")

    audio_bytes = await audio.read()

    ok, detalle, transcripcion, similitud = verificar_frase(audio_bytes, phrase_text)

    log_dir = pathlib.Path("tmp/logs")
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"{numero_tramite}.txt"
    with log_path.open("a", encoding="utf-8") as log:
        log.write(
            f"[{datetime.now(timezone.utc).isoformat()}] Trámite: {numero_tramite}\n"
        )
        log.write(f"Frase esperada: {phrase_text}\n")
        log.write(f"Transcripción: {transcripcion or '(vacía)'}\n")
        log.write(
            f"Similitud: {similitud:.1%}\n"
            if similitud is not None
            else "Similitud: N/A\n"
        )
        log.write(f"Resultado: {'OK' if ok else 'RECHAZADO'} - {detalle}\n")
        log.write("-" * 50 + "\n")

    if not ok:
        raise HTTPException(status_code=400, detail=detalle)

    embedding = generar_embedding(audio_bytes)

    orchestrator_url = f"http://localhost:{BACKEND_PORT}"
    pdf_bytes = await obtener_pdf(orchestrator_url, numero_tramite)

    payload_signature = {
        "voice_embedding": embedding,
        "phrase_text": phrase_text,
        "tramite_id": numero_tramite,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    pdf_firmado = await incrustar_firma_en_pdf(pdf_bytes, payload_signature)

    directorio = pathlib.Path("tmp/firmados")
    directorio.mkdir(parents=True, exist_ok=True)
    ruta_pdf = directorio / f"{numero_tramite}.pdf"
    ruta_pdf.write_bytes(pdf_firmado)

    resultado_envio = await enviar_pdf_firmado(pdf_firmado, numero_tramite)

    return FirmaResponse(
        estado="FIRMADO",
        mensaje=resultado_envio.get("mensaje", "Trámite firmado exitosamente"),
    )
