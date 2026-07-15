"""
VentureForge AI — IBM Cloud Object Storage Client
Wraps ibm_boto3 for knowledge base documents and blueprint export files.
"""
from __future__ import annotations

import asyncio
import io
import logging
from typing import Any

from backend.config import get_settings

logger = logging.getLogger(__name__)


class COSClient:
    """
    Async-friendly IBM COS client using ibm_boto3.
    The boto3-style SDK is synchronous; all calls are offloaded to a thread executor.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._api_key = settings.cos_api_key
        self._instance_crn = settings.cos_instance_crn
        self._endpoint = settings.cos_endpoint
        self._auth_endpoint = settings.cos_auth_endpoint
        self._kb_bucket = settings.cos_kb_bucket
        self._outputs_bucket = settings.cos_outputs_bucket
        self._s3: Any = None

    def _get_s3(self) -> Any:
        if self._s3 is None:
            import ibm_boto3
            from ibm_botocore.client import Config

            self._s3 = ibm_boto3.client(
                "s3",
                ibm_api_key_id=self._api_key,
                ibm_service_instance_id=self._instance_crn,
                ibm_auth_endpoint=self._auth_endpoint,
                config=Config(signature_version="oauth"),
                endpoint_url=self._endpoint,
            )
        return self._s3

    async def _run(self, fn, *args, **kwargs) -> Any:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, lambda: fn(*args, **kwargs))

    # ------------------------------------------------------------------
    # Core operations
    # ------------------------------------------------------------------

    async def upload_file(
        self,
        bucket: str,
        key: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ) -> str:
        """Upload bytes to COS. Returns the object key."""
        s3 = self._get_s3()
        await self._run(
            s3.upload_fileobj,
            io.BytesIO(data),
            bucket,
            key,
            ExtraArgs={"ContentType": content_type},
        )
        logger.debug("Uploaded %d bytes to cos://%s/%s", len(data), bucket, key)
        return key

    async def download_file(self, bucket: str, key: str) -> bytes:
        """Download an object from COS and return its bytes."""
        s3 = self._get_s3()
        buf = io.BytesIO()
        await self._run(s3.download_fileobj, bucket, key, buf)
        return buf.getvalue()

    async def get_presigned_url(
        self, bucket: str, key: str, expiry: int = 3600
    ) -> str:
        """Generate a pre-signed GET URL valid for `expiry` seconds."""
        s3 = self._get_s3()
        url = await self._run(
            s3.generate_presigned_url,
            "get_object",
            Params={"Bucket": bucket, "Key": key},
            ExpiresIn=expiry,
        )
        return url

    async def list_objects(self, bucket: str, prefix: str = "") -> list[str]:
        """Return a list of object keys matching the prefix."""
        s3 = self._get_s3()
        response = await self._run(s3.list_objects_v2, Bucket=bucket, Prefix=prefix)
        return [obj["Key"] for obj in response.get("Contents", [])]

    async def object_exists(self, bucket: str, key: str) -> bool:
        try:
            s3 = self._get_s3()
            await self._run(s3.head_object, Bucket=bucket, Key=key)
            return True
        except Exception:
            return False

    # ------------------------------------------------------------------
    # Convenience helpers for known bucket types
    # ------------------------------------------------------------------

    async def upload_blueprint(
        self, user_id: str, project_id: str, version: int, data: bytes
    ) -> str:
        key = f"blueprints/{user_id}/{project_id}/blueprint_v{version}.md"
        return await self.upload_file(self._outputs_bucket, key, data, "text/markdown")

    async def get_blueprint_url(
        self, user_id: str, project_id: str, version: int, expiry: int = 3600
    ) -> str:
        key = f"blueprints/{user_id}/{project_id}/blueprint_v{version}.md"
        return await self.get_presigned_url(self._outputs_bucket, key, expiry)

    # ------------------------------------------------------------------
    # Health
    # ------------------------------------------------------------------

    def health_check(self) -> bool:
        try:
            s3 = self._get_s3()
            s3.list_buckets()
            return True
        except Exception as exc:
            logger.warning("COS health check failed: %s", exc)
            return False


# ---------------------------------------------------------------------------
# Singleton factory
# ---------------------------------------------------------------------------

_cos_instance: COSClient | None = None


def get_cos_client() -> COSClient:
    global _cos_instance
    if _cos_instance is None:
        _cos_instance = COSClient()
    return _cos_instance
