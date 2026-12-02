from tenant_handoff import TenantHandoffService, TenantProvisionRequest


class RecordingInfrai:
    def __init__(self) -> None:
        self.calls: list[tuple[object, ...]] = []

    def create_bucket(self, name: str) -> dict:
        self.calls.append(("bucket", name))
        return {}

    def add_domain(self, domain: str) -> dict:
        self.calls.append(("domain", domain))
        return {"zone_id": "zone-clinic-7"}

    def upsert_cname(self, zone_id: str, name: str, content: str) -> dict:
        self.calls.append(("cname", zone_id, name, content))
        return {}

    def verify_dns_domain(self, domain: str) -> dict:
        self.calls.append(("dns-verify", domain))
        return {}

    def verify_mail_domain(self, domain: str) -> dict:
        self.calls.append(("mail-verify", domain))
        return {}

    def rotate_dkim(self, domain: str) -> dict:
        self.calls.append(("dkim", domain))
        return {}

    def presign_buyer_update(self, bucket: str, key: str) -> dict:
        self.calls.append(("presign", bucket, key))
        return {"url": "https://signed.example/receipt"}


def test_provision_routes_a_tenant_to_its_origin_and_returns_receipt_url() -> None:
    infrai = RecordingInfrai()
    request = TenantProvisionRequest(
        tenant_slug="north-clinic",
        marketplace_domain="market.example",
        origin_hostname="orders.market.example",
        asset_bucket="buyer-updates",
        buyer_receipt_key="orders/84/receipt.pdf",
    )

    result = TenantHandoffService(infrai).provision(request)

    assert result.hostname == "north-clinic.market.example"
    assert result.zone_id == "zone-clinic-7"
    assert result.buyer_update_url == "https://signed.example/receipt"
    assert ("cname", "zone-clinic-7", "north-clinic", "orders.market.example") in infrai.calls
    assert infrai.calls[-1] == ("presign", "buyer-updates", "orders/84/receipt.pdf")
