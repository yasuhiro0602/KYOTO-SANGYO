#!/usr/bin/env python3
"""Deploy Kyoto Sangyo (京都産業生のミカタ) web assets to a Cloudflare
Worker (assets-only), following the proven sibling pattern
(deploy_shirayuri.py, 2026-12-27): assets-upload-session ->
assets/upload -> POST versions (settings read from the current live
version) -> POST deployments 100% -> workers.dev subdomain enable.

    python3 deploy_kyoto.py                     # dry-run plan (preview)
    python3 deploy_kyoto.py --preview --execute
    python3 deploy_kyoto.py --prod --execute

Account: Hyuhyu's account (same as sibling universities), workers.dev
subdomain sophianlife. Workers: kyoto-sangyo-no-mikata-preview /
kyoto-sangyo-no-mikata.

Change being deployed (2026-12-28): Sophia backend port + Guideline 1.2
body UI. Adds firebase-config.js (real values, project
kyoto-sangyo-no-mikata) and the Firebase module in index.html;
__KSU_LOCAL_ONLY stub removed; report/block/filter UI (master66 form)
added to the review body. All course data files byte-identical to the
2026-12-27 live set.

SAFETY
- Default DRY-RUN makes no network calls.
- --execute first probes an assets-upload-session; HTTP 401/403/429
  => stop before changing anything.
- Settings are read from the current live version and reused; the
  current live version id is fetched first and recorded as the manual
  rollback target. NO automatic rollback.
- Asset hash: sha256(raw bytes) hex [:32] (production-proven scheme).
  Correctness is verified by served content bytes (MD5) after deploy.
- The Cloudflare credential is attached via dynamic_credentials
  surrogate (allowed_hosts=api.cloudflare.com); never printed/stored.
"""
import base64
import hashlib
import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.request
import uuid

BASE = "https://api.cloudflare.com/client/v4"
HOSTS = ["api.cloudflare.com"]
PROVIDER = "custom.cloudflare"
ACCT = "abf2216f807caa3a3ab256e800f69e30"
ROOT = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(ROOT, "work", "deploy-src")
MESSAGE = ("Kyoto Sangyo defect-fix round (2026-12-31): intensive/"
           "on-demand (period 7) row rebuilt - courses are stacked one per "
           "row at a fixed 56px, the row grows by count and .tt-fill grows "
           "with it so period cells keep their size and the add button is "
           "always reachable; course identity unified on ksuCreditKey "
           "(same measure as credit counting) so a course split across "
           "several catalog codes renders once, is listed once in the add "
           "sheet, and unplaces as one. Course data byte-identical. "
           "Desk-verified (jsdom + real Chromium layout harness); "
           "device proof pending.")

ASSET_FILES = [
    "index.html", "firebase-config.js", "version.json",
    "categories.js", "courses-light.js",
    "courses-rich-1.js", "courses-rich-2.js", "courses-rich-3.js",
    "courses-rich-4.js", "courses-rich-5.js", "courses-rich-6.js",
    "plan-meta.js", "sw.js", "manifest.webmanifest", "splash.jpg",
    "privacy.html", "terms.html",
    "icons/icon-180.png", "icons/icon-192.png", "icons/icon-512.png",
]

FALLBACK_SETTINGS = {
    "compatibility_date": "2025-01-01",
    "compatibility_flags": [],
    "usage_model": "standard",
    "assets_config": {
        "html_handling": "auto-trailing-slash",
        "not_found_handling": "none",
        "serve_directly": True,
    },
}

VERIFY_PATHS = ["/" + p for p in ASSET_FILES if p not in
                ("index.html", "privacy.html", "terms.html")]
VERIFY_REDIRECT_PATHS = ["/privacy.html", "/terms.html"]
MARKERS = ["京都産業生のミカタ".encode(), b"firebase-config.js",
           b"rev-one-report", b"me-blocked-open"]


def stage_assets():
    if os.path.isdir(ASSETS_DIR):
        shutil.rmtree(ASSETS_DIR)
    for rel in ASSET_FILES:
        src = os.path.join(ROOT, rel)
        if not os.path.isfile(src):
            print(f"FAIL: asset {rel} missing in repo root.")
            return False
        dst = os.path.join(ASSETS_DIR, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
    return True


def ahash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:32]


def load_assets():
    out = {}
    for rel in ASSET_FILES:
        with open(os.path.join(ASSETS_DIR, rel), "rb") as fh:
            out["/" + rel] = fh.read()
    return dict(sorted(out.items()))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused")


def _surrogate(req):
    sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
    from dynamic_credentials import add_surrogate_to_request
    add_surrogate_to_request(req, PROVIDER, allowed_hosts=HOSTS)


