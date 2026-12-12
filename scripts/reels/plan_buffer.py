"""Plan de publication Buffer d'un ou plusieurs lots (branches lot-special et semaine-fichiers).

Lit publications.md de chaque branche (au commit actuel, adresses raw.githubusercontent figées sur ce commit) et
donne, en JSON, toutes les publications à programmer avec leur heure (Europe/Paris), leur texte, leur fichier et
leurs réglages Buffer. Pour un même jour, c'est le lot le plus récent qui compte.

  python3 scripts/reels/plan_buffer.py --depuis 2026-12-01 [--jusqu-a 2026-12-07] > plan.json

Rythme (depuis le 1er décembre 2026) : un code par jour, le même partout, tout en vidéo, le matin (un code sorti
tôt a toute la journée pour être vu, copié, enregistré ; un calendrier de l'avent s'ouvre le matin).
- 7h30 (samedi et dimanche : 9h) : vidéo TikTok, Reel Instagram, story Instagram avec le lien (rappel : Buffer ne
  publie pas seul une story à lien, il envoie une notification) ; Short YouTube 30 min après ;
- 12h : vidéo spéciale du jour s'il y en a une (gonflé, « écris une marque »), en Reel Instagram et sur TikTok ;
  posts image hors décembre (tampon, ticket) : Instagram et photo TikTok ;
- vidéos bonus (depuis le 13/12) : TikTok à 12h30, TikTok et Short à 18h (3 TikTok et 2 Shorts par jour) ;
- avec le code du jour (7h30, 9h le week-end) : story Instagram vidéo « à gratter » (sans lien), qui révèle le code ;
- le lancement du calendrier (fichier daté de la veille du 1er) sort à 20h.
Couvertures : TikTok thumbnailOffset 0 (couverture « LE CODE DE »), Instagram 1000 ms.
"""
import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import urllib.request

REPO = "backed-louis/backed"
IG, TT, YT = "6ad50c9d778b240e2f4c1230", "6ad50d77778b240e2f4c1db5", "6ae5f97c2f1f5ed64831e115"
TZ = "+01:00"   # Paris en hiver (décembre à mars)


def sha_of(branch):
    out = subprocess.run(["git", "ls-remote", f"https://github.com/{REPO}", f"refs/heads/{branch}"],
                         capture_output=True, text=True, check=True).stdout.split()
    return out[0] if out else None


