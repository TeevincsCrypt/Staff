"""Optional spoken briefings. Active only when a Deepgram connector exists in the gateway."""
import re

from .base import Connector

MAX_CHARS = 1900   # Deepgram accepts up to 2,000 characters per request.
MAX_PARTS = 3      # Keeps the cost of one briefing predictable.


def split(text: str) -> list[str]:
    """Whole sentences, packed into as few requests as possible."""
    parts = [""]
    for sentence in re.split(r"(?<=[.!?])\s+", text.strip()):
        sentence = sentence[:MAX_CHARS]
        if len(parts[-1]) + len(sentence) + 1 > MAX_CHARS:
            parts.append("")
        parts[-1] = f"{parts[-1]} {sentence}".strip()
    return [p for p in parts if p][:MAX_PARTS]


class Deepgram(Connector):
    async def check(self) -> str:
        # Speech is billed, so the health check only confirms that the gateway grants access.
        await self.gateway.find(self.match)
        return "Ready to read reports aloud"

    async def speak(self, text: str) -> bytes:
        # MP3 frames with the same settings can simply be joined.
        return b"".join([(await self.request("POST", "/v1/speak?model=aura-2-thalia-en&encoding=mp3",
                                             json={"text": part}, timeout=120)).content for part in split(text)])
