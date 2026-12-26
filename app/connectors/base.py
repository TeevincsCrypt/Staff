"""What every connector adapter provides."""
from dataclasses import dataclass, field

from .gateway import ConnectorError, Gateway


@dataclass
class ProposedAction:
    """An external write. It only runs through the approval service."""
    connector: str
    operation: str
    target: str
    summary: str
    payload: dict


@dataclass
class Package:
    """Everything a finished job offers to delivery and memory connectors."""
    job_id: str
    title: str
    source: str
    created_at: str
    deliverables: list[dict]
    findings: list[dict] = field(default_factory=list)
    drafts: list[dict] = field(default_factory=list)


class Connector:
    def __init__(self, spec: dict, gateway: Gateway):
        self.spec, self.gateway = spec, gateway
        self.name, self.label = spec["name"], spec["label"]
        self.capability, self.match = spec["capability"], spec["match"]

    async def request(self, method: str, path: str, **kwargs):
        return await self.gateway.request(self.match, method, path, **kwargs)

    async def check(self) -> str:
        """Make one cheap real call and describe the result. Raise ConnectorError on failure."""
        raise NotImplementedError

    async def health(self) -> dict:
        base = {"name": self.name, "label": self.label, "capability": self.capability,
                "optional": self.spec.get("optional", False)}
        try:
            connection = await self.gateway.find(self.match, refresh=True)
            return {**base, "status": "connected", "detail": await self.check(),
                    "manage_url": connection.get("manage_url")}
        except ConnectorError as exc:
            status = {"unavailable": "not_connected", "restricted": "restricted"}.get(exc.kind, "error")
            return {**base, "status": status, "detail": str(exc)}

    # Connectors that write externally implement these two.
    def propose(self, package: Package) -> list[ProposedAction]:
        return []

    async def execute(self, action: dict) -> dict:
        raise ConnectorError("rejected", f"{self.label} has no action named {action['operation']}.")
