#!/usr/bin/env python3
"""
Gera platforms_roku.json a partir de platforms.json: versão compacta para o app IPTVW de Roku,
com os nomes já "limpos" do mesmo jeito que o app de Roku limpa os nomes do servidor (normName em util.brs).
O Roku é bem mais lento, então ele só compara; o trabalho pesado fica aqui.

Formato: {"updatedAt": ms, "p": {"nfx": [[série(1/0), nome, nome_original_ou_"", ano_ou_0], ...], ...}}
"""
import json
import re
import sys

LEG = re.compile(r"[\[(]\s*(leg|legendado|legendada|l|sub|subs)\s*[\])]|\b(legendado|legendada|leg|subtitled)\b", re.I)
DUAL = re.compile(r"[\[(]\s*dual(\s*[aá]udio)?\s*[\])]|\bdual(\s*[aá]udio)?\b", re.I)
DUB = re.compile(r"[\[(]\s*(dub|dublado|dublada|d|nacional)\s*[\])]|\b(dublado|dublada|dub)\b", re.I)
EMPTY_BR = re.compile(r"[\[(]\s*[\])]")
TRAIL_SEP = re.compile(r"\s*[-|:]+\s*$")
LEAD_SEP = re.compile(r"^\s*[-|:]+\s*")
SPACES = re.compile(r"\s{2,}")
BRACKETS = re.compile(r"\[[^\]]*\]|\([^)]*\)")
TAGS = re.compile(r"\b(4k|uhd|fhd|hd|sd|1080p|720p|legendado|legendada|dublado|dublada|nacional|dual|audio|leg|dub)\b", re.I)
NON_ALNUM = re.compile(r"[^a-z0-9]+")

# Mesma tabela de acentos do app (stripAccents em util.brs)
ACCENTS = {}
for chars, rep in [("áàâãäåÁÀÂÃÄÅ", "a"), ("éèêëÉÈÊË", "e"), ("íìîïÍÌÎÏ", "i"), ("óòôõöÓÒÔÕÖ", "o"),
                   ("úùûüÚÙÛÜ", "u"), ("çÇ", "c"), ("ñÑ", "n"), ("ýÿÝ", "y")]:
    for ch in chars:
        ACCENTS[ch] = rep


def base_name(s):
    s = LEG.sub(" ", s)
    s = DUAL.sub(" ", s)
    s = DUB.sub(" ", s)
    s = EMPTY_BR.sub(" ", s)
    s = TRAIL_SEP.sub("", s)
    s = LEAD_SEP.sub("", s)
    s = SPACES.sub(" ", s)
    return s.strip()


def norm(s):
    if not s:
        return ""
    s = base_name(s)
    s = BRACKETS.sub(" ", s)
    s = "".join(ACCENTS.get(ch, ch) for ch in s)
    s = s.lower()
    s = s.replace("&", " e ")
    s = TAGS.sub(" ", s)
    s = NON_ALNUM.sub(" ", s)
    return s.strip()


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "platforms.json"
    out = sys.argv[2] if len(sys.argv) > 2 else "platforms_roku.json"
    data = json.load(open(src, encoding="utf-8"))
    p = {}
    for code, titles in data["titles"].items():
        rows = []
        for t in titles:
            k = norm(t.get("title"))
            if not k:
                continue
            ko = norm(t.get("orig"))
            if ko == k:
                ko = ""
            rows.append([1 if t.get("show") else 0, k, ko, int(t.get("year") or 0)])
        p[code] = rows
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"updatedAt": data.get("updatedAt", 0), "p": p}, f, ensure_ascii=True, separators=(",", ":"))
    print(f"OK: {sum(len(v) for v in p.values())} títulos para o Roku")


if __name__ == "__main__":
    main()