def api_call(method, url, body_obj=None, bearer=None, raw_body=None,
             content_type=None):
    data = raw_body
    headers = {}
    if body_obj is not None:
        data = json.dumps(body_obj).encode()
        headers["Content-Type"] = "application/json"
    if content_type:
        headers["Content-Type"] = content_type
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    if bearer is not None:
        req.add_header("Authorization", f"Bearer {bearer}")
    else:
        _surrogate(req)
    opener = urllib.request.build_opener(NoRedirect())
    try:
        with opener.open(req, timeout=600) as resp:
            text = resp.read().decode("utf-8", "replace")
            try:
                return resp.status, json.loads(text)
            except ValueError:
                return resp.status, text
    except urllib.error.HTTPError as exc:
        text = exc.read().decode("utf-8", "replace")
        try:
            return exc.code, json.loads(text)
        except ValueError:
            return exc.code, text


def encode_multipart(parts):
    boundary = "----cfassets" + uuid.uuid4().hex
    out = []
    for name, ctype, body in parts:
        out.append(f"--{boundary}\r\n".encode())
        out.append(f'Content-Disposition: form-data; name="{name}"\r\n'.encode())
        if ctype:
            out.append(f"Content-Type: {ctype}\r\n".encode())
        out.append(b"\r\n")
        out.append(body)
        out.append(b"\r\n")
    out.append(f"--{boundary}--\r\n".encode())
    return boundary, b"".join(out)


def api_multipart(url, parts, bearer):
    boundary, body = encode_multipart(parts)
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    req.add_header("Authorization", f"Bearer {bearer}")
    opener = urllib.request.build_opener(NoRedirect())
    try:
        with opener.open(req, timeout=600) as resp:
            text = resp.read().decode("utf-8", "replace")
            try:
                return resp.status, json.loads(text)
            except ValueError:
                return resp.status, text
    except urllib.error.HTTPError as exc:
        text = exc.read().decode("utf-8", "replace")
        try:
            return exc.code, json.loads(text)
        except ValueError:
            return exc.code, text


def fetch_live(origin, path, follow=False):
    url = origin + path + f"?v={int(time.time())}"
    req = urllib.request.Request(url, headers={"User-Agent": "kyoto-deploy-verify"})
    opener = (urllib.request.build_opener() if follow
              else urllib.request.build_opener(NoRedirect()))
    try:
        with opener.open(req, timeout=120) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()
    except Exception as exc:
        return 0, str(exc).encode()


def verify_live(name, contents):
    origin = f"https://{name}.sophianlife.workers.dev"
    failures = []
    body = b""
    status = 0
    for attempt in range(1, 16):
        status, body = fetch_live(origin, "/")
        if status == 200 and hashlib.md5(body).hexdigest() == \
                hashlib.md5(contents["/index.html"]).hexdigest():
            break
        print(f"  index not live yet (attempt {attempt}, HTTP {status}); "
              "waiting 6s ...")
        time.sleep(6)
    else:
        return [f"GET / never served new index (last HTTP {status})"]
    print(f"  GET / 200, MD5 {hashlib.md5(body).hexdigest()} == deploy-src")
    for marker in MARKERS:
        if marker not in body:
            failures.append(f"GET / lacks marker {marker!r}")
    if b"__KSU_LOCAL_ONLY" in body:
        failures.append("GET / still contains __KSU_LOCAL_ONLY stub")
    for attempt in range(1, 4):
        asset_failures = _verify_assets(origin, contents)
        if not asset_failures:
            break
        if attempt < 3:
            print(f"  asset check attempt {attempt}: "
                  f"{len(asset_failures)} failing; waiting 6s ...")
            time.sleep(6)
    failures += asset_failures
    return failures


def _verify_assets(origin, contents):
    failures = []
    for path in VERIFY_PATHS:
        status, asset = fetch_live(origin, path)
        if status != 200:
            failures.append(f"GET {path} -> HTTP {status}")
        elif hashlib.md5(asset).hexdigest() != hashlib.md5(contents[path]).hexdigest():
            failures.append(f"GET {path} MD5 mismatch "
                            f"({len(asset)} B served vs {len(contents[path])} B local)")
        else:
            print(f"  GET {path} 200, {len(asset)} B, MD5 match")
    for path in VERIFY_REDIRECT_PATHS:
        status, asset = fetch_live(origin, path, follow=True)
        if status != 200:
            failures.append(f"GET {path} -> HTTP {status}")
        elif hashlib.md5(asset).hexdigest() != hashlib.md5(contents[path]).hexdigest():
            failures.append(f"GET {path} MD5 mismatch")
        else:
            print(f"  GET {path} 200 (redirect followed), {len(asset)} B, MD5 match")
    return failures


