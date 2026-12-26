"""Semantic memory: Pinecone-hosted embeddings and a serverless index."""
import hashlib

from .. import config
from .base import Connector, Package, ProposedAction
from .gateway import ConnectorError

VERSION = {"X-Pinecone-Api-Version": "2025-10"}


def stable_id(*parts: str) -> str:
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:32]


class Pinecone(Connector):
    @property
    def options(self) -> dict:
        return config.settings()["memory"]

    async def _call(self, method: str, path: str, body: dict | None = None, retries: int = 1) -> dict:
        response = await self.request(method, path, json=body, headers=VERSION, retries=retries, timeout=30)
        return response.json() if response.content else {}

    async def index(self) -> dict | None:
        """Describe the index, checking it fits the embedding model."""
        found = next((i for i in (await self._call("GET", "/indexes")).get("indexes", [])
                      if i["name"] == self.options["index"]), None)
        if found and found.get("dimension") != self.options["dimension"]:
            raise ConnectorError("rejected", f"Index {found['name']} has {found.get('dimension')} dimensions; "
                                             f"{self.options['embed_model']} is set to {self.options['dimension']}.")
        return found

    async def setup(self) -> str:
        if await self.index():
            return "already exists"
        o = self.options
        await self._call("POST", "/indexes", {
            "name": o["index"], "dimension": o["dimension"], "metric": "cosine",
            "spec": {"serverless": {"cloud": o["cloud"], "region": o["region"]}}}, retries=0)
        return "created"

    async def check(self) -> str:
        index = await self.index()
        if not index:
            raise ConnectorError("rejected", f"Index {self.options['index']} does not exist. Run: staff setup-memory")
        if not index.get("status", {}).get("ready"):
            raise ConnectorError("upstream", "The memory index is still starting.")
        stats = await self._call("POST", f"/indexes/{self.options['index']}/describe_index_stats", {})
        return f"{stats.get('totalVectorCount', 0)} memories stored"

    async def _embed(self, texts: list[str], input_type: str) -> list[list[float]]:
        data = await self._call("POST", "/embed", {
            "model": self.options["embed_model"], "inputs": [{"text": t} for t in texts],
            "parameters": {"input_type": input_type, "truncate": "END", "dimension": self.options["dimension"]}})
        return [item["values"] for item in data["data"]]

    async def search(self, text: str, namespace: str, limit: int = 5, where: dict | None = None) -> list[dict]:
        vector = (await self._embed([text], "query"))[0]
        body = {"vector": vector, "topK": limit, "includeMetadata": True, "namespace": namespace}
        if where:
            body["filter"] = where
        data = await self._call("POST", f"/indexes/{self.options['index']}/query", body)
        return [{"id": m["id"], "score": round(m["score"], 3), **m.get("metadata", {})}
                for m in data.get("matches", []) if m["score"] >= self.options["min_score"]]

    async def upsert(self, records: list[dict], namespace: str) -> int:
        vectors = await self._embed([r["text"] for r in records], "passage")
        data = await self._call("POST", f"/indexes/{self.options['index']}/vectors/upsert", {
            "namespace": namespace,
            "vectors": [{"id": r["id"], "values": v, "metadata": {**r["metadata"], "text": r["text"]}}
                        for r, v in zip(records, vectors, strict=True)]})
        return data.get("upsertedCount", len(records))

    def propose(self, package: Package) -> list[ProposedAction]:
        common = {"job_id": package.job_id, "created_at": package.created_at}
        research = [{"id": stable_id(f["sources"][0]["url"], f["title"]), "text": f"{f['title']}. {f['summary']}",
                     "metadata": {**common, "title": f["title"], "source": f["sources"][0]["url"],
                                  "category": "research", "confidence": f["confidence"]}}
                    for f in package.findings if f["verified"] and f["kind"] == "fact"]
        writing = [{"id": stable_id(d["text"]), "text": d["text"],
                    "metadata": {**common, "title": d["title"] or d["format"], "source": "approved-draft",
                                 "category": d["format"], "confidence": 1.0}}
                   for d in package.drafts if not d.get("flags")]
        count = len(research) + len(writing)
        if not count:
            return []
        return [ProposedAction(
            self.name, "upsert_memory", f"Pinecone / {self.options['index']}",
            f"Remember {len(research)} verified finding{'s' * (len(research) != 1)} and {len(writing)} approved draft{'s' * (len(writing) != 1)}",
            {"research": research, "writing": writing})]

    async def execute(self, action: dict) -> dict:
        if action["operation"] != "upsert_memory":
            return await super().execute(action)
        stored = 0
        for namespace in ("research", "writing"):
            if records := action["payload"][namespace]:
                stored += await self.upsert(records, namespace)
        return {"stored": stored, "index": self.options["index"]}
