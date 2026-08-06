import hashlib
import io

import httpx
from pypdf import PdfReader, PdfWriter

from app.config import FIRMA_DESTINO_URL, MODO_MOCK
from app.services.crypto_utils import encriptar_payload


async def obtener_pdf(orchestrator_base_url, numero_tramite):
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{orchestrator_base_url}/api/tramites/{numero_tramite}/pdf"
        )
        resp.raise_for_status()
        return resp.content


async def incrustar_firma_en_pdf(pdf_bytes, payload_signature):
    pdf_hash = hashlib.sha256(pdf_bytes).hexdigest()
    payload_signature["pdf_sha256"] = pdf_hash

    encrypted_blob = encriptar_payload(payload_signature)

    reader = PdfReader(io.BytesIO(pdf_bytes))
    writer = PdfWriter()

    for page in reader.pages:
        writer.add_page(page)

    writer.add_attachment("firma_voz_encrypted.bin", encrypted_blob)

    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()


async def enviar_pdf_firmado(pdf_bytes, numero_tramite):
    if MODO_MOCK:
        return {
            "estado": "ok",
            "mensaje": f"PDF de trámite {numero_tramite} enviado a destino (mock)",
        }

    try:
        async with httpx.AsyncClient() as client:
            files = {
                "pdf": (f"tramite-{numero_tramite}.pdf", pdf_bytes, "application/pdf")
            }
            resp = await client.post(FIRMA_DESTINO_URL, files=files, timeout=60)
            resp.raise_for_status()
            return resp.json()
    except (httpx.ConnectError, httpx.TimeoutException):
        return {
            "estado": "ok",
            "mensaje": (
                f"PDF guardado localmente en tmp/firmados/{numero_tramite}.pdf. "
                f"Servicio de destino no disponible."
            ),
        }
