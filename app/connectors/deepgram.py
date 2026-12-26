"""Optional audio briefings. Active only when a Deepgram connector exists in the gateway."""
from .base import Connector

MAX_CHARS = 1900  # Deepgram accepts up to 2,000 characters per request.


class Deepgram(Connector):
    async def check(self) -> str:
        # Synthesis is billed, so the health check only confirms that the gateway grants access.
        await self.gateway.find(self.match)
        return "Connector found; audio is created only when a briefing needs it"

    async def speak(self, text: str) -> bytes:
        response = await self.request("POST", "/v1/speak?model=aura-2-thalia-en&encoding=mp3",
                                      json={"text": text[:MAX_CHARS]}, timeout=120)
        return response.content
