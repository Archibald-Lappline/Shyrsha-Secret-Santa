import logging
from typing import Any

import httpx

from app.settings import settings

logger = logging.getLogger(__name__)

API_BASE = "https://api.telegram.org"


class TelegramApiError(Exception):
    def __init__(self, code: int | None, description: str):
        super().__init__(f"{code}: {description}")
        self.code = code
        self.description = description


class TelegramBot:
    def __init__(self, token: str):
        self._token = token
        self._http = httpx.AsyncClient(timeout=httpx.Timeout(40.0, connect=10.0))
        self._username: str | None = settings.TELEGRAM_BOT_USERNAME

    async def call(self, method: str, **params: Any) -> Any:
        try:
            response = await self._http.post(f"{API_BASE}/bot{self._token}/{method}", json=params)
        except httpx.HTTPError as exc:
            raise TelegramApiError(None, type(exc).__name__) from None
        try:
            data = response.json()
        except ValueError:
            raise TelegramApiError(response.status_code, "invalid response") from None
        if not data.get("ok"):
            raise TelegramApiError(data.get("error_code"), data.get("description", ""))
        return data["result"]

    async def username(self) -> str:
        if not self._username:
            me = await self.call("getMe")
            self._username = me["username"]
        return self._username

    async def send_message(self, chat_id: int, text: str, **extra: Any) -> None:
        try:
            await self.call("sendMessage", chat_id=chat_id, text=text, disable_web_page_preview=True, **extra)
        except TelegramApiError as exc:
            logger.info("Telegram sendMessage to %s failed: %s", chat_id, exc.description)

    async def download_file(self, file_path: str, max_bytes: int) -> bytes | None:
        try:
            response = await self._http.get(f"{API_BASE}/file/bot{self._token}/{file_path}")
        except httpx.HTTPError:
            return None
        if response.status_code != 200 or len(response.content) > max_bytes:
            return None
        return response.content

    async def profile_photo(self, user_id: int, max_bytes: int) -> bytes | None:
        try:
            photos = await self.call("getUserProfilePhotos", user_id=user_id, limit=1)
            if not photos.get("photos"):
                return None
            sizes = photos["photos"][0]
            size = next((s for s in sizes if s.get("width", 0) >= 320), sizes[-1])
            file = await self.call("getFile", file_id=size["file_id"])
        except TelegramApiError:
            return None
        return await self.download_file(file["file_path"], max_bytes) if file.get("file_path") else None

    async def aclose(self) -> None:
        await self._http.aclose()


_bot: TelegramBot | None = None


def get_bot() -> TelegramBot | None:
    global _bot
    if _bot is None and settings.TELEGRAM_BOT_TOKEN:
        _bot = TelegramBot(settings.TELEGRAM_BOT_TOKEN)
    return _bot


def set_bot(bot: TelegramBot | None) -> None:
    global _bot
    _bot = bot


async def close_bot() -> None:
    global _bot
    if _bot is not None:
        await _bot.aclose()
        _bot = None
