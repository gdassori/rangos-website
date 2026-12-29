"""Attach only the Rang OS website domains without replacing DNS records."""
import json
import os
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API = "https://api.cloudflare.com/client/v4"
PROJECT = "rangos-website"
ZONE = "rangos.org"
DOMAINS = (ZONE, "www." + ZONE)
TARGET = PROJECT + ".pages.dev"
CONFLICTING_TYPES = {"A", "AAAA", "CNAME", "NS", "HTTPS", "SVCB"}


class ConfigurationError(Exception):
    pass


def normalized(value):
    return str(value).lower().rstrip(".")


class Cloudflare:
    def __init__(self, token):
        self.token = token

    def request(self, method, path, payload=None):
        request = Request(
            API + path,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers={"Authorization": "Bearer " + self.token,
                     "Content-Type": "application/json"},
            method=method,
        )
        try:
            with urlopen(request, timeout=30) as response:
                body = json.load(response)
        except HTTPError as error:
            try:
                codes = [str(item["code"]) for item in json.load(error).get("errors", [])
                         if isinstance(item, dict) and isinstance(item.get("code"), int)]
            except (ValueError, TypeError, AttributeError):
                codes = []
            safe_path = re.sub(r"[0-9a-fA-F]{32}", "[id]", path.split("?")[0])
            raise ConfigurationError(
                f"{method} {safe_path} failed: HTTP {error.code}; "
                f"Cloudflare error codes: {', '.join(codes) or 'unavailable'}"
            ) from None
        except (URLError, TimeoutError, ValueError):
            raise ConfigurationError(f"{method} Cloudflare request failed") from None
        if not isinstance(body, dict) or body.get("success") is not True:
            raise ConfigurationError(f"{method} Cloudflare request was rejected")
        return body

    def list_all(self, path, parameters, per_page=100):
        result = []
        for page in range(1, 21):
            query = urlencode({**parameters, "page": page, "per_page": per_page})
            response = self.request("GET", path + "?" + query)
            items = response.get("result")
            if not isinstance(items, list):
                raise ConfigurationError("Unexpected Cloudflare list response")
            result.extend(items)
            total_pages = (response.get("result_info") or {}).get("total_pages")
            if isinstance(total_pages, int):
                if page >= total_pages:
                    return result
            elif len(items) < per_page:
                return result
        raise ConfigurationError("Cloudflare pagination limit exceeded; refusing to modify DNS")


def dns_needs_create(records, name):
    relevant = [r for r in records if normalized(r.get("name")) == name
                and r.get("type") in CONFLICTING_TYPES]
    if not relevant:
        return True
    if (len(relevant) == 1 and relevant[0].get("type") == "CNAME"
            and normalized(relevant[0].get("content")) == TARGET):
        return False
    raise ConfigurationError(f"Existing conflicting DNS records for {name}; no records were replaced")


def configure(api, account):
    if not re.fullmatch(r"[0-9a-fA-F]{32}", account):
        raise ConfigurationError("Invalid Cloudflare account ID")
    project_path = f"/accounts/{account}/pages/projects/{PROJECT}"
    project = api.request("GET", project_path)["result"]
    if (project.get("name") != PROJECT or project.get("production_branch") != "master"
            or normalized(project.get("subdomain")) != TARGET or project.get("source")):
        raise ConfigurationError("Unexpected Pages project configuration; refusing domain changes")

    zones = api.list_all("/zones", {"name": ZONE, "account.id": account}, per_page=20)
    matches = [z for z in zones if normalized(z.get("name")) == ZONE
               and z.get("account", {}).get("id") == account]
    if len(matches) != 1 or matches[0].get("status") != "active":
        raise ConfigurationError("The exact rangos.org zone must be active in the Pages account")
    zone_id = matches[0].get("id", "")
    if not re.fullmatch(r"[0-9a-fA-F]{32}", zone_id):
        raise ConfigurationError("Invalid Cloudflare zone ID")
    dns_path = f"/zones/{zone_id}/dns_records"
    domains_path = project_path + "/domains"
    existing_domains = api.request("GET", domains_path).get("result")
    if not isinstance(existing_domains, list):
        raise ConfigurationError("Unexpected Pages domain list response")
    attached = {normalized(d.get("name")): d for d in existing_domains}

    # Inspect both names before any write. Existing unrelated records are preserved.
    for name in DOMAINS:
        records = api.list_all(dns_path, {"name.exact": name})
        dns_needs_create(records, name)

    for name in DOMAINS:
        if name not in attached:
            response = api.request("POST", domains_path, {"name": name})["result"]
            if normalized(response.get("name")) != name:
                raise ConfigurationError("Unexpected Pages custom domain result")
            print(f"Attached Pages domain: {name}")
        else:
            print(f"Pages domain already attached: {name}")
        # Recheck immediately before creation; never overwrite an existing DNS record.
        records = api.list_all(dns_path, {"name.exact": name})
        if dns_needs_create(records, name):
            api.request("POST", dns_path, {
                "type": "CNAME", "name": name, "content": TARGET,
                "proxied": True, "ttl": 1,
            })
            print(f"Created CNAME: {name} -> {TARGET}")
        else:
            print(f"Existing expected CNAME preserved: {name}")

    for name in DOMAINS:
        domain = api.request("GET", domains_path + "/" + name)["result"]
        print(f"Pages custom domain {name}: status={domain.get('status', 'unknown')}")


def main():
    account = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
    token = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    if not token:
        raise ConfigurationError("Cloudflare API token not configured")
    configure(Cloudflare(token), account)


if __name__ == "__main__":
    try:
        main()
    except ConfigurationError as error:
        sys.exit(str(error))
