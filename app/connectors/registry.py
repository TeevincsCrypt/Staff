"""Loads adapters listed in config/connectors.yaml. Nothing else knows partner names."""
import asyncio
from importlib import import_module

from .. import config
from .base import Connector, Package, ProposedAction
from .gateway import ConnectorError, Gateway


class Registry:
    def __init__(self, role: str, gateway: Gateway | None = None, mode: str | None = None):
        self.mode = mode or config.mode()
        self.connectors: dict[str, Connector] = {}
        gateway = gateway or Gateway()
        for spec in config.load_yaml("connectors")["connectors"]:
            if role not in spec["roles"]:
                continue
            path = f"app.connectors.demo:{spec['name'].title()}Demo" if self.mode == "demo" else spec["adapter"]
            module, name = path.split(":")
            adapter = getattr(import_module(module), name, None)
            if adapter:
                self.connectors[spec["name"]] = adapter(spec, gateway)

    def get(self, name: str) -> Connector:
        if name not in self.connectors:
            raise ConnectorError("unavailable", f"No connector named {name} for this role.")
        return self.connectors[name]

    def capability(self, capability: str) -> Connector:
        for connector in self.connectors.values():
            if connector.capability == capability:
                return connector
        raise ConnectorError("unavailable", f"No {capability} connector is configured for this role.")

    async def health(self) -> list[dict]:
        return list(await asyncio.gather(*(c.health() for c in self.connectors.values())))

    def propose(self, package: Package) -> list[ProposedAction]:
        return [action for c in self.connectors.values() for action in c.propose(package)]
