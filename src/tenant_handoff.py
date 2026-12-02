"""Tenant hostname provisioning for a privacy-conscious marketplace."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any

import requests


BASE_URL = "https://api.infrai.cc/v1"


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: dict[str, Any], status_code: int) -> None:
        super().__init__(f"{code} ({status_code})")
        self.code = code
        self.detail = detail
        self.status_code = status_code


@dataclass(frozen=True)
class TenantProvisionRequest:
    tenant_slug: str
    marketplace_domain: str
    origin_hostname: str
    asset_bucket: str
    buyer_receipt_key: str

    def hostname(self) -> str:
        return f"{self.tenant_slug}.{self.marketplace_domain}"


@dataclass(frozen=True)
class TenantProvisionResult:
    hostname: str
    zone_id: str
    buyer_update_url: str


class InfraiClient:
    """Small REST client that decodes the Infrai envelope before status handling."""

    def __init__(self, api_key: str, session: requests.Session | None = None) -> None:
        self.api_key = api_key
        self.session = session or requests.Session()

    @classmethod
    def from_environment(cls) -> "InfraiClient":
        return cls(os.environ["INFRAI_API_KEY"])

    def call(
        self,
        method: str,
        path: str,
        *,
        body: dict[str, Any] | None = None,
        query: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        for attempt in range(3):
            response = self.session.request(
                method=method,
                url=f"{BASE_URL}{path}",
                json=body,
                params=query,
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=20,
            )
            envelope = response.json()
            if envelope.get("ok"):
                return envelope.get("data", {})
            error = envelope.get("error") or {}
            if response.status_code == 429 and attempt < 2:
                retry_after = response.headers.get("Retry-After")
                delay = float(retry_after) if retry_after else 2**attempt
                time.sleep(delay)
                continue
            raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, response.status_code)
        raise RuntimeError("retry loop exhausted")

    def create_bucket(self, name: str) -> dict[str, Any]:
        return self.call("POST", "/storage/bucket/create", body={"name": name})

    def add_domain(self, domain: str) -> dict[str, Any]:
        return self.call("POST", "/dns/domain/add", body={"domain": domain})

    def upsert_cname(self, zone_id: str, name: str, content: str) -> dict[str, Any]:
        return self.call(
            "PUT",
            "/dns/record/upsert",
            body={"zone_id": zone_id, "record_type": "CNAME", "name": name, "content": content},
        )

    def verify_dns_domain(self, domain: str) -> dict[str, Any]:
        return self.call("POST", "/dns/domain/verify", body={"domain": domain})

    def verify_mail_domain(self, domain: str) -> dict[str, Any]:
        return self.call("POST", "/email/domain/verify", body={"domain": domain})

    def rotate_dkim(self, domain: str) -> dict[str, Any]:
        return self.call("POST", f"/email/domain/rotate_dkim/{domain}")

    def presign_buyer_update(self, bucket: str, key: str) -> dict[str, Any]:
        return self.call(
            "POST",
            f"/storage/object/presign/{bucket}/{key}",
            body={"op": "get", "expires_seconds": 900, "response_disposition": "attachment"},
        )


class TenantHandoffService:
    def __init__(self, infrai: InfraiClient) -> None:
        self.infrai = infrai

    def provision(self, request: TenantProvisionRequest) -> TenantProvisionResult:
        """Create the tenant route, then issue a short buyer-facing receipt URL."""
        self.infrai.create_bucket(request.asset_bucket)
        domain = self.infrai.add_domain(request.marketplace_domain)
        zone_id = str(domain["zone_id"])
        self.infrai.upsert_cname(zone_id, request.tenant_slug, request.origin_hostname)
        self.infrai.verify_dns_domain(request.marketplace_domain)
        self.infrai.verify_mail_domain(request.marketplace_domain)
        self.infrai.rotate_dkim(request.marketplace_domain)
        signed = self.infrai.presign_buyer_update(request.asset_bucket, request.buyer_receipt_key)
        return TenantProvisionResult(
            hostname=request.hostname(),
            zone_id=zone_id,
            buyer_update_url=str(signed["url"]),
        )
