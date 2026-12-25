#!/usr/bin/env python3
"""Find the exact Spotify track for each song in sarkilar.csv.

Run in the 45lik cloud environment: the network proxy adds the Spotify app
keys to requests to accounts.spotify.com, so no key is stored here.

Writes:
  sarkilar.csv          'link' filled where it was empty (existing links kept)
  eslesme_raporu.csv    what was matched, Spotify's year, and anything to check
"""
import csv, json, re, sys, time, unicodedata, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
BAD = re.compile(r"\b(remix|live|canlı|karaoke|cover|instrumental|enstrümantal|akustik|acoustic|"
                 r"mix|version|versiyon|edit|sped up|slowed|8d)\b", re.I)


def norm(s):
    s = s.lower().replace("ı", "i").replace("&", " ")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"\(.*?\)|\[.*?\]| - .*$", "", s)  # drop "(Remastered)", " - 2005 Version", ...
    return re.sub(r"[^a-z0-9 ]+", " ", s).split()


def get_token():
    req = urllib.request.Request("https://accounts.spotify.com/api/token",
                                 data=b"grant_type=client_credentials", method="POST")
    return json.load(urllib.request.urlopen(req))["access_token"]


def search(token, q):
    url = "https://api.spotify.com/v1/search?" + urllib.parse.urlencode(
        {"q": q, "type": "track", "market": "TR", "limit": 10})
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    for _ in range(3):
        try:
            return json.load(urllib.request.urlopen(req))["tracks"]["items"]
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(int(e.headers.get("Retry-After", 2)))
                continue
            raise
    return []


def score(track, artist, title):
    t_words, want_title = set(norm(track["name"])), norm(title)
    a_words = set(w for a in track["artists"] for w in norm(a["name"]))
    want_artist = norm(artist.split(" ft.")[0].split(" & ")[0])
    if not want_title or norm(track["name"]) != want_title:
        return None
    if not all(w in a_words for w in want_artist):
        return None
    if BAD.search(track["name"]) or BAD.search(track["album"]["name"]):
        return None
    year = int(track["album"]["release_date"][:4])
    # earliest release wins; slight preference for exact title and for popularity
    exact = norm(track["name"]) == want_title
    return (year, 0 if exact else 1, -track.get("popularity", 0))


def main():
    csv_path = HERE / "sarkilar.csv"
    rows = list(csv.DictReader(open(csv_path, encoding="utf-8")))
    token = get_token()
    report = []
    for r in rows:
        if r["link"].strip():
            report.append({**r, "durum": "zaten vardı"})
            continue
        results = search(token, f'track:{r["sarki"]} artist:{r["sanatci"].split(" ft.")[0]}')
        results += search(token, f'{r["sanatci"]} {r["sarki"]}')
        scored = [(s, t) for t in results if (s := score(t, r["sanatci"], r["sarki"]))]
        if not scored:
            report.append({**r, "durum": "BULUNAMADI"})
            print(f'{r["no"]}  BULUNAMADI   {r["sanatci"]} – {r["sarki"]}')
            continue
        (sp_year, _, _), t = min(scored, key=lambda x: x[0])
        r["link"] = t["external_urls"]["spotify"]
        flag = "" if sp_year == int(r["yil"]) else f"YIL FARKLI (Spotify {sp_year})"
        report.append({**r, "spotify_sarki": t["name"], "spotify_sanatci": ", ".join(a["name"] for a in t["artists"]),
                       "spotify_album": t["album"]["name"], "spotify_yil": sp_year, "durum": flag or "ok"})
        print(f'{r["no"]}  {r["yil"]}/{sp_year}  {r["sanatci"]} – {r["sarki"]}  ->  {t["name"]} [{t["album"]["name"]}] {flag}')

    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["no", "yil", "sanatci", "sarki", "link"])
        w.writeheader()
        w.writerows({k: r[k] for k in w.fieldnames} for r in rows)
    keys = ["no", "yil", "sanatci", "sarki", "spotify_sarki", "spotify_sanatci", "spotify_album", "spotify_yil", "link", "durum"]
    with open(HERE / "eslesme_raporu.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        w.writerows(report)


if __name__ == "__main__":
    main()
