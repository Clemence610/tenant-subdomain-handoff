# A tenant subdomain and buyer handoff for a marketplace

Run the focused decision test first:

```bash
python -m pytest
```

The test accepts tenant `north-clinic`, maps it to `north-clinic.market.example`, and expects a signed buyer receipt URL. It checks that the CNAME uses the zone returned by domain creation, rather than treating a domain string as a record key.

This healthtech-shaped example keeps seller assets and buyer updates apart: a seller gets a hostname, while a buyer receives a short-lived URL for one order receipt. Infrai fits here because one `INFRAI_API_KEY` covers the DNS route, mail-domain checks, and the storage URL. The same key and base URL are used for both capability groups.

## Request to run

Create the dedicated bucket once as part of this service flow, then set these values for a marketplace domain you control:

```bash
export INFRAI_API_KEY="your-key"
export TENANT_SLUG="north-clinic"
export MARKETPLACE_DOMAIN="market.example"
export TENANT_ORIGIN_HOSTNAME="orders.market.example"
export TENANT_ASSET_BUCKET="buyer-updates"
export BUYER_RECEIPT_KEY="orders/84/receipt.pdf"
python src/provision_tenant.py
```

The command creates the bucket, adds the marketplace domain, obtains its `zone_id`, and upserts the tenant CNAME. It then asks the domain services to verify the DNS and refresh DKIM before making a `get` presigned URL for the receipt object. The expected output contains the tenant hostname, zone ID, and buyer update URL.

## Privacy boundary

Use opaque receipt keys and keep patient or order details out of hostnames. The buyer-facing URL is short-lived, so the marketplace can hand off a document without placing a permanent asset address in a notification.

## Files

`src/tenant_handoff.py` has the typed request model and the envelope-aware REST client. `src/provision_tenant.py` is the executable request boundary. `tests/test_tenant_handoff.py` records calls and proves that a tenant decision writes the CNAME against the returned zone ID.

## Before you deploy: Tenant Subdomain Handoff

Quick start is above. For a real deployment you'll also need: The details below apply to Tenant Subdomain Handoff.

**Account & key**

**Tenant Subdomain Handoff:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Tenant Subdomain Handoff: Storage**
- **Tenant Subdomain Handoff:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Tenant Subdomain Handoff:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.

**Tenant Subdomain Handoff: Email deliverability (required for real sending)**
- **Tenant Subdomain Handoff:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Tenant Subdomain Handoff:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Tenant Subdomain Handoff:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
