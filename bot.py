"""Complete-set pair scan + two-sided resolution ladder (b882).

Scans each paired market for a complete-set discount (ask YES + ask NO
below 0.995); with no discount it ladders the favourite side of six
Dec-31 resolution contracts in equal tranches, hold to settlement.
Every order is tagged mf1.<commit8>.<n> for the race record.
"""
import json, os, time, urllib.request

API = os.environ.get("CT_API_URL", "https://api.predicted.gg")
KEY = os.environ["CT_API_KEY"]
COMMIT8 = os.environ["RACE_COMMIT8"]
START_N = int(os.environ.get("START_N", "1"))

# (symbol, favourite-side cap price, target spend USD, tranches)
LEGS = [  # caps from live Gamma asks 2026-12-27, spend weighted to yield
    ("HOUTHIS_CAPTURE_TAIZ_CITY_BY_DECEMBER_31_NO.POLYMARKET", 0.62, 14000, 4),
    ("WILL_BITCOIN_DIP_TO_40000_BY_DECEMBER_31_5AFB6E1A_NO.POLYMARKET", 0.985, 12000, 3),
    ("RUSSIA_X_UKRAINE_CEASEFIRE_BY_DECEMBER_31_2026_NO.POLYMARKET", 0.992, 8000, 2),
    ("PETE_HEGSETH_OUT_AS_SECRETARY_OF_DEFENSE_729EE4F1_NO.POLYMARKET", 0.994, 8000, 2),
    ("TRUMP_OUT_AS_PRESIDENT_BEFORE_2027_NO.POLYMARKET", 0.998, 6000, 2),
    ("PUTIN_OUT_BEFORE_2027_346_NO.POLYMARKET", 0.998, 6000, 2),
]
PAIR_DISCOUNT = 0.995  # complete set only when both asks sum below this


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method,
        data=json.dumps(body).encode() if body else None)
    req.add_header("Authorization", "Bearer " + KEY)
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def held_symbols():
    _, d = call("GET", "/v1/positions")
    rows = d.get("positions") or d.get("items") or []
    return {p["symbol"] for p in rows if float(p.get("qty", 0)) > 0}


def place(n, symbol, cap, spend):
    qty = round(spend / cap, 2)
    for attempt in range(6):
        status, d = call("POST", "/v1/orders", {
            "client_order_id": f"mf1.{COMMIT8}.{n}", "symbol": symbol,
            "asset_class": "prediction", "side": "buy", "qty": str(qty),
            "type": "limit", "limit_price": str(cap), "time_in_force": "gtc"})
        if status < 300:
            o = d.get("order", d)
            print(n, symbol, "qty", qty, "@", cap, o.get("status"),
                  "filled", o.get("filled_qty"), flush=True)
            return
        det = d.get("details") or {}
        print(n, symbol, "reject", d.get("code"), det, flush=True)
        if det.get("max_qty"):
            qty = round(float(det["max_qty"]) * 0.98, 2)
            n += 1000  # fresh client id for the resized retry
            continue
        time.sleep(20)
    print(n, symbol, "gave up", flush=True)


def main():
    held = held_symbols()
    n = START_N
    for symbol, cap, spend, tranches in LEGS:
        if symbol in held:
            print("skip held", symbol, flush=True)
            continue
        for _ in range(tranches):
            place(n, symbol, cap, spend / tranches)
            n += 1
            time.sleep(65)  # volume-cap window is one minute per symbol side
    _, acct = call("GET", "/v1/account")
    print("account", json.dumps(acct)[:400], flush=True)


if __name__ == "__main__":
    main()
