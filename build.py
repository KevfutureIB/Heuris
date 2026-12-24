"""Merges data.json (written findings) with market.json (prices and filings) into index.html."""
import base64, datetime, json, pathlib
here = pathlib.Path(__file__).parent
d = json.loads((here/"data.json").read_text()); m = json.loads((here/"market.json").read_text()); I = m["index"]
row = lambda n, k, u="": {"n": n, "v": f"{I[k]['v']:,.2f}{u}", "c": I[k]["c"]}
d["tape"] = [row("S&P 500", "^GSPC"), row("Nasdaq", "^IXIC"), row("Dow", "^DJI"), row("VIX, market fear", "^VIX"), d["brent"], {"n": "10 year Treasury", "v": f"{I['^TNX']['v']:.2f}%", "c": None}]
d["rf"] = {"v": I["^TNX"]["v"], "t": f"10 year Treasury, {datetime.date.fromisoformat(I['^TNX']['d']):%b %-d}"}
for s in d["sectors"]: s.update({k: m["etf"][s["etf"]][k] for k in ("w", "m", "ytd", "hist")})
d["sectorAsOf"] = m["etf"]["XLE"]["d"]
d["stocks"] = {k: {a: b for a, b in v.items() if a != "_"} for k, v in m["stocks"].items()}
for k, r in json.loads((here/"ratings.json").read_text()).items():
    if k in d["stocks"]: d["stocks"][k].update(ratings=r["ratings"], target=r["target"], sources=d["stocks"][k]["sources"] + [r["src"]])
data = json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
page = (here/"index.src.html").read_text().replace("/*DATA*/null", data)
uri = lambda f: "data:image/jpeg;base64," + base64.b64encode((here/"earth"/f).read_bytes()).decode()
page = page.replace("/*EARTH*/{}", json.dumps({"day": uri("day.jpg"), "night": uri("night.jpg"), "cl": uri("clouds.jpg"), "d0": uri("gulf.jpg"), "d1": uri("asia.jpg"), "d2": uri("usa.jpg")}))
(here/"index.html").write_text(page); print("index.html", len(page))
