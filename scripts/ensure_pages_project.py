"""Verify the expected Pages project, creating it only on explicit dispatch."""

import json
import os
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

PROJECT = "rangos-website"
BRANCH = "master"


def credentials():
    account = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
    token = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    if not account or not token:
        raise SystemExit("Configure CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN in GitHub Actions secrets.")
    if not re.fullmatch(r"[a-fA-F0-9]{32}", account):
        raise SystemExit("CLOUDFLARE_ACCOUNT_ID must be a 32-character hexadecimal account ID.")
    return account, token


def request(base, token, method, suffix="", payload=None):
    req = Request(
        base + suffix,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method=method,
    )
    with urlopen(req, timeout=30) as response:
        result = json.load(response)
    if result.get("success") is not True:
        raise SystemExit("Cloudflare rejected the Pages request.")
    return result["result"]


def ensure():
    account, token = credentials()
    base = f"https://api.cloudflare.com/client/v4/accounts/{account}/pages/projects"
    try:
        project = request(base, token, "GET", f"/{PROJECT}")
    except HTTPError as error:
        if error.code != 404:
            raise
        if os.environ.get("INITIALIZE_PROJECT", "").lower() != "true":
            raise SystemExit("Pages project not found. Run the workflow manually with initialize_project enabled.")
        project = request(base, token, "POST", payload={"name": PROJECT, "production_branch": BRANCH})
    if project.get("name") != PROJECT or project.get("production_branch") != BRANCH:
        raise SystemExit("Unexpected project name or production branch; refusing deployment.")
    if project.get("source"):
        raise SystemExit("Project has a Git source. Use a Direct Upload project; refusing to change existing settings.")
    print(f"Pages project verified: {PROJECT} ({BRANCH})")


if __name__ == "__main__":
    try:
        ensure()
    except HTTPError as error:
        sys.exit(f"Cloudflare Pages API returned HTTP {error.code}. Verify the account and token permissions.")
    except URLError:
        sys.exit("Could not reach the Cloudflare Pages API.")
