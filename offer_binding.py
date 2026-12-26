"""Compare an offer with a separate, previously reviewed register. No approval is granted."""
import csv
from hashlib import sha256
from io import StringIO
import json
import re

KEY = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}")
HEADER = "id job pool minor capacity eligible prior locked terms duty issuer until".split()
LABELS = "scope object quote quote_revision issuer unit clock duty price_basis".split()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def require(value, code):
    if not value:
        raise ValueError(code)


def verify(files, reference, at, mapping):
    """Values in the CSV remain strings to preserve exact identifiers and units."""
    offer = json.loads(files["offer.json"].decode("utf-8-sig"))
    policy = json.loads(files["policy.json"].decode("utf-8-sig"))
    require(reference["schema"] == "reviewed-offer/1" and reference["reviewed"] is True
            and KEY.fullmatch(reference["reviewer"]) and KEY.fullmatch(reference["revision"]), "REFERENCE")
    require(canonical(reference["offer"]) == canonical(offer), "OFFER_IDENTITY")
    require(set(offer) == {*LABELS, "schema", "valid_from", "valid_until", "option_revisions"}
            and offer["schema"] == "quote-scope/1" and all(KEY.fullmatch(offer[k]) for k in LABELS)
            and offer["issuer"].casefold() != reference["reviewer"].casefold(), "OFFER_SCOPE")
    require(offer["unit"] == "USD-cent" and offer["price_basis"] == "net-contribution"
            and type(offer["valid_from"]) is int and type(offer["valid_until"]) is int
            and 0 <= offer["valid_from"] <= at < offer["valid_until"], "OUTSIDE_VALIDITY")
    require(reference["mapping_sha256"] == mapping, "MAPPING_CHANGED")
    opts = csv.reader(StringIO(files["approvals.csv"].decode("utf-8-sig"), newline=""), strict=True)
    require(next(opts, []) == HEADER, "QUOTE_HEADERS")
    observed = {}
    for row in opts:
        require(len(row) == len(HEADER) and row[0] not in observed, "OPTION_ID")
        option = dict(zip(HEADER, row))
        require(option["terms"] == offer["quote_revision"] and option["issuer"] == offer["issuer"]
                and option["duty"] == offer["duty"] and int(option["until"]) >= offer["valid_until"],
                "OPTION_SCOPE")
        observed[row[0]] = option
    revisions = offer["option_revisions"]
    require(observed and set(observed) == set(revisions) and all(KEY.fullmatch(v) for v in revisions.values())
            and canonical(observed) == canonical(reference["options"]), "OPTION_SET_CHANGED")
    # The decision minute and the proposed delay are explicit scenario inputs.
    # Every other policy value including rights and price is fixed independently.
    current = policy["policy"].pop("now")
    delay = policy["policy"].pop("delay")
    allowed = reference["permitted_delays"]
    require(type(current) is int and current == at and type(delay) is int and type(allowed) is list
            and all(type(n) is int and n >= 0 for n in allowed) and delay in allowed
            and canonical(policy) == canonical(reference["policy"])
            and policy["policy"]["unit"] == offer["unit"]
            and min(policy["policy"][k]["until"] for k in ("standard", "premium")) == offer["valid_until"],
            "POLICY_CHANGED")
    identity = {k: offer[k] for k in ("scope", "object", "quote", "duty")}
    return dict(schema="offer-binding/1", state="BOUND", identity=identity,
                quote_revision=offer["quote_revision"], reviewed_revision=reference["revision"],
                task_key="terms-" + sha256(canonical(identity)).hexdigest()[:24],
                option_count=len(observed), options_sha256=sha256(canonical([observed, revisions])).hexdigest(),
                valid_until=offer["valid_until"], clock=offer["clock"], unit=offer["unit"],
                reply_at=current + delay, approval="NOT_GRANTED",
                provenance="separate operator-supplied reference")
