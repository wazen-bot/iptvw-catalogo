#!/usr/bin/env python3
"""
Gera platforms.json: o catálogo brasileiro de cada plataforma de streaming (via JustWatch),
no mesmo formato que o app IPTVW guarda na TV. Roda uma vez por dia no GitHub Actions,
assim nenhuma TV precisa consultar o JustWatch.

Só usa a biblioteca padrão do Python.
"""
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request

URL = "https://apis.justwatch.com/graphql"
PAGE = 100            # máximo por página que o JustWatch aceita
MAX_PER_QUERY = 1900  # máximo de itens que uma mesma consulta entrega
PAUSE = 0.5           # pausa entre consultas (educado com o serviço)

# Mesmos códigos e ordem do app (Platform.kt)
PLATFORMS = ["nfx", "prv", "mxx", "dnp", "atp", "gop", "pmp"]

Q_COUNT = "query($f: TitleFilter){ popularTitles(country: BR, first: 1, filter: $f){ totalCount } }"
Q_PAGE = (
    "query($f: TitleFilter, $after: String){ popularTitles(country: BR, first: %d, after: $after, filter: $f){ "
    "pageInfo { endCursor hasNextPage } edges { node { objectType "
    'content(country: BR, language: "pt"){ title originalTitle originalReleaseYear } } } } }' % PAGE
)


class Refused(Exception):
    """O JustWatch recusou (limite de consultas)."""


requests_made = 0


def post(query, variables):
    global requests_made
    body = json.dumps({"query": query, "variables": variables}).encode()
    last = None
    for attempt in range(4):
        time.sleep(PAUSE)
        req = urllib.request.Request(URL, data=body, headers={
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (IPTVW catalog builder)",
        })
        try:
            requests_made += 1
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.load(r)
            if data.get("errors"):
                raise RuntimeError(f"JustWatch: {data['errors']}")
            return data["data"]["popularTitles"]
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                raise Refused(f"HTTP {e.code}") from e
            last = e
        except Exception as e:  # rede instável: tenta de novo
            last = e
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"JustWatch sem resposta: {last}")


def flt(pkg, typ=None, years=None):
    f = {"packages": [pkg]}
    if typ:
        f["objectTypes"] = [typ]
    if years:
        f["releaseYear"] = {"min": years[0], "max": years[1]}
    return f


def count(pkg, typ=None, years=None):
    return post(Q_COUNT, {"f": flt(pkg, typ, years)})["totalCount"] or 0


def pages(pkg, typ=None, years=None):
    out, after = [], None
    while len(out) < MAX_PER_QUERY:
        p = post(Q_PAGE, {"f": flt(pkg, typ, years), "after": after})
        for e in p.get("edges") or []:
            node = e.get("node") or {}
            c = node.get("content") or {}
            title = c.get("title")
            if not title:
                continue
            item = {"show": node.get("objectType") == "SHOW", "title": title}
            orig = c.get("originalTitle")
            if orig and orig != title:
                item["orig"] = orig
            if c.get("originalReleaseYear"):
                item["year"] = c["originalReleaseYear"]
            out.append(item)
        info = p.get("pageInfo") or {}
        if not info.get("hasNextPage") or not info.get("endCursor"):
            break
        after = info["endCursor"]
    return out


def year_ranges(pkg, typ, lo, hi):
    n = count(pkg, typ, (lo, hi))
    if n == 0:
        return []
    if n <= MAX_PER_QUERY or lo == hi:
        return [(lo, hi)]
    mid = (lo + hi) // 2
    return year_ranges(pkg, typ, lo, mid) + year_ranges(pkg, typ, mid + 1, hi)


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def key(t):
    return f"{t['show']}|{norm(t['title'])}|{t.get('year')}"


def catalog(pkg):
    """Mais populares primeiro (ordem do ranking); depois o resto, mais novos primeiro."""
    top = pages(pkg)
    seen = {key(t) for t in top}
    rest = []
    this_year = time.gmtime().tm_year + 1
    for typ in ("MOVIE", "SHOW"):
        total = count(pkg, typ)
        if total <= sum(1 for t in top if t["show"] == (typ == "SHOW")):
            continue
        for r in year_ranges(pkg, typ, 1900, this_year):
            rest += pages(pkg, typ, r)
    extra = [t for t in rest if key(t) not in seen and not seen.add(key(t))]
    extra.sort(key=lambda t: t.get("year") or 0, reverse=True)
    return top + extra


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else "platforms.json"
    started = time.time()
    titles = {}
    try:
        for pkg in PLATFORMS:
            titles[pkg] = catalog(pkg)
            print(f"{pkg}: {len(titles[pkg])} títulos ({requests_made} consultas até agora)", flush=True)
    except Refused as e:
        print(f"JustWatch recusou ({e}); mantendo o arquivo anterior.", file=sys.stderr)
        sys.exit(2)

    if sum(len(v) for v in titles.values()) < 1000:
        print("Catálogo pequeno demais, algo deu errado; mantendo o arquivo anterior.", file=sys.stderr)
        sys.exit(3)

    now_ms = int(time.time() * 1000)
    data = {"updatedAt": now_ms, "titles": titles, "fullAt": now_ms}
    tmp = out_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, out_path)
    print(f"OK: {sum(len(v) for v in titles.values())} títulos, {requests_made} consultas, {time.time() - started:.0f}s")


if __name__ == "__main__":
    main()
