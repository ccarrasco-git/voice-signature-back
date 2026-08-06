import os
import re
import json
import random
import tempfile
import unicodedata

import numpy as np

from app.config import MODO_MOCK

_PALABRAS_CLAVE = [
    "árbol",
    "montaña",
    "río",
    "nube",
    "fuego",
    "piedra",
    "luna",
    "sol",
    "viento",
    "mar",
    "bosque",
    "campo",
    "lluvia",
    "trueno",
    "nieve",
    "casa",
    "puente",
    "torre",
    "flor",
    "camino",
    "espejo",
    "reloj",
    "libro",
    "llave",
    "pluma",
    "carta",
    "mesa",
    "silla",
    "luz",
    "puerta",
]


def generar_palabras_clave(cantidad=3):
    return random.sample(_PALABRAS_CLAVE, cantidad)


def generar_frase(nombre_completo, palabras):
    return (
        f"Yo {nombre_completo}, doy consentimiento para registrar mi voz. "
        f"Palabra clave: {', '.join(palabras)}"
    )


def generar_embedding(audio_bytes):
    if MODO_MOCK:
        return _mock_embedding()

    try:
        from speechbrain.inference.speaker import SpeakerRecognition
    except ImportError:
        return _mock_embedding()

    import tempfile
    import os

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp.write(audio_bytes)
        tmp_path = tmp.name

    try:
        model = SpeakerRecognition.from_hparams(
            source="speechbrain/spkrec-ecapa-voxceleb",
            savedir="pretrained_models/spkrec-ecapa-voxceleb",
        )
        embedding = model.encode_batch(tmp_path).squeeze()
        return embedding.detach().cpu().numpy().tolist()
    finally:
        os.unlink(tmp_path)


def comparar_embeddings(embedding_original, embedding_nuevo):
    original = np.array(embedding_original)
    nuevo = np.array(embedding_nuevo)
    similitud = float(
        np.dot(original, nuevo) / (np.linalg.norm(original) * np.linalg.norm(nuevo))
    )
    umbral = 0.25
    return similitud, similitud >= umbral


def _mock_embedding():
    rng = np.random.RandomState(42)
    embedding = rng.randn(192).astype(np.float32)
    embedding = embedding / np.linalg.norm(embedding)
    return embedding.tolist()


_whisper_model = None


def _get_whisper_model():
    global _whisper_model
    if _whisper_model is None:
        from faster_whisper import WhisperModel

        _whisper_model = WhisperModel("small", device="cpu", compute_type="int8")
    return _whisper_model


def transcribir_audio(audio_bytes):
    if MODO_MOCK:
        return ""

    with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as tmp:
        tmp.write(audio_bytes)
        tmp_path = tmp.name

    try:
        model = _get_whisper_model()
        segments, _ = model.transcribe(tmp_path, language="es")
        return " ".join(s.text.strip() for s in segments)
    finally:
        os.unlink(tmp_path)


def _normalizar(texto):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9 ]", "", t.lower())


def verificar_frase(audio_bytes, frase_esperada):
    transcripcion = transcribir_audio(audio_bytes)

    if MODO_MOCK:
        return True, "Verificación omitida (modo mock)", transcripcion, None

    if not transcripcion:
        return (
            False,
            "No se pudo transcribir el audio. Hable más claro o verifique el micrófono.",
            transcripcion,
            0.0,
        )

    t_norm = _normalizar(transcripcion)
    f_norm = _normalizar(frase_esperada)

    partes = frase_esperada.split("Palabra clave:")
    if len(partes) >= 2:
        keywords = [p.strip() for p in partes[-1].split(",")]
        if not keywords or keywords == [""]:
            keywords = f_norm.split()[-3:]
    else:
        keywords = f_norm.split()[-3:]

    keywords_norm = [_normalizar(k) for k in keywords if k.strip()]
    faltantes = [k for k, kn in zip(keywords, keywords_norm) if kn and kn not in t_norm]

    if faltantes:
        return (
            False,
            f"No se detectaron las palabras clave: {', '.join(faltantes)}",
            transcripcion,
            0.0,
        )

    intro_esperada = partes[0] if len(partes) >= 2 else frase_esperada
    tokens_esperados = set(_normalizar(intro_esperada).split())
    tokens_transcritos = set(t_norm.split())
    cobertura = len(tokens_esperados & tokens_transcritos) / len(tokens_esperados)

    if cobertura < 0.70:
        palabras_faltantes = sorted(tokens_esperados - tokens_transcritos)
        return (
            False,
            f"No dijo la frase completa. Palabras no detectadas: {', '.join(palabras_faltantes)}",
            transcripcion,
            cobertura,
        )

    return True, f"Frase verificada correctamente", transcripcion, cobertura
