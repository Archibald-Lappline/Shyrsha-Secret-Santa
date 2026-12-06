import hashlib
import hmac
import uuid

from cryptography.fernet import Fernet, InvalidToken, MultiFernet

from app.settings import settings


class PairCipher:
    def __init__(self, enc_keys: str, hmac_key: str):
        self._fernet = MultiFernet([Fernet(k.strip().encode()) for k in enc_keys.split(",") if k.strip()])
        self._hmac_key = hmac_key.encode()

    def lookup(self, group_id: uuid.UUID, user_id: uuid.UUID) -> str:
        return hmac.new(self._hmac_key, f"{group_id}:{user_id}".encode(), hashlib.sha256).hexdigest()

    def encrypt_recipient(self, group_id: uuid.UUID, recipient_id: uuid.UUID) -> str:
        return self._fernet.encrypt(f"{group_id}:{recipient_id}".encode()).decode()

    def decrypt_recipient(self, group_id: uuid.UUID, token: str) -> uuid.UUID:
        try:
            plain = self._fernet.decrypt(token.encode()).decode()
        except InvalidToken as exc:
            raise ValueError("cannot decrypt assignment") from exc
        stored_group, _, recipient = plain.partition(":")
        if stored_group != str(group_id):
            raise ValueError("assignment token belongs to another group")
        return uuid.UUID(recipient)


pair_cipher = PairCipher(settings.ASSIGNMENT_ENC_KEY, settings.ASSIGNMENT_HMAC_KEY)
