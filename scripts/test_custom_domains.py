"""Exercise domain setup with a fake Cloudflare API; no real credentials or network."""
import unittest

from ensure_custom_domains import ConfigurationError, DOMAINS, TARGET, configure

ACCOUNT = "a" * 32
ZONE_ID = "b" * 32


class FakeCloudflare:
    def __init__(self):
        self.project = {"name": "rangos-website", "production_branch": "master",
                        "subdomain": TARGET}
        self.zone = {"name": "rangos.org", "account": {"id": ACCOUNT},
                     "status": "active", "id": ZONE_ID}
        self.records = []
        self.domains = {}
        self.writes = []

    def list_all(self, path, parameters, per_page=100):
        if path == "/zones":
            return [self.zone]
        return [r for r in self.records if r["name"] == parameters["name.exact"]]

    def request(self, method, path, payload=None):
        if method == "POST":
            self.writes.append((path, payload.copy()))
            if path.endswith("/domains"):
                self.domains[payload["name"]] = {"name": payload["name"], "status": "pending"}
                return {"result": self.domains[payload["name"]]}
            self.records.append(payload.copy())
            return {"result": payload}
        if path.endswith("/domains"):
            return {"result": list(self.domains.values())}
        if "/domains/" in path:
            return {"result": self.domains[path.rsplit("/", 1)[1]]}
        return {"result": self.project}


class TestSetup(unittest.TestCase):
    def test_idempotent(self):
        api = FakeCloudflare()
        configure(api, ACCOUNT)
        self.assertEqual(len(api.writes), 4)
        self.assertEqual(set(api.domains), set(DOMAINS))
        self.assertEqual({r["content"] for r in api.records}, {TARGET})
        configure(api, ACCOUNT)
        self.assertEqual(len(api.writes), 4)

    def test_preserves_conflict_and_blocks_all_writes(self):
        api = FakeCloudflare()
        api.records.append({"name": DOMAINS[1], "type": "A", "content": "192.0.2.1"})
        with self.assertRaises(ConfigurationError):
            configure(api, ACCOUNT)
        self.assertEqual(api.writes, [])

    def test_same_account_and_active_zone_required(self):
        for zone in ({"account": {"id": "c" * 32}}, {"status": "pending"}):
            api = FakeCloudflare()
            api.zone.update(zone)
            with self.assertRaises(ConfigurationError):
                configure(api, ACCOUNT)
            self.assertEqual(api.writes, [])

    def test_rejects_unexpected_project(self):
        api = FakeCloudflare()
        api.project["subdomain"] = "other.pages.dev"
        with self.assertRaises(ConfigurationError):
            configure(api, ACCOUNT)
        self.assertEqual(api.writes, [])

    def test_preserves_existing_txt(self):
        api = FakeCloudflare()
        txt = {"name": DOMAINS[0], "type": "TXT", "content": "example"}
        api.records.append(txt)
        configure(api, ACCOUNT)
        self.assertIn(txt, api.records)


if __name__ == "__main__":
    unittest.main()
