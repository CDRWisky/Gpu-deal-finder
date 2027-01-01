import os, re, json, base64, time, statistics as st, urllib.request as U, urllib.parse as P

# Edit this list to add or remove cards
MODELS = ["RTX 2060","RTX 2060 Super","RTX 2070","RTX 2070 Super",
 "RTX 2080","RTX 2080 Super","RTX 2080 Ti",
 "RTX 3050","RTX 3060","RTX 3060 Ti","RTX 3070","RTX 3070 Ti",
 "RTX 3080","RTX 3080 Ti","RTX 3090","RTX 3090 Ti",
 "RTX 4060","RTX 4060 Ti","RTX 4070","RTX 4070 Super","RTX 4070 Ti",
 "RTX 4070 Ti Super","RTX 4080","RTX 4080 Super","RTX 4090",
 "RTX 5050","RTX 5060","RTX 5060 Ti","RTX 5070","RTX 5070 Ti","RTX 5080","RTX 5090",
 "RX 6600","RX 6600 XT","RX 6650 XT","RX 6700","RX 6700 XT","RX 6750 XT",
 "RX 6800","RX 6800 XT","RX 6900 XT","RX 6950 XT",
 "RX 7600","RX 7600 XT","RX 7700 XT","RX 7800 XT",
 "RX 7900 GRE","RX 7900 XT","RX 7900 XTX",
 "RX 9060","RX 9060 XT","RX 9070","RX 9070 XT"]
BAD = re.compile(r"parts only|for parts|broken|repair|box only|empty box|water ?block|backplate|cooler only|fan only|no gpu|not working|laptop|bracket|desktop|gaming pc|replacement|heat ?sink|shroud|\bfans? (for|set|kit|assembly)\b|\bfor (geforce|nvidia|rtx|gtx|rx|radeon|asus|msi|gigabyte|evga|zotac|pny|xfx|sapphire|asrock|powercolor|acer|amd)\b|gpu fans?\b|\b([789]\d|100) ?mm\b|\b[234] ?-?pin\b|box for", re.I)

def call(url, data=None, headers={}):
    with U.urlopen(U.Request(url, data, headers), timeout=30) as r: return json.load(r)

auth = base64.b64encode(f"{os.environ['EBAY_ID']}:{os.environ['EBAY_SECRET']}".encode()).decode()
token = call("https://api.ebay.com/identity/v1/oauth2/token",
    P.urlencode({"grant_type":"client_credentials","scope":"https://api.ebay.com/oauth/api_scope"}).encode(),
    {"Authorization":"Basic "+auth,"Content-Type":"application/x-www-form-urlencoded"})["access_token"]

# Category and price limits are read from your eBay search link
q = P.parse_qs(P.urlparse(os.environ.get("SEARCH_URL","")).query)
cat = q.get("_sacat",["0"])[0]
if cat == "0": cat = "27386"   # Graphics/Video Cards
flt = "buyingOptions:{FIXED_PRICE},itemLocationCountry:US,conditionIds:{1000|1500|2000|2010|2020|2030|2500|3000}"
lo, hi = q.get("_udlo",[""])[0], q.get("_udhi",[""])[0]
if lo or hi: flt += f",price:[{lo}..{hi}],priceCurrency:USD"

try: old = json.load(open("data.json"))
except Exception: old = {}
history, out = old.get("history",{}), {}
gone, checks = old.get("gone",[]), 0

def status(item_id):
    try:
        d = call("https://api.ebay.com/buy/browse/v1/item/" + P.quote(item_id),
            headers={"Authorization":"Bearer "+token,"X-EBAY-C-MARKETPLACE-ID":"EBAY_US"})
    except Exception as e:
        return "Ended" if getattr(e,"code",0) == 404 else None
    a = (d.get("estimatedAvailabilities") or [{}])[0]
    if a.get("estimatedAvailabilityStatus") != "OUT_OF_STOCK": return None
    return "Sold" if a.get("estimatedSoldQuantity") else "Ended"
for m in MODELS:
    url = "https://api.ebay.com/buy/browse/v1/item_summary/search?" + P.urlencode(
        {"q":m,"category_ids":cat,"limit":200,"filter":flt})
    items = call(url, headers={"Authorization":"Bearer "+token,"X-EBAY-C-MARKETPLACE-ID":"EBAY_US"}).get("itemSummaries",[])
    brand, num, *suf = m.split()
    pat = re.compile(rf"\b{num}\s*" + (r"\s*".join(suf)+r"\b(?!\s*super\b)" if suf else r"\b(?!\s*(ti|super|xtx?|gre)\b)"), re.I)
    rows = []
    for i in items:
        t = i["title"]
        if not pat.search(t) or BAD.search(t) or "price" not in i: continue
        ship = (i.get("shippingOptions") or [{}])[0].get("shippingCost",{}).get("value")
        rows.append({"id":i["itemId"],"title":t,"url":i["itemWebUrl"],"img":i.get("image",{}).get("imageUrl",""),
            "price":float(i["price"]["value"]),"ship":None if ship is None else float(ship),
            "cond":i.get("condition",""),"fb":i.get("seller",{}).get("feedbackPercentage","?")})
    # Check listings shown last time that are no longer in the results
    live = {r["id"] for r in rows}
    for o in old.get("models",{}).get(m,{}).get("items",[]):
        if checks >= 50 or "id" not in o or o["id"] in live: continue
        checks += 1
        s = status(o["id"])
        if s: gone.insert(0, {**o, "model":m, "status":s, "when":int(time.time())})
    if rows:
        mid = st.median(r["price"] for r in rows)
        rows = [r for r in rows if r["price"] >= mid * 0.35]
    if rows:
        med = st.median(r["price"]+(r["ship"] or 0) for r in rows)
        history[m] = (history.get(m,[]) + [[int(time.time()), med]])[-720:]
        out[m] = {"median":med,"count":len(rows),"items":sorted(rows,key=lambda r:r["price"]+(r["ship"] or 0))[:30]}
json.dump({"updated":int(time.time()),"models":out,"history":history,"gone":gone[:600]}, open("data.json","w"))
