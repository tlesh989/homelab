#!/usr/bin/env python3
"""Write status.json for the bakery status page (homelab-o5cc.2).

Asks UniFi which network devices are online and which clients are connected, then writes
one plain-language value per group ("ok" or what is wrong) plus a timestamp. Uptime Kuma
checks each value. Usage: bakery-status CONFIG.json | bakery-status --test
"""
import http.client
import json
import os
import signal
import ssl
import sys
import time
import urllib.error
import urllib.request

UNREACHABLE = "unknown: can't reach the UniFi router"
FAILED = "unknown: UniFi check failed, text Tommy"


def fetch_all(api, key, path, deadline, ctx=None):
    """GET every page of an Integration API list endpoint, giving up at `deadline` (monotonic)."""
    items, offset = [], 0
    while True:
        left = deadline - time.monotonic()
        if left <= 1:
            raise TimeoutError("UniFi too slow: collection deadline passed")
        req = urllib.request.Request(
            f"{api}/{path}?limit=200&offset={offset}",
            headers={"X-API-KEY": key, "Accept": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=min(20, left), context=ctx) as resp:
            page = json.load(resp)
        items += page["data"]
        offset += len(page["data"])
        if not page["data"] or offset >= page["totalCount"]:
            return items


def group_status(expected, connected, all_off_ok=False):
    """expected: {mac: label}; connected: set of lower-case MACs.

    all_off_ok: every device missing means they're switched off (Chromecasts lose power with the TVs).
    """
    missing = [label for mac, label in expected.items() if mac.lower() not in connected]
    if not missing or (all_off_ok and len(missing) == len(expected)):
        return "ok"
    return f"{len(expected) - len(missing)} of {len(expected)} connected, missing: {', '.join(missing)}"


def device_status(expected, connected, all_off_ok=False):
    """Like group_status, but one value per device label, for groups with a monitor per device."""
    all_off = all_off_ok and not any(mac.lower() in connected for mac in expected)
    return {label: "ok" if all_off or mac.lower() in connected else "not connected" for mac, label in expected.items()}


def gear_status(devices):
    offline = [d.get("name", "?") for d in devices if d.get("state") != "ONLINE"]
    if not devices:
        return "unknown: UniFi listed no network devices"
    return "ok" if not offline else f"offline: {', '.join(offline)}"


def build(cfg, devices, clients, error=UNREACHABLE):
    split = cfg.get("split", [])
    if devices is None:
        status = {name: {label: error for label in exp.values()} if name in split else error
                  for name, exp in cfg["groups"].items()}
        status["network"] = error
    else:
        connected = {c["macAddress"].lower() for c in clients if c.get("macAddress")}
        off_ok = cfg.get("all_off_ok", [])
        status = {name: (device_status if name in split else group_status)(exp, connected, name in off_ok)
                  for name, exp in cfg["groups"].items()}
        status["network"] = gear_status(devices)
    status["updated"] = int(time.time() * 1000)
    return status


def self_test():
    assert group_status({"AA:bb": "TV"}, {"aa:bb"}) == "ok"
    assert group_status({"aa:bb": "TV", "cc:dd": "Sonos"}, {"aa:bb"}) == "1 of 2 connected, missing: Sonos"
    two = {"aa:bb": "CC1", "cc:dd": "CC2"}
    assert group_status(two, set(), all_off_ok=True) == "ok"
    assert group_status(two, {"aa:bb"}, all_off_ok=True) == "1 of 2 connected, missing: CC2"
    assert group_status(two, set()) == "0 of 2 connected, missing: CC1, CC2"
    assert gear_status([{"name": "AP", "state": "ONLINE"}]) == "ok"
    assert gear_status([{"name": "AP", "state": "OFFLINE"}]) == "offline: AP"
    assert gear_status([]).startswith("unknown")
    assert gear_status([{"name": "AP"}]) == "offline: AP"
    ok = build({"groups": {"tvs": {"aa:bb": "TV"}}}, [{"name": "AP", "state": "ONLINE"}], [{"id": "vpn"}, {"macAddress": "AA:BB"}])
    assert ok["tvs"] == "ok" and ok["network"] == "ok"
    off = build({"groups": {"tvs": two, "pos": {"ee:ff": "Reader"}}, "all_off_ok": ["tvs"]}, [], [])
    assert off["tvs"] == "ok" and off["pos"].startswith("0 of 1")
    assert build({"groups": {"tvs": {}}}, None, None, FAILED)["tvs"] == FAILED
    assert device_status(two, {"aa:bb"}) == {"CC1": "ok", "CC2": "not connected"}
    assert device_status(two, set(), all_off_ok=True) == {"CC1": "ok", "CC2": "ok"}
    assert device_status(two, {"aa:bb"}, all_off_ok=True) == {"CC1": "ok", "CC2": "not connected"}
    split = {"groups": {"pos": {"ee:ff": "Reader"}}, "split": ["pos"]}
    assert build(split, [{"name": "AP", "state": "ONLINE"}], [])["pos"] == {"Reader": "not connected"}
    assert build(split, None, None)["pos"] == {"Reader": UNREACHABLE}
    try:
        fetch_all("http://unused", "k", "devices", time.monotonic())
        raise AssertionError("deadline not enforced")
    except TimeoutError:
        pass
    cfg = {"groups": {"tvs": {"aa:bb": "TV"}}}
    down = build(cfg, None, None)
    assert down["tvs"] == UNREACHABLE and down["network"] == UNREACHABLE and down["updated"] > 0
    print("self-test ok")


def main():
    if sys.argv[1:] == ["--test"]:
        return self_test()
    with open(sys.argv[1]) as f:
        cfg = json.load(f)
    error = ctx = None
    deadline = time.monotonic() + 40  # under the unit's TimeoutStartSec=50, so a result is always written
    # Hard backstop: urlopen's timeout is per socket read, so a trickling reply or DNS can outlast `deadline`.
    signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError("UniFi too slow: 45s alarm")))
    signal.alarm(45)
    try:
        # The UDM's cert is self-signed for "unifi.local": trust exactly that cert, not the hostname.
        ctx = ssl.create_default_context(cafile=cfg["cafile"])
        ctx.check_hostname = False
        ctx.verify_flags &= ~ssl.VERIFY_X509_STRICT  # the cert has no basicConstraints; Python 3.13+ rejects that
        devices = fetch_all(cfg["api"], cfg["api_key"], "devices", deadline, ctx)
        clients = fetch_all(cfg["api"], cfg["api_key"], "clients", deadline, ctx)
        status = build(cfg, devices, clients)
    except urllib.error.HTTPError as e:  # UniFi answered: bad key, API change; not the internet
        error = FAILED
        print(f"UniFi API error: {e}", file=sys.stderr)
    except (urllib.error.URLError, TimeoutError, OSError) as e:  # no answer, or the pinned cert changed/won't load
        error = FAILED if ctx is None or isinstance(getattr(e, "reason", e), ssl.SSLError) else UNREACHABLE
        print(f"{'Pinned UDM cert unusable' if ctx is None else 'UniFi unreachable'}: {e}", file=sys.stderr)
    except (KeyError, ValueError, TypeError, AttributeError, http.client.HTTPException) as e:  # bad response
        error = FAILED
        print(f"UniFi API response error: {e}", file=sys.stderr)
    signal.alarm(0)
    if error:
        status = build(cfg, None, None, error)
    tmp = cfg["out"] + ".tmp"
    with open(tmp, "w") as f:
        json.dump(status, f)
    os.chmod(tmp, 0o644)
    os.replace(tmp, cfg["out"])


if __name__ == "__main__":
    main()
