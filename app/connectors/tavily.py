"""Live web search through the Tavily connector."""
from .base import Connector


class Tavily(Connector):
    async def check(self) -> str:
        await self.request("GET", "/usage", timeout=15)  # Spends no credits.
        return "Live web search is available"

    async def search(self, query: str, recency: str, limit: int) -> list[dict]:
        body = {"query": query, "max_results": limit, "search_depth": "advanced",
                "topic": "general" if recency == "any" else "news"}
        if recency != "any":
            body["time_range"] = recency
        data = (await self.request("POST", "/search", json=body, retries=1, timeout=45)).json()
        return [{"title": r.get("title") or r["url"], "url": r["url"], "text": r.get("content") or "",
                 "published": r.get("published_date"), "score": r.get("score", 0)}
                for r in data.get("results", []) if r.get("url", "").startswith("http")]
