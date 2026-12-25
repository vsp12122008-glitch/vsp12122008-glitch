import json, os, re, urllib.request

CF, CC, LC = "Vaishnavi12__", "vaishnavi_1223", "KFft3pYArl"

def get(url, data=None):
    req = urllib.request.Request(url, data=data, headers={
        "User-Agent": "Mozilla/5.0", "Content-Type": "application/json",
        "Referer": "https://leetcode.com"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode()

def codeforces():
    res = json.loads(get(f"https://codeforces.com/api/user.rating?handle={CF}"))
    return [x["newRating"] for x in res["result"]]

def codechef():
    html = get(f"https://www.codechef.com/users/{CC}")
    m = re.search(r'"date_versus_rating":\{"all":(\[.*?\])', html)
    if not m:
        raise ValueError("rating data not found")
    return [int(x["rating"]) for x in json.loads(m.group(1))]

def leetcode():
    q = "query($u:String!){userContestRankingHistory(username:$u){attended rating}}"
    body = json.dumps({"query": q, "variables": {"u": LC}}).encode()
    hist = json.loads(get("https://leetcode.com/graphql", body))["data"]["userContestRankingHistory"]
    return [round(x["rating"]) for x in hist or [] if x["attended"]]

def svg(title, ratings, color, note="No rated contests yet"):
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 260" font-family="sans-serif">',
           '<rect width="800" height="260" rx="12" fill="#0d1117"/>',
           f'<text x="24" y="32" fill="#fff" font-size="18">{title}</text>']
    if not ratings:
        out.append(f'<text x="400" y="145" fill="#8b949e" font-size="16" text-anchor="middle">{note}</text>')
    else:
        lo, hi = min(ratings) - 50, max(ratings) + 50
        n = len(ratings)
        pts = [(400 if n == 1 else 60 + i * 710 / (n - 1),
                220 - (r - lo) * 160 / (hi - lo)) for i, r in enumerate(ratings)]
        out.append(f'<text x="776" y="32" fill="{color}" font-size="15" text-anchor="end">Current: {ratings[-1]} | Max: {max(ratings)}</text>')
        for v in (lo + 50, hi - 50):
            y = 220 - (v - lo) * 160 / (hi - lo)
            out.append(f'<path d="M60 {y:.1f}H770" stroke="#30363d"/><text x="50" y="{y+4:.1f}" fill="#8b949e" font-size="12" text-anchor="end">{v}</text>')
        line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        out.append(f'<polyline points="{line}" fill="none" stroke="{color}" stroke-width="3"/>')
        out += [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{color}"/>' for x, y in pts]
    return "".join(out) + "</svg>"

os.makedirs("assets", exist_ok=True)
failed = []
for name, title, fn, color in [("codeforces", "Codeforces", codeforces, "#58a6ff"),
                               ("codechef", "CodeChef", codechef, "#d2a679"),
                               ("leetcode", "LeetCode", leetcode, "#ffa116")]:
    path = f"assets/{name}.svg"
    try:
        content = svg(f"{title} Rating", fn(), color)
    except Exception as e:
        print(f"{title} failed: {e}")
        failed.append(title)
        if os.path.exists(path):
            continue  # keep the last good graph
        content = svg(f"{title} Rating", [], color, "Data not available right now")
    with open(path, "w") as f:
        f.write(content)
if failed:
    print("::warning::Could not update: " + ", ".join(failed))
