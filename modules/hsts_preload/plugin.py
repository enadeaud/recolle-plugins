"""Whether a domain is in the HTTPS-only list of the browsers. One request."""

import base64
import json
from urllib.parse import quote

HOST = "hstspreload.org"
KNOWN = {"preloaded", "pending", "rejected", "unknown"}


async def run(ctx):
    domain = ctx.input["key"]
    address = f"https://{HOST}/api/v2/status?domain={quote(domain)}"
    response, evidence = await ctx.http("GET", address, [["Accept", "application/json"]])
    if response["status"] != 200:
        raise ctx.failure("upstream_error", True, host=HOST, status=response["status"])
    try:
        answer = json.loads(base64.b64decode(response["body_base64"]))
        status = answer["status"]
    except (ValueError, KeyError, TypeError):
        ctx.unreadable(HOST, response)
        return
    if status not in KNOWN:
        ctx.unreadable(HOST, response)
        return
    if status != "unknown":  # "unknown": the domain is not in the list, nothing to show
        ctx.entity("domain", domain, evidence=[evidence], confidence=ctx.input["confidence"])
        ctx.entity(
            "hsts_status",
            domain,
            evidence=[evidence],
            attributes={"status": status},
            confidence=0.95,
        )
        ctx.relation(
            "has_hsts_status",
            ("domain", domain),
            ("hsts_status", domain),
            evidence=[evidence],
            confidence=0.95,
        )
    ctx.progress(1, 1)
