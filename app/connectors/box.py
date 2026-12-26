"""File delivery to Box. Never overwrites: a name clash gets a new name."""
import hashlib
import json

from .base import Connector, Package, ProposedAction
from .gateway import ConnectorError


def split_name(filename: str) -> tuple[str, str]:
    stem, dot, ext = filename.rpartition(".")
    return (stem, dot + ext) if dot else (filename, "")


class Box(Connector):
    async def check(self) -> str:
        data = (await self.request("GET", "/2.0/folders/0/items?fields=id,name,type&limit=1", timeout=15)).json()
        return f"File storage is available ({data.get('total_count', 0)} items at the top level)"

    async def _folder(self, path: str) -> str:
        parent = "0"
        for name in path.strip("/").split("/"):
            parent = await self._child(parent, name)
        return parent

    async def _child(self, parent: str, name: str) -> str:
        offset = 0
        while True:
            page = (await self.request(
                "GET", f"/2.0/folders/{parent}/items?fields=id,name,type&limit=1000&offset={offset}", retries=1)).json()
            for item in page["entries"]:
                if item["type"] == "folder" and item["name"].lower() == name.lower():
                    return item["id"]
            offset += len(page["entries"])
            if not page["entries"] or offset >= page["total_count"]:
                break
        try:
            return (await self.request("POST", "/2.0/folders", json={"name": name, "parent": {"id": parent}})).json()["id"]
        except ConnectorError as exc:
            conflicts = self._conflicts(exc)
            if conflicts:  # Someone created it in between.
                return conflicts[0]["id"]
            raise

    @staticmethod
    def _conflicts(exc: ConnectorError) -> list[dict]:
        if exc.status != 409 or not isinstance(exc.body, dict):
            return []
        found = (exc.body.get("context_info") or {}).get("conflicts") or []
        return found if isinstance(found, list) else [found]

    async def upload(self, folder: str, filename: str, content: bytes, mime: str) -> dict:
        folder_id = await self._folder(folder)
        sha1 = hashlib.sha1(content).hexdigest()
        stem, ext = split_name(filename)
        for number in range(1, 6):
            name = filename if number == 1 else f"{stem} ({number}){ext}"
            try:
                # Box requires the attributes part before the file part.
                response = await self.request("POST", "/upload/files/content", files=[
                    ("attributes", (None, json.dumps({"name": name, "parent": {"id": folder_id}}))),
                    ("file", (name, content, mime))])
                entry = response.json()["entries"][0]
                return self._result(entry["id"], name, folder)
            except ConnectorError as exc:
                conflicts = self._conflicts(exc)
                if not conflicts:
                    raise
                if conflicts[0].get("sha1") == sha1:  # An earlier attempt already delivered this exact file.
                    return self._result(conflicts[0]["id"], name, folder)
        raise ConnectorError("rejected", f"Box already has five files named like {filename}.")

    @staticmethod
    def _result(file_id: str, name: str, folder: str) -> dict:
        return {"file_id": file_id, "name": name, "folder": folder, "url": f"https://app.box.com/file/{file_id}"}

    def propose(self, package: Package) -> list[ProposedAction]:
        folders = {"report": "STAFF/Research/Daily" if package.source == "schedule" else "STAFF/Research/Projects",
                   "content": "STAFF/Content/Approved", "audio": "STAFF/Audio/Briefings"}
        return [ProposedAction(
            self.name, "upload_file", f"Box / {folders[d['kind']]}", f"Save {d['filename']}",
            {"folder": folders[d["kind"]], "filename": d["filename"], "mime": d["mime"],
             "deliverable_id": d["id"], "content": d["content"], "encoding": d.get("encoding", "text")})
            for d in package.deliverables]

    async def execute(self, action: dict) -> dict:
        if action["operation"] != "upload_file":
            return await super().execute(action)
        p = action["payload"]
        content = bytes.fromhex(p["content"]) if p["encoding"] == "hex" else p["content"].encode()
        return await self.upload(p["folder"], p["filename"], content, p["mime"])
