"""python -m spr <package folder> [--key <public key file or key ID>]... [--buyer-key <public key file or key ID>]... [--consent] [--json]  |  python -m spr --vectors [--proposed] [<vectors.json>] [--json]

Without --key the result shows the package is consistent with the keys it carries: anyone can make a consistent
package with a key of their own. With the company's public key (from the company, not from the package), every seal
must be by that key or a key it handed over to. With --buyer-key, every buyer's intent in a merchant's package must be
sealed by that buyer key. With --vectors and no file, the vectors packed with this package run; with --proposed, the
vectors of RFCs still open for comment.

The consent rules (RFC 0002) are worked out from the sealed facts, and every payment that breaks one is listed by rule ID.
Exit code 0 when every check passes, 1 when a check fails, 2 when the command is wrong. With --consent, also 3 when the
package is intact but a payment breaks a consent rule; without it, a broken rule is listed and the code stays 0, since a
book may truthfully record a payment made outside its intent."""
import json
import os
import re
import sys

from . import run_vectors, verify_folder
from .format import RULES_NEEDING_AN_INTENT, consent_summary

args = sys.argv[1:]
as_json = "--json" in args
keys, buyers, rest, i = [], [], [], 0
while i < len(args):
    if args[i] in ("--key", "--buyer-key"):
        if i + 1 >= len(args):
            print(f"{args[i]} needs a public key file or a key ID")
            sys.exit(2)
        (keys if args[i] == "--key" else buyers).append(args[i + 1])
        i += 2
        continue
    if not args[i].startswith("--"):
        rest.append(args[i])
    i += 1
if "--vectors" in args:
    path = rest[0] if rest else os.path.join(os.path.dirname(__file__), "proposed.json" if "--proposed" in args else "vectors.json")
    if not os.path.exists(path):
        print(f"No test vectors at {path}; give the path to a vectors.json")
        sys.exit(2)
    with open(path, encoding="utf-8") as f:
        out = run_vectors(json.load(f))
else:
    if not rest:
        print(__doc__)
        sys.exit(2)
    def load(ks):
        got = []
        for k in ks:
            if re.fullmatch(r"ed25519:[0-9a-f]{16}", k):
                got.append(k)
            else:
                with open(k, encoding="utf-8") as f:
                    got.append(f.read())
        return got
    out = verify_folder(rest[0], load(keys), load(buyers))
if as_json:
    print(json.dumps(out, indent=2))
else:
    if "signers" in out:
        print(f"  Sealed by: {', '.join(out['signers']) or 'nothing sealed'}")
    for r in out["results"]:
        print(f"  {'PASS' if r['ok'] else 'FAIL'}  {r['what']}" + ("" if r["ok"] or not r["detail"] else f"\n        {r['detail']}"))
    trust = out.get("trust")
    tail = ("" if trust is None else
            " · NOT sealed by the company key you gave" if trust == "untrusted" else
            " · the package fails these checks" if out["failed"] else
            " · verified against the company key you gave" if trust == "expected-key" else
            " · consistency only: these checks use the keys inside the package; pass --key with the company's public key to check whose it is")
    print(f"\n{out['passed']} passed, {out['failed']} failed{tail}")
    consent = out.get("consent")
    if consent:
        # Listed, and counted on the last line, whatever the exit code.
        bare = set(consent.get("no_intent") or [])
        if consent["violations"] or consent["unverified"]:
            print("\n  Consent rules (RFC 0002, proposed)")
        for x in consent["violations"]:
            print(f"  BREAKS     rule {x['rule']} ({x['name']}): {x.get('record_id') or 'intent ' + str(x.get('intent_id'))}\n        {x['detail']}")
        for rid in consent.get("no_intent") or []:
            why = next((x["detail"] for x in consent["unverified"] if x.get("record_id") == rid), "")
            print(f"  NO INTENT  {rid}: rules {', '.join(RULES_NEEDING_AN_INTENT)} unsettled\n        {why}")
        for x in consent["unverified"]:
            if x.get("record_id") not in bare:
                print(f"  UNSETTLED  rule {x['rule']} ({x['name']}): {x['record_id']}\n        {x['detail']}")
        print(consent_summary(consent, "--consent" in args))
sys.exit(1 if out["failed"] else 3 if "--consent" in args and (out.get("consent") or {}).get("violations") else 0)