def current_live_version(name):
    status, resp = api_call(
        "GET", f"{BASE}/accounts/{ACCT}/workers/scripts/{name}/deployments")
    if status < 300 and isinstance(resp, dict) and resp.get("success"):
        deps = (resp.get("result") or {}).get("deployments") or []
        if deps:
            versions = deps[0].get("versions") or []
            if versions:
                return versions[0].get("version_id")
    return None


def read_live_settings(name, old_version):
    settings = {
        "compatibility_date": FALLBACK_SETTINGS["compatibility_date"],
        "compatibility_flags": list(FALLBACK_SETTINGS["compatibility_flags"]),
        "usage_model": FALLBACK_SETTINGS["usage_model"],
        "assets_config": dict(FALLBACK_SETTINGS["assets_config"]),
    }
    if old_version:
        status, resp = api_call(
            "GET", f"{BASE}/accounts/{ACCT}/workers/scripts/{name}/versions/{old_version}")
        if status < 300 and isinstance(resp, dict) and resp.get("success"):
            runtime = ((resp.get("result") or {}).get("resources") or {}).get(
                "script_runtime") or {}
            if runtime.get("compatibility_date"):
                settings["compatibility_date"] = runtime["compatibility_date"]
            if runtime.get("compatibility_flags") is not None:
                settings["compatibility_flags"] = runtime["compatibility_flags"]
            if runtime.get("usage_model"):
                settings["usage_model"] = runtime["usage_model"]
            print(f"  settings read from live version {old_version}: compat="
                  f"{settings['compatibility_date']}, usage={settings['usage_model']}")
            return settings
    print("  could not read live version settings; using recorded constants.")
    return settings


def execute(name, contents, manifest):
    old_version = current_live_version(name)
    print(f"  current live version (rollback target): {old_version}")
    by_hash = {manifest[p]: contents[p] for p in manifest}
    session_manifest = {p: {"hash": manifest[p], "size": len(contents[p])}
                        for p in manifest}
    session_url = (f"{BASE}/accounts/{ACCT}/workers/scripts/{name}"
                   f"/assets-upload-session")

    print("[1/6] Preflight: probing assets-upload-session ...")
    probe_manifest = {"/manifest.webmanifest": session_manifest["/manifest.webmanifest"]}
    status, resp = api_call("POST", session_url, {"manifest": probe_manifest})
    if status in (401, 403, 429):
        print(f"\nSTOP: assets-upload-session returned HTTP {status}. "
              "Nothing was changed.")
        return 2
    if status >= 300 or not (isinstance(resp, dict) and resp.get("success")):
        print(f"STOP: unexpected preflight response HTTP {status}: "
              f"{json.dumps(resp, ensure_ascii=False)[:800]}")
        return 2
    print("  session probe OK (session discarded). Proceeding.")

    print("[2/6] Opening upload session with the full manifest ...")
    status, resp = api_call("POST", session_url, {"manifest": session_manifest})
    if status in (401, 403, 429):
        print(f"STOP: upload session returned HTTP {status}. Nothing deployed.")
        return 2
    if status >= 300 or not (isinstance(resp, dict) and resp.get("success")):
        print(f"STOP: upload session failed HTTP {status}: "
              f"{json.dumps(resp, ensure_ascii=False)[:800]}")
        return 2
    result = resp["result"]
    jwt = result["jwt"]
    buckets = result.get("buckets") or []
    need = [h for b in buckets for h in b]
    print(f"  API needs {len(need)} asset(s): "
          f"{[p for p in manifest if manifest[p] in need]}")

    print("[3/6] Uploading assets ...")
    completion_jwt = jwt
    for i, bucket in enumerate(buckets, 1):
        parts = [(h, None, base64.b64encode(by_hash[h])) for h in bucket]
        print(f"  uploading bucket {i}/{len(buckets)} "
              f"({len(bucket)} asset(s), "
              f"{sum(len(by_hash[h]) for h in bucket)} B) ...")
        status, resp = api_multipart(
            f"{BASE}/accounts/{ACCT}/workers/assets/upload?base64=true",
            parts, bearer=jwt)
        if status >= 300 or not (isinstance(resp, dict) and resp.get("success")):
            print(f"STOP: bucket upload failed HTTP {status}: "
                  f"{json.dumps(resp, ensure_ascii=False)[:800]}")
            return 2
        if isinstance(resp.get("result"), dict) and resp["result"].get("jwt"):
            completion_jwt = resp["result"]["jwt"]
    print("  uploads complete.")

    print("[4/6] Creating version (settings from current live version) ...")
    settings = read_live_settings(name, old_version)
    metadata = {
        "assets": {"jwt": completion_jwt, "config": settings["assets_config"]},
        "bindings": [],
        "compatibility_date": settings["compatibility_date"],
        "compatibility_flags": settings["compatibility_flags"],
        "usage_model": settings["usage_model"],
        "annotations": {"workers/message": MESSAGE},
    }
    boundary = "----cfassets" + uuid.uuid4().hex
    body = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="metadata"\r\n'
        "Content-Type: application/json\r\n\r\n"
        + json.dumps(metadata)
        + f"\r\n--{boundary}--\r\n"
    ).encode()
    status, resp = api_call(
        "POST", f"{BASE}/accounts/{ACCT}/workers/scripts/{name}/versions",
        raw_body=body, content_type=f"multipart/form-data; boundary={boundary}")
    if status in (401, 403, 429):
        print(f"STOP: version create returned HTTP {status}.")
        return 2
    if status >= 300 or not (isinstance(resp, dict) and resp.get("success")):
        print(f"STOP: version create failed HTTP {status}: "
              f"{json.dumps(resp, ensure_ascii=False)[:1200]}")
        return 2
    new_version = resp["result"]["id"]
    print(f"  NEW VERSION: {new_version} (number {resp['result'].get('number')})")

    print("[5/6] Deploying at 100% + enabling workers.dev subdomain ...")
    status, resp = api_call(
        "POST", f"{BASE}/accounts/{ACCT}/workers/scripts/{name}/deployments",
        {"strategy": "percentage",
         "versions": [{"version_id": new_version, "percentage": 100}],
         "annotations": {"workers/message": MESSAGE}})
    if status >= 300 or not (isinstance(resp, dict) and resp.get("success")):
        print(f"STOP: deployment failed HTTP {status}: "
              f"{json.dumps(resp, ensure_ascii=False)[:800]}")
        return 2
    print(f"  deployment id: {(resp.get('result') or {}).get('id')}")
    status, resp = api_call(
        "POST", f"{BASE}/accounts/{ACCT}/workers/scripts/{name}/subdomain",
        {"enabled": True})
    print(f"  subdomain enable: HTTP {status} "
          f"success={isinstance(resp, dict) and resp.get('success')}")
    if status in (401, 403, 429):
        print("STOP: subdomain enable returned auth/rate error; version "
              "deployed but workers.dev route may not be enabled.")
        return 2

    print("[6/6] Verifying live site ...")
    failures = verify_live(name, contents)
    if failures:
        print("VERIFICATION FAILED:")
        for f in failures:
            print(f"  - {f}")
        print(f"NOT rolling back automatically. Manual rollback: redeploy "
              f"version {old_version} at 100%.")
        return 3
    print(f"DONE. https://{name}.sophianlife.workers.dev/ verified "
          f"(index MD5 {hashlib.md5(contents['/index.html']).hexdigest()}, "
          f"version {new_version}).")
    print(f"  Manual rollback if needed: redeploy {old_version} at 100%.")
    return 0


