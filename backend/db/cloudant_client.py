"""
VentureForge AI — IBM Cloudant Client
Wraps the ibmcloudant SDK for users, projects, and agent_run documents.
All blocking SDK calls are offloaded to a thread executor.
"""
from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from backend.config import get_settings

logger = logging.getLogger(__name__)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class CloudantClient:
    """
    Async-friendly wrapper around IBM Cloudant.

    The ibmcloudant SDK is synchronous; every call is wrapped in
    asyncio.get_event_loop().run_in_executor to avoid blocking.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._url = settings.cloudant_url
        self._apikey = settings.cloudant_apikey
        self._db_users = settings.cloudant_db_users
        self._db_projects = settings.cloudant_db_projects
        self._db_agent_runs = settings.cloudant_db_agent_runs
        self._client: Any = None
        self._is_local = (
            not self._url
            or "your-account" in self._url
            or not self._apikey
            or "your-cloudant" in self._apikey
        )
        if self._is_local:
            logger.info("CloudantClient initialized in LOCAL FALLBACK mode (data/cloudant_db.json)")

    def _load_local_data(self) -> dict:
        import json
        from pathlib import Path
        
        path = Path("data/cloudant_db.json")
        if not path.parent.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            
        if not path.exists():
            default_data = {
                self._db_users: {},
                self._db_projects: {},
                self._db_agent_runs: {}
            }
            with open(path, "w", encoding="utf-8") as f:
                json.dump(default_data, f, indent=2)
            return default_data
            
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {
                self._db_users: {},
                self._db_projects: {},
                self._db_agent_runs: {}
            }

    def _save_local_data(self, data: dict) -> None:
        import json
        from pathlib import Path
        path = Path("data/cloudant_db.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def _match_selector(self, doc: dict, selector: dict) -> bool:
        for k, v in selector.items():
            if isinstance(v, dict):
                if "$ne" in v:
                    if doc.get(k) == v["$ne"]:
                        return False
                elif "$eq" in v:
                    if doc.get(k) != v["$eq"]:
                        return False
            else:
                if doc.get(k) != v:
                    return False
        return True

    def _get_client(self) -> Any:
        if self._is_local:
            return None
        if self._client is None:
            from ibmcloudant.cloudant_v1 import CloudantV1
            from ibm_cloud_sdk_core.authenticators import IAMAuthenticator

            authenticator = IAMAuthenticator(self._apikey)
            client = CloudantV1(authenticator=authenticator)
            client.set_service_url(self._url)
            self._client = client
        return self._client

    async def _run(self, fn, *args, **kwargs) -> Any:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, lambda: fn(*args, **kwargs))

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _get_doc(self, db: str, doc_id: str) -> dict | None:
        if self._is_local:
            data = self._load_local_data()
            return data.get(db, {}).get(doc_id)
        try:
            client = self._get_client()
            response = await self._run(client.get_document, db=db, doc_id=doc_id)
            return response.get_result()
        except Exception as exc:
            if "not_found" in str(exc).lower() or "404" in str(exc):
                return None
            raise

    async def _create_doc(self, db: str, doc: dict) -> str:
        if self._is_local:
            data = self._load_local_data()
            doc_id = doc.get("_id") or f"{db}_{uuid.uuid4().hex}"
            doc["_id"] = doc_id
            if db not in data:
                data[db] = {}
            data[db][doc_id] = doc
            self._save_local_data(data)
            return doc_id
        client = self._get_client()
        response = await self._run(client.post_document, db=db, document=doc)
        result = response.get_result()
        return result["id"]

    async def _update_doc(self, db: str, doc_id: str, updates: dict) -> None:
        if self._is_local:
            data = self._load_local_data()
            existing = data.get(db, {}).get(doc_id)
            if existing is None:
                raise ValueError(f"Document {doc_id} not found in {db}")
            existing.update(updates)
            existing["updated_at"] = _now_iso()
            data[db][doc_id] = existing
            self._save_local_data(data)
            return
        existing = await self._get_doc(db, doc_id)
        if existing is None:
            raise ValueError(f"Document {doc_id} not found in {db}")
        existing.update(updates)
        existing["updated_at"] = _now_iso()
        client = self._get_client()
        await self._run(client.put_document, db=db, doc_id=doc_id, document=existing)

    async def _query_docs(self, db: str, selector: dict, fields: list[str] | None = None) -> list[dict]:
        """Use Cloudant Query (Mango) to find documents by selector."""
        if self._is_local:
            data = self._load_local_data()
            db_docs = data.get(db, {}).values()
            matched = [doc for doc in db_docs if self._match_selector(doc, selector)]
            if fields:
                matched = [{k: doc[k] for k in fields if k in doc} for doc in matched]
            return matched
        client = self._get_client()
        query: dict[str, Any] = {"selector": selector, "limit": 200}
        if fields:
            query["fields"] = fields
        response = await self._run(client.post_find, db=db, selector=selector, limit=200)
        result = response.get_result()
        return result.get("docs", [])

    # ------------------------------------------------------------------
    # Users
    # ------------------------------------------------------------------

    async def get_user(self, user_id: str) -> dict | None:
        return await self._get_doc(self._db_users, user_id)

    async def create_user(self, user_data: dict) -> str:
        doc = {
            "_id": f"user_{uuid.uuid4().hex}",
            "created_at": _now_iso(),
            "updated_at": _now_iso(),
            "plan": "lite",
            "project_ids": [],
            **user_data,
        }
        return await self._create_doc(self._db_users, doc)

    async def update_user(self, user_id: str, updates: dict) -> None:
        await self._update_doc(self._db_users, user_id, updates)

    async def find_user_by_email(self, email: str) -> dict | None:
        docs = await self._query_docs(self._db_users, {"email": email})
        return docs[0] if docs else None

    # ------------------------------------------------------------------
    # Projects
    # ------------------------------------------------------------------

    async def get_project(self, project_id: str) -> dict | None:
        return await self._get_doc(self._db_projects, project_id)

    async def list_projects_for_user(self, user_id: str) -> list[dict]:
        return await self._query_docs(
            self._db_projects,
            {"user_id": user_id, "status": {"$ne": "deleted"}},
        )

    async def create_project(self, project_data: dict) -> str:
        doc = {
            "_id": f"project_{uuid.uuid4().hex}",
            "created_at": _now_iso(),
            "updated_at": _now_iso(),
            "status": "draft",
            "blueprint_versions": [],
            "conversation_summary": "",
            "user_preferences": {},
            **project_data,
        }
        return await self._create_doc(self._db_projects, doc)

    async def update_project(self, project_id: str, updates: dict) -> None:
        await self._update_doc(self._db_projects, project_id, updates)

    async def delete_project(self, project_id: str) -> None:
        await self._update_doc(self._db_projects, project_id, {"status": "archived"})

    # ------------------------------------------------------------------
    # Agent Runs
    # ------------------------------------------------------------------

    async def create_agent_run(self, run_data: dict) -> str:
        doc = {
            "_id": f"run_{uuid.uuid4().hex}",
            "started_at": _now_iso(),
            "status": "pending",
            **run_data,
        }
        return await self._create_doc(self._db_agent_runs, doc)

    async def update_agent_run(self, run_id: str, updates: dict) -> None:
        await self._update_doc(self._db_agent_runs, run_id, updates)

    async def get_runs_for_project(self, project_id: str) -> list[dict]:
        return await self._query_docs(self._db_agent_runs, {"project_id": project_id})

    # ------------------------------------------------------------------
    # Health
    # ------------------------------------------------------------------

    async def health_check(self) -> bool:
        if self._is_local:
            return True
        try:
            client = self._get_client()
            await self._run(client.get_server_information)
            return True
        except Exception as exc:
            logger.warning("Cloudant health check failed: %s", exc)
            return False


# ---------------------------------------------------------------------------
# Singleton factory
# ---------------------------------------------------------------------------

_cloudant_instance: CloudantClient | None = None


def get_cloudant_client() -> CloudantClient:
    global _cloudant_instance
    if _cloudant_instance is None:
        _cloudant_instance = CloudantClient()
    return _cloudant_instance
