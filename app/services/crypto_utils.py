import json
import os
import base64

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from app.config import SIGNING_KEY, MODO_MOCK


def _obtener_fernet():
    if MODO_MOCK and not SIGNING_KEY:
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b"firmar-voz-salt-dev",
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(b"firmar-voz-dev-key"))
        return Fernet(key)

    key_bytes = base64.urlsafe_b64decode(SIGNING_KEY)
    return Fernet(base64.urlsafe_b64encode(key_bytes))


def encriptar_payload(payload):
    fernet = _obtener_fernet()
    payload_json = json.dumps(payload, sort_keys=True, default=str)
    return fernet.encrypt(payload_json.encode("utf-8"))


def desencriptar_payload(encrypted_bytes):
    fernet = _obtener_fernet()
    decrypted = fernet.decrypt(encrypted_bytes)
    return json.loads(decrypted.decode("utf-8"))