def main():
    if "--prod" in sys.argv and "--preview" in sys.argv:
        print("FAIL: pass only one of --preview / --prod.")
        return 1
    if not stage_assets():
        return 1
    prod = "--prod" in sys.argv
    name = "kyoto-sangyo-no-mikata" if prod else "kyoto-sangyo-no-mikata-preview"
    contents = load_assets()
    index = contents["/index.html"]
    index_md5 = hashlib.md5(index).hexdigest()
    for marker in MARKERS:
        if marker not in index:
            print(f"FAIL: deploy-src/index.html lacks marker {marker!r}.")
            return 1
    if b"__KSU_LOCAL_ONLY" in index:
        print("FAIL: deploy-src/index.html still has __KSU_LOCAL_ONLY stub.")
        return 1
    manifest = {p: ahash(b) for p, b in contents.items()}
    print("=" * 72)
    print(f"KYOTO SANGYO UPLOAD PLAN — deploy-src/ -> {name}")
    print(f"  Worker : {name} (account {ACCT})")
    print(f"  URL    : https://{name}.sophianlife.workers.dev/")
    print(f"  Index  : MD5 {index_md5} ({len(index)} B)")
    print(f"  Assets : {len(manifest)} files, "
          f"{sum(len(b) for b in contents.values())} B total")
    print("-" * 72)
    for p in sorted(manifest):
        print(f"  {p:30s} {manifest[p]} {len(contents[p]):>10} B")
    print("-" * 72)
    if "--execute" not in sys.argv:
        print("DRY-RUN. Pass --execute to deploy "
              f"({'--prod' if prod else '--preview'} target).")
        return 0
    return execute(name, contents, manifest)


if __name__ == "__main__":
    sys.exit(main())