def get(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return r.read().decode("utf-8")


def sections(md):
    return [p for p in re.split(r"\n(?=## )", md) if p.startswith("## ")]


def code_blocks(sec):
    out = {k: v for k, v in re.findall(r"\*\*(TikTok|Instagram)\*\*\n```\n(.*?)\n```", sec, re.S)}
    t = re.search(r"\*\*YouTube Shorts\*\* — titre\n```\n(.*?)\n```", sec, re.S)
    d = re.search(r"Description\n```\n(.*?)\n```", sec, re.S)
    if t:
        out["yt_title"], out["yt_desc"] = t.group(1), d.group(1) if d else ""
    return out


def heure(day, h_semaine, h_weekend):
    return h_weekend if day.weekday() >= 5 else h_semaine


def plan_lot(md, raw):
    """{date ISO: [publications]} pour un lot."""
    jours = {}

    def add(day, pid, ch, hm, text, asset, meta=None, sched="automatic"):
        jours.setdefault(day.isoformat(), []).append({
            "id": f"{day.isoformat()}-{pid}", "channelId": ch, "dueAt": f"{day.isoformat()}T{hm}:00{TZ}", "text": text,
            "asset": asset, "metadata": meta or {}, "schedulingType": sched})

    for sec in sections(md):
        b = code_blocks(sec)
        v = re.search(r"Vidéo : `((\d\d)-(\d{4}-\d\d-\d\d)-([^`]+)\.mp4)`", sec)
        if v:
            name, num, iso, slug = v.groups()
            day = dt.date.fromisoformat(iso)
            hv, hy = heure(day, "07:30", "09:00"), heure(day, "08:00", "09:30")
            link = "https://www.backed.fr/l/story" if num == "00" else f"https://www.backed.fr/l/story/marque/{slug}"
            vid = {"type": "video", "url": raw + name}
            add(day, "tt-video", TT, hv, b.get("TikTok", ""), dict(vid, thumbnailOffset=0))
            add(day, "ig-reel", IG, hv, b.get("Instagram", ""), dict(vid, thumbnailOffset=1000),
                {"instagram": {"type": "reel", "shouldShareToFeed": True}})
            add(day, "ig-story", IG, hv, "", vid, {"instagram": {"type": "story", "shouldShareToFeed": False, "link": link}},
                sched="notification")
            if b.get("yt_title"):
                add(day, "yt-short", YT, hy, b["yt_desc"], vid, {"youtube": {
                    "type": "short", "title": b["yt_title"], "categoryId": "26", "notifySubscribers": False, "madeForKids": False}})
            continue
        bo = re.search(r"Vidéo bonus : `(\d\db-(\d{4}-\d\d-\d\d)-(\d\d)h(\d\d)-[^`]+\.mp4)`", sec)
        if bo:
            name, iso, h, mn = bo.groups()
            day = dt.date.fromisoformat(iso)
            vid = {"type": "video", "url": raw + name}
            add(day, f"tt-bonus-{h}{mn}", TT, f"{h}:{mn}", b.get("TikTok", ""), dict(vid, thumbnailOffset=0))
            if b.get("yt_title"):
                add(day, f"yt-bonus-{h}{mn}", YT, f"{h}:{mn}", b["yt_desc"], vid, {"youtube": {
                    "type": "short", "title": b["yt_title"], "categoryId": "26", "notifySubscribers": False, "madeForKids": False}})
            continue
        sp = re.search(r"Vidéo spéciale : `((\w+)-(\d{4}-\d\d-\d\d)-([^`]+)\.mp4)`", sec)
        if sp:   # décembre : gonflé, « écris une marque » à 12h ; lancement du calendrier à 20h — Reel Instagram et TikTok
            name, _, iso, kind = sp.groups()
            day = dt.date.fromisoformat(iso)
            vid = {"type": "video", "url": raw + name}
            hs = "20:00" if kind.startswith("calendrier") else "12:00"
            add(day, f"ig-reel-{kind}", IG, hs, b.get("Instagram", ""), dict(vid, thumbnailOffset=1000),
                {"instagram": {"type": "reel", "shouldShareToFeed": True}})
            add(day, f"tt-video-{kind}", TT, hs, b.get("TikTok", ""), dict(vid, thumbnailOffset=0))
            continue
        gv = re.search(r"Story vidéo : `((\d\d)g-(\d{4}-\d\d-\d\d)-[^`]+\.mp4)`", sec)
        if gv:   # ticket à gratter en vidéo : story Instagram avec le code du jour, sans lien (la pièce révèle le code)
            day = dt.date.fromisoformat(gv.group(3))
            add(day, "ig-gratte", IG, heure(day, "07:30", "09:00"), "", {"type": "video", "url": raw + gv.group(1)},
                {"instagram": {"type": "story", "shouldShareToFeed": False}})
            continue
        g = re.search(r"Image : `((\d\d)g-(\d{4}-\d\d-\d\d)-[^`]+-story\.png)`", sec)
        if g:
            day = dt.date.fromisoformat(g.group(3))
            add(day, "ig-gratte", IG, heure(day, "07:30", "09:00"), "", {"type": "image", "url": raw + g.group(1),
                                                     "altText": "Ticket à gratter Backed : le code du jour est caché sous l'argent."},
                {"instagram": {"type": "story", "shouldShareToFeed": False}})
            continue
        p = re.search(r"Images : `((\w+)-(\d{4}-\d\d-\d\d)-([^`]+))-instagram\.png`", sec)
        if p and b:
            stem, _, iso, kind = p.groups()
            day = dt.date.fromisoformat(iso)
            alt = re.sub(r"^## [^—]+— ", "", sec.split("\n", 1)[0]).strip()
            add(day, f"ig-post-{kind}", IG, "12:00", b.get("Instagram", ""), {"type": "image", "url": raw + stem + "-instagram.png",
                                                                                "altText": f"Backed — {alt}"},
                {"instagram": {"type": "post", "shouldShareToFeed": True}})
            add(day, f"tt-photo-{kind}", TT, "12:00", b.get("TikTok", ""), {"type": "image", "url": raw + stem + "-tiktok.png",
                                                                              "altText": f"Backed — {alt}"})
    return jours


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--depuis", required=True, help="premier jour à programmer (AAAA-MM-JJ)")
    ap.add_argument("--jusqu-a", dest="jusqua", help="dernier jour (inclus)")
    ap.add_argument("--branches", default="semaine-fichiers,lot-special")
    a = ap.parse_args()
    lots = []
    for br in a.branches.split(","):
        sha = sha_of(br)
        if not sha:
            continue
        raw = f"https://raw.githubusercontent.com/{REPO}/{sha}/"
        md = get(raw + "publications.md")
        m = re.search(r"Généré automatiquement depuis Airtable le (\d{4}-\d\d-\d\d)", md)
        commit = json.loads(get(f"https://api.github.com/repos/{REPO}/commits/{sha}"))["commit"]["committer"]["date"]
        lots.append((commit, br, sha, plan_lot(md, raw)))
    lots.sort()   # le plus récent en dernier : il remplace les autres pour les jours qu'il couvre
    jours = {}
    for _, br, sha, j in lots:
        jours.update(j)
    plan = [p for d, ps in sorted(jours.items()) if d >= a.depuis and (not a.jusqua or d <= a.jusqua) for p in ps]
    plan.sort(key=lambda p: (p["dueAt"], p["channelId"]))
    json.dump({"lots": [{"branche": br, "commit": sha, "date": c} for c, br, sha, _ in lots], "plan": plan},
              sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
