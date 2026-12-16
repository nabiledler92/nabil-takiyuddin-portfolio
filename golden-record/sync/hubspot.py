"""A small HubSpot CRM client: just the calls the sync needs.

Paths are the v3 objects and properties API and the v4 associations API.
Batch calls take up to 100 inputs. Requests that hit the rate limit (100 per
10 seconds on a free account) or a server error are retried.
"""

from __future__ import annotations

import time

import requests

BASE = "https://api.hubapi.com"
BATCH = 100
# HubSpot-defined association types. From a company: 14 = child to parent company
# (seen from the child, HubSpot labels the other end "Parent Company").
# From a contact: 1 = its primary company, which HubSpot otherwise guesses from the email domain.
CHILD_TO_PARENT = 14
PRIMARY_COMPANY = 1


class HubSpotError(RuntimeError):
    pass


class HubSpot:
    def __init__(self, token: str, session: requests.Session | None = None):
        self.s = session or requests.Session()
        self.s.headers.update({"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
        self.calls = 0

    def call(self, method: str, path: str, body=None, ok=(200, 201, 204, 207)) -> dict:
        for attempt in range(6):
            r = self.s.request(method, BASE + path, json=body, timeout=60)
            self.calls += 1
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(float(r.headers.get("Retry-After", 0)) or 2 ** attempt)
                continue
            if r.status_code not in ok:
                # the body names the bad property or input; it never holds the token
                raise HubSpotError(f"{method} {path}: {r.status_code} {r.text[:500]}")
            return r.json() if r.content else {}
        raise HubSpotError(f"{method} {path}: still rate-limited after retries")

    # --- properties ------------------------------------------------------------
    def ensure_property(self, object_type: str, spec: dict, options: list[dict]) -> bool:
        """Create the property if it is missing. Returns True if it was created."""
        r = self.s.get(f"{BASE}/crm/v3/properties/{object_type}/{spec['name']}", timeout=60)
        self.calls += 1
        if r.status_code == 200:
            existing = r.json()
            if spec.get("hasUniqueValue") and not existing.get("hasUniqueValue"):
                raise HubSpotError(f"{object_type}.{spec['name']} exists but is not unique; "
                                   "delete it in HubSpot and run again")
            return False
        if r.status_code != 404:
            raise HubSpotError(f"reading property {object_type}.{spec['name']}: {r.status_code} {r.text[:300]}")
        group = "companyinformation" if object_type == "companies" else "contactinformation"
        body = {"groupName": group, **spec}
        if spec["type"] == "bool":
            body["options"] = options
        self.call("POST", f"/crm/v3/properties/{object_type}", body)
        return True

    # --- records -----------------------------------------------------------------
    def read(self, object_type: str, golden_ids: list[str], properties: list[str]) -> dict[str, dict]:
        """golden_id -> {"id": HubSpot id, "properties": {...}} for the records that exist."""
        found = {}
        for i in range(0, len(golden_ids), BATCH):
            chunk = golden_ids[i:i + BATCH]
            r = self.call("POST", f"/crm/v3/objects/{object_type}/batch/read",
                          {"idProperty": "golden_id", "properties": properties + ["golden_id"],
                           "inputs": [{"id": g} for g in chunk]})
            for rec in r.get("results", []):
                found[rec["properties"]["golden_id"]] = {"id": rec["id"], "properties": rec["properties"]}
        return found

    def upsert(self, object_type: str, records: list[dict]) -> list[dict]:
        """Create or update by golden_id. Returns HubSpot's results."""
        results = []
        for i in range(0, len(records), BATCH):
            chunk = records[i:i + BATCH]
            r = self.call("POST", f"/crm/v3/objects/{object_type}/batch/upsert",
                          {"inputs": [{"idProperty": "golden_id", "id": rec["golden_id"],
                                       "properties": {k: ("" if v is None else v) for k, v in rec.items()}}
                                      for rec in chunk]})
            if r.get("numErrors"):
                raise HubSpotError(f"upsert {object_type}: {r['numErrors']} errors, first: {r['errors'][0]}")
            results += r.get("results", [])
        return results

    # --- associations --------------------------------------------------------------
    def read_links(self, from_type: str, to_type: str, ids: list[str]) -> dict[str, list[dict]]:
        """HubSpot id -> [{"toObjectId", "associationTypes": [...]}]."""
        out: dict[str, list[dict]] = {}
        for i in range(0, len(ids), BATCH * 10):
            r = self.call("POST", f"/crm/v4/associations/{from_type}/{to_type}/batch/read",
                          {"inputs": [{"id": x} for x in ids[i:i + BATCH * 10]]})
            for res in r.get("results", []):
                out[str(res["from"]["id"])] = res.get("to", [])
        return out

    def link_default(self, from_type: str, to_type: str, pairs: list[tuple[str, str]]) -> None:
        for i in range(0, len(pairs), BATCH):
            self.call("POST", f"/crm/v4/associations/{from_type}/{to_type}/batch/associate/default",
                      {"inputs": [{"from": {"id": a}, "to": {"id": b}} for a, b in pairs[i:i + BATCH]]})

    def link_labelled(self, from_type: str, to_type: str, pairs: list[tuple[str, str]], type_id: int) -> None:
        for i in range(0, len(pairs), BATCH):
            self.call("POST", f"/crm/v4/associations/{from_type}/{to_type}/batch/create",
                      {"inputs": [{"from": {"id": a}, "to": {"id": b},
                                   "types": [{"associationCategory": "HUBSPOT_DEFINED", "associationTypeId": type_id}]}
                                  for a, b in pairs[i:i + BATCH]]})
