# smbsites - tenant hosting stack

Each small-business customer ("tenant") gets a site function behind the shared
REST API, a prefix in the content bucket, and rows in the leads table.

- `plan.json` - `terraform show -json` of the current plan (`planned_values` only)
- `pricing.json` - unit prices used by finance for the cost model
- `account.json` - account-level service quotas for the hosting account

## What we promise tenants

- A tenant's function can only read and write that tenant's own content and leads.
- A tenant can never cost us more than **$120 per calendar month**, whatever
  traffic (or attack) hits their site. Starter sites run with 512 MB, a 10 s
  timeout and 5 concurrent executions; each tenant has a `tenant-<id>` budget.

Current tenants: harbor-bakery, ironworks-gym, northside-dental.
