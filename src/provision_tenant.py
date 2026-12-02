"""Executable request for an order handoff hostname."""

from __future__ import annotations

import json
import os

from tenant_handoff import InfraiClient, TenantHandoffService, TenantProvisionRequest


def main() -> None:
    request = TenantProvisionRequest(
        tenant_slug=os.environ["TENANT_SLUG"],
        marketplace_domain=os.environ["MARKETPLACE_DOMAIN"],
        origin_hostname=os.environ["TENANT_ORIGIN_HOSTNAME"],
        asset_bucket=os.environ["TENANT_ASSET_BUCKET"],
        buyer_receipt_key=os.environ["BUYER_RECEIPT_KEY"],
    )
    result = TenantHandoffService(InfraiClient.from_environment()).provision(request)
    print(json.dumps(result.__dict__, indent=2))


if __name__ == "__main__":
    main()
