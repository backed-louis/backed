"""Génère les vidéos et les textes de la semaine à partir des offres Airtable.

Usage :
  AIRTABLE_API_KEY=... AIRTABLE_BASE_ID=... python3 scripts/reels/generate_week.py --out out/semaine
  python3 scripts/reels/generate_week.py --fixture scripts/reels/fixture.json --out out/test

Sortie : le top 3 du dimanche qui suit (le script tourne le vendredi soir ; les marques les plus en hausse dans la Search
Console), puis une vidéo « Code du jour » pour chaque jour du lundi au samedi suivants. Pour chaque jour :
la vidéo (publiée sur TikTok, en Reel et en story Instagram, et en YouTube Shorts). Pas de carrousel de la semaine :
chaque code sort le jour même, une fois. publications.md donne les textes TikTok, Instagram et YouTube Shorts de chaque jour.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "motion"))
import couverture  # noqa: E402
import logos  # noqa: E402
import render  # noqa: E402

SIGN = " ".join(render.SIGNATURE)  # « Avant de payer, passe par Backed. »
SIGN_LINK = SIGN.rstrip(".")       # devant une flèche : « Avant de payer, passe par Backed → lien en bio »

ACTIVE_NOT_EXPIRED = "AND({Status}=\"Active\", OR({End Date}=\"\", IS_AFTER({End Date}, DATEADD(TODAY(), -1, 'days'))))"
JOURS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


# ------------------------------------------------------------------ Airtable
def fetch_table(table, params=None):
    base, key = os.environ["AIRTABLE_BASE_ID"], os.environ["AIRTABLE_API_KEY"]
    records, offset = [], None
    while True:
        q = dict(params or {})
        if offset:
            q["offset"] = offset
        url = f"https://api.airtable.com/v0/{base}/{urllib.parse.quote(table)}?{urllib.parse.urlencode(q, doseq=True)}"
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}"})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.load(r)
        records += data.get("records", [])
        offset = data.get("offset")
        if not offset:
            return records


def load_from_airtable():
    return {
        "offers": fetch_table("Offers", {"filterByFormula": ACTIVE_NOT_EXPIRED}),
        "brands": fetch_table("Brands"),
        "creators": fetch_table("Creators"),
        # Clics de toutes les offres (même inactives) et relevés quotidiens : voir click_stats.
        "clicked": fetch_table("Offers", {"filterByFormula": "{Clicks}>0", "fields[]": ["Slug", "Clicks"]}),
        "suivi": fetch_table("Suivi quotidien", {"filterByFormula": "IS_AFTER({Date}, DATEADD(TODAY(), -15, 'days'))",
                                                 "fields[]": ["Date", "Clics par offre"]}),
    }


# ------------------------------------------------------------------ classement
def click_stats(data, today):
    """Clics des 7 derniers jours et au total, par Slug (marque + créateur), comme lib/classement.ts.

    Semaine = clics actuels − relevé « Suivi quotidien » d'il y a 7 jours (le plus récent qui a au
    moins 7 jours, sinon le plus ancien). Regrouper par Slug rend à l'offre affichée les clics que
    le site comptait par erreur sur une ancienne offre au même slug (jusqu'au 26 octobre 2026).
    Sans relevés (fixture), la semaine vaut 0 et le classement se fait sur le total."""
    snaps = []
    for r in data.get("suivi", []):
        f = r.get("fields", {})
        try:
            snaps.append((str(f.get("Date") or ""), json.loads(f.get("Clics par offre") or "{}")))
        except ValueError:
            pass
    snaps = sorted(s for s in snaps if s[0] and s[0] <= today.isoformat())
    limit = (today - dt.timedelta(days=7)).isoformat()
    old = [s for s in snaps if s[0] <= limit]
    ref = (old[-1] if old else snaps[0]) if snaps else None
    week, total = {}, {}
    for r in data.get("clicked", []):
        f = r.get("fields", {})
        key, clicks = f.get("Slug") or r["id"], f.get("Clicks") or 0
        total[key] = total.get(key, 0) + clicks
        if ref:
            week[key] = week.get(key, 0) + max(0, clicks - (ref[1].get(r["id"]) or 0))
    return week, total, (ref[0] if ref else None)


# ------------------------------------------------------------------ sélection
SHIPPING = re.compile(r"(\d{1,2})\s?%[^.,;]*?(livraison|frais de port)", re.I)
# Abonnés YouTube à partir desquels un créateur est « gros » : son code passe en priorité et son nom fait le titre de la
# couverture (les vidéos avec un créateur connu en couverture font 3 à 4 fois la médiane).
GROS = 1_000_000
LOTS_PRECEDENTS = ["https://raw.githubusercontent.com/backed-louis/backed/semaine-fichiers/publications.md",
                   "https://raw.githubusercontent.com/backed-louis/backed/lot-special/publications.md"]


def youtube_subscribers(data):
    """Abonnés YouTube par créateur (id Airtable → nombre), depuis le champ Channel ID et l'API YouTube.
    {} sans clé YOUTUBE_API_KEY ou si l'API ne répond pas : le lot se fait alors sans priorité aux gros créateurs."""
    key = os.environ.get("YOUTUBE_API_KEY")
    if not key:
        return {}
    chan = {r["id"]: (r["fields"].get("Channel ID") or "").strip() for r in data["creators"]}
    used = {(r["fields"].get("Creator") or [None])[0] for r in data["offers"]}
    ids = sorted({c for rid, c in chan.items() if rid in used and c.startswith("UC")})
    count = {}
    try:
        for i in range(0, len(ids), 50):
            q = urllib.parse.urlencode({"part": "statistics", "id": ",".join(ids[i:i + 50]), "maxResults": 50, "key": key})
            with urllib.request.urlopen(f"https://www.googleapis.com/youtube/v3/channels?{q}", timeout=30) as r:
                for it in json.load(r).get("items", []):
                    count[it["id"]] = int(it.get("statistics", {}).get("subscriberCount") or 0)
    except Exception as e:  # noqa: BLE001 — le lot de la semaine passe avant tout
        print(f"⚠️ Abonnés YouTube indisponibles ({type(e).__name__}) : pas de priorité aux gros créateurs", flush=True)
        return {}
    return {rid: count[c] for rid, c in chan.items() if c in count}


def last_lot_codes(this_week, urls=LOTS_PRECEDENTS):
    """Codes des lots précédents (branches semaine-fichiers et lot-special) : ils passent après les autres, pour ne pas
    ressortir les mêmes vidéos chaque semaine. Un lot de la même semaine (`this_week`, ex. « semaine du Dimanche 22
    novembre » : le lot relancé) ne compte pas. Ensemble vide si les fichiers ne sont pas joignables."""
    codes = set()
    for url in urls:
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                txt = r.read().decode("utf-8")
        except Exception:  # noqa: BLE001
            continue
        if this_week not in txt.split("\n", 1)[0]:
            codes |= {c.lower() for c in re.findall(r"^Code (\S+?), ", txt, re.M)}
            codes |= {c.lower() for c in re.findall(r"avec le code (\S+) ⚡", txt)}
    return codes


# Créateurs dont les offres visent surtout un autre pays (lien .com, prix en $) : jamais en code du jour automatique.
# Un lot spécial (--marques « Marque:CODE ») peut toujours les mettre en avant.
HORS_FRANCE = {"mrbeast"}
VRAIE_REMISE = re.compile(r"\d+\s?(€|euros?)|offerts?e?s?\b|\boffert", re.I)


def trends(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "tendances.txt")):
    """Secours, si la Search Console ne répond pas : marques de tendances.txt, dans l'ordre ; minuscules."""
    if not os.path.exists(path):
        return []
    return [l.strip().lower() for l in open(path, encoding="utf-8") if l.strip() and not l.startswith("#")]


def trends_search_console():
    """Slugs des pages marques de backed.fr les plus en hausse dans la Search Console (impressions des 7 derniers jours
    contre la moyenne hebdomadaire des 4 semaines d'avant, voir gsc.py), la plus forte hausse d'abord.
    None si la Search Console n'est pas accessible (pas de clé GSC_SERVICE_ACCOUNT, erreur) : on prend alors tendances.txt.
    Aucun chiffre n'est écrit (le dépôt et ses journaux sont publics) : seulement l'ordre des marques."""
    if not os.environ.get("GSC_SERVICE_ACCOUNT"):
        return None
    try:
        import gsc
        s = gsc.session()
        ranked, _, _ = gsc.brand_stats(s, gsc.pick_site(s))
        return [d["slug"] for d in ranked]
    except Exception as e:  # noqa: BLE001 — le lot de la semaine passe avant tout
        print(f"⚠️ Search Console indisponible ({type(e).__name__} : {e}) : classement de secours tendances.txt", flush=True)
        return None


def pick_offers(data, today, n_daily=6, n_top=3, valid_until=None, only=None, trending=None, subs=None, recent=None,
                has_logo=None, exclude=None):
    """`exclude` : marques (en minuscules) déjà prises, pour les vidéos bonus.
    `only` : liste de marques imposées (dans cet ordre) pour les codes du jour ; pas de top 3.
    `subs` : abonnés YouTube par id de créateur (voir youtube_subscribers) ; `recent` : codes des lots précédents."""
    week, total, since = click_stats(data, today)
    subs, recent = subs or {}, recent or set()
    brands = {r["id"]: r["fields"] for r in data["brands"]}
    creators = {r["id"]: r["fields"].get("Name", "") for r in data["creators"]}
    offers = []
    for r in data["offers"]:
        f = r["fields"]
        b = brands.get((f.get("Brand") or [None])[0]) or {}
        name, slug = b.get("Name", ""), b.get("slug", "")
        code = str(f.get("Code") or "").strip()
        if not (name and slug and code) or name.lower() in (exclude or ()):  # même garde-fou que le site + on ne montre que des codes
            continue
        end = str(f.get("End Date") or "")
        benefit = str(f.get("Benefit") or "").strip()
        pct = render.percent_of(benefit)
        # « -15 % sur la livraison » : la remise porte sur les frais de port, pas sur la commande.
        ship = SHIPPING.search(benefit)
        gain = f"-{ship.group(1)} % sur la livraison" if ship else ""
        if ship:
            pct = None
        cid = (f.get("Creator") or [None])[0]
        offers.append({
            "brand": name, "slug": slug, "code": code, "benefit": benefit, "pct": pct, "gain": gain,
            "website": b.get("Website") or "", "logo_urls": logos.airtable_urls(b.get("Logo")),
            "disc": f"-{pct} %" if pct else "", "detail": benefit,
            "creator": creators.get(cid, ""), "subs": subs.get(cid, 0), "gros": subs.get(cid, 0) >= GROS,
            "week": week.get(f.get("Slug") or r["id"], 0),
            "clicks": max(f.get("Clicks") or 0, total.get(f.get("Slug") or r["id"], 0)),
            "created": r.get("createdTime", ""), "end": end,
        })

    def best(items):
        """Le code à mettre en avant pour une marque : celui du plus gros créateur s'il a au moins GROS abonnés, sinon
        le plus copié (7 jours, puis au total), puis celui qui affiche une remise chiffrée, puis le plus récent."""
        return max(items, key=lambda o: (o["gros"], o["subs"] if o["gros"] else 0, o["week"], o["clicks"],
                                         bool(o["pct"]), o["created"]))

    def by_brand(items):
        out = {}
        for o in items:
            out.setdefault(o["brand"].lower(), []).append(o)
        return out

    if only:
        # « Marque » prend le code de son plus gros créateur (sinon le plus copié) ; « Marque:CODE » impose un code
        # précis (ex. « Saily:SQUEEZIE »).
        daily = []
        for m in only:
            m, _, jour = m.partition("@")   # « Marque:CODE@AAAA-MM-JJ » impose aussi le jour de publication
            brand, _, code = (part.strip().lower() for part in m.partition(":"))
            mine = [o for o in offers if o["brand"].lower() == brand and (not code or o["code"].lower() == code)]
            if mine:
                daily.append(dict(best(mine), jour=dt.date.fromisoformat(jour.strip()) if jour.strip() else None))
        pick_offers.plus_copie = None
        return daily, [], len(data["offers"]), len(creators), since, []
    # Codes du jour et top 3 : l'offre doit tenir jusqu'à la fin de la semaine (la vidéo reste en ligne après sa
    # publication).
    valid = [o for o in offers if not (o["end"] and valid_until and o["end"] < valid_until)]
    trending = trending or []   # slugs (Search Console) ou noms (tendances.txt), en minuscules, la plus en hausse d'abord
    is_brand = lambda o, key: key in (o["slug"], o["brand"].lower())  # noqa: E731
    # Top 3 : les marques les plus en hausse (Search Console) qui ont un code valable toute la semaine — les 1re, 2e et 3e
    # si on a leurs codes, sinon on descend dans le classement ; pour chacune, son meilleur code (best). Au moins un gros
    # créateur : sinon la 3e place va à la marque en hausse suivante qui en a un. Jamais les « plus copiés » à la place.
    top, missing, spare, no_logo = [], [], None, []
    for rank, key in enumerate(trending, 1):
        mine = [o for o in valid if is_brand(o, key)]
        if not mine:
            missing.append(key)   # en hausse, mais pas de code valable : à signaler
            continue
        pick = dict(best(mine), trend_rank=rank)
        if has_logo and not has_logo(pick):
            no_logo.append(pick["brand"])   # pas de logo net : on ne publie pas l'initiale à la place
            continue
        if len(top) < n_top:
            top.append(pick)
        elif spare is None and pick["gros"]:
            spare = pick
    if n_top and len(top) == n_top and spare and not any(o["gros"] for o in top):
        top[-1] = spare
    # Codes du jour : d'abord les gros créateurs (marques en hausse d'abord, puis les plus suivis), puis les autres marques
    # en hausse dans l'ordre de la Search Console, puis les plus copiées ; à chaque fois, les codes des lots précédents
    # après les autres. Une marque du top 3 n'a sa vidéo seule que si c'est un gros créateur : il passe alors deux fois
    # dans la semaine, seul et dans le top 3.
    pos = {k: i for i, k in enumerate(trending)}
    rank_of = lambda o: min(pos.get(o["slug"], len(pos)), pos.get(o["brand"].lower(), len(pos)))  # noqa: E731
    in_top = {o["brand"].lower(): o for o in top}
    pool = [(in_top[b] if b in in_top else best(items)) for b, items in by_brand(valid).items()
            if b not in in_top or in_top[b]["gros"]]
    # À rang égal, une vraie remise (pourcentage, montant en euros, « offert ») passe avant un simple code créateur
    # (Epic Games, Roblox) ou un jeu concours.
    remise = lambda o: bool(o["pct"] or o["gain"] or VRAIE_REMISE.search(o["benefit"]))  # noqa: E731
    pool = [o for o in pool if o["creator"].lower() not in HORS_FRANCE]
    pool.sort(key=lambda o: (not o["gros"], o["code"].lower() in recent, rank_of(o), not remise(o), -o["subs"],
                             -o["week"], -o["clicks"]))
    # Un seul code du jour par créateur dans la semaine (sinon le plus suivi prendrait plusieurs jours).
    daily, seen = [], set()
    for o in pool:
        who = o["creator"].lower()
        if who and who in seen:
            continue
        if has_logo and not has_logo(o):
            no_logo.append(o["brand"])
            continue
        seen.add(who)
        daily.append(o)
        if len(daily) == n_daily:
            break
    pick_offers.no_logo = list(dict.fromkeys(no_logo))   # marques écartées faute de logo net (à signaler)
    # Le code le plus copié des 7 derniers jours (puis au total) : le tampon « le plus copié » du mercredi.
    copiables = [o for o in valid if o["creator"] and o["creator"].lower() not in HORS_FRANCE and (o["week"] or o["clicks"])]
    pick_offers.plus_copie = max(copiables, key=lambda o: (o["week"], o["clicks"])) if copiables else None
    return daily, top, len(data["offers"]), len(creators), since, missing


# ------------------------------------------------------------------ textes
def tag(s):
    return "#" + "".join(ch for ch in s.lower() if ch.isalnum())


def date_fr(d):
    return f"{JOURS[d.weekday()]} {'1er' if d.day == 1 else d.day} {MOIS[d.month - 1]}"


# ------------------------------------------------------------------ accroche, calendrier de l'avent, commentaires
# Décembre 2026 : les vidéos ne tenaient qu'une seconde en moyenne (TikTok). Chaque code du jour ouvre donc sur une
# accroche en typo géante, plusieurs modèles tournent d'un jour à l'autre pour voir lequel retient le mieux ; du 1er au 24
# décembre, le code du jour est la case du calendrier de l'avent ; la fin et la légende demandent une marque en commentaire.
CTA = "une marque à trouver ? écris-la en commentaire"
CTA_LIGNE = "💬 Une marque à trouver ? Écris-la en commentaire, on te trouve le code de ton créateur."


def case_avent(day):
    """Numéro de la case du calendrier de l'avent (1 à 24 décembre), sinon None."""
    return day.day if day.month == 12 and day.day <= 24 else None


def de(nom):
    """« de Sananas », « d'Amixem »."""
    return ("d'" if nom[:1].lower() in "aeiouyhéèêàâîôû" else "de ") + nom


def accroche(o, day, i, bonus=False):
    """{ kicker, lignes, hl, modele, phrase } : la première seconde de la vidéo. Aucune promesse qu'on ne peut pas
    tenir : des questions, une consigne, ou le nom du créateur. « phrase » ouvre aussi la légende TikTok et
    Instagram, pour que la légende dise la même chose que l'écran (et qu'on puisse classer la vidéo dans Airtable,
    champ Accroche de la table Vidéos TikTok)."""
    c = None if bonus else case_avent(day)
    kicker = f"CALENDRIER DE L'AVENT · CASE {c}" if c else ("BON PLAN" if bonus else "CODE DU JOUR")
    m, cr = o["brand"], o.get("creator") or ""
    # 12/12 : TikTok regardé 1,1 s en moyenne. Quand la remise est chiffrée, elle est à l'écran dès l'image 0.
    # Test décidé le 19/12 : en octobre, les accroches « remise en premier » et « interpellation » (« Tu as payé
    # 89 €. Le code existait. ») faisaient environ 3 fois la médiane de vues. Une vidéo sur deux (i pair / impair)
    # ouvre donc sur la remise seule, l'autre sur une interpellation qui garde la remise en géant.
    gain = couverture.gain_court(o) if (o.get("pct") or o.get("gain") or o.get("benefit")) else ""
    if gain and re.search(r"\d", gain) and len(gain) <= 14:
        via = f", le code {de(cr)}" if cr else ""
        if i % 2:
            return {"kicker": kicker, "lignes": ["tu paies plein pot", f"chez {m} ?", gain], "hl": 2,
                    "modele": "interpellation", "phrase": f"Tu paies encore plein pot chez {m} ? {gain} avec ce code."}
        lignes = [gain, f"chez {m}"] + ([f"le code {de(cr)}"] if cr else [])
        return {"kicker": kicker, "lignes": lignes, "hl": 0, "modele": "remise d'abord",
                "phrase": f"{gain} chez {m}{via}."}
    modeles = []
    if cr:
        modeles.append(("fan", ["fan", f"{de(cr)} ?", "voilà le code."], 1))
    modeles.append(("plein pot", ["tu paies encore", "plein pot chez", f"{m} ?"], 2))
    modeles.append(("ne commande pas", ["ne commande pas", f"chez {m}", "sans ce code."], 1))
    if cr:
        modeles.append(("le code de", ["le code", de(cr), f"chez {m}."], 1))
    nom, lignes, hl = modeles[i % len(modeles)]
    phrases = {"fan": f"Fan {de(cr)} ? Voilà le code.", "plein pot": f"Tu paies encore plein pot chez {m} ?",
               "ne commande pas": f"Ne commande pas chez {m} sans ce code.", "le code de": f"Le code {de(cr)} chez {m}."}
    return {"kicker": kicker, "lignes": lignes, "hl": hl, "modele": nom, "phrase": phrases[nom]}


def mois_fr(day):
    return f"{MOIS[day.month - 1]} {day.year}"


def texts_offer(o, day, bonus=False):
    # Les captions commencent par « Code promo <marque> <mois> » : c'est ce que les gens tapent dans la
    # recherche TikTok / Instagram / YouTube (premier visiteur venu de la recherche : « code promo betclic »).
    c = None if bonus else case_avent(day)
    gain_txt = f"-{o['pct']} %" if o["pct"] else (o.get("gain") or "")
    clair = render.first_clause(o.get("benefit") or "", 60).rstrip(" .")
    if not gain_txt and clair and not clair.endswith("…"):
        gain_txt = clair
    head = f"Code promo {o['brand']} {mois_fr(day)}" + (f" : {gain_txt}" if gain_txt else "")
    via = f"Le code {de(o['creator'])}." if o["creator"] else ""
    avent = f"🎁 Case n°{c} du calendrier de l'avent Backed : un code de créateur par jour jusqu'au 24 décembre.\n" if c else ""
    fin_tag = " #calendrierdelavent" if c else " #bonplan"
    tags = f"#codepromo #codepromo{tag(o['brand'])[1:]} {tag(o['brand'])}" + (f" {tag(o['creator'])}" if o["creator"] else "") + fin_tag
    # Instagram n'accepte plus que 5 hashtags par publication (depuis déc. 2025) : sans #codepromo<marque>
    insta_tags = f"#codepromo {tag(o['brand'])}" + (f" {tag(o['creator'])}" if o["creator"] else "") + fin_tag + " #bonplan" * (not c) + " #reduction" * bool(c)
    # La phrase de l'accroche (ce que dit l'écran) ouvre la légende ; « Code promo <marque> <mois> » suit
    # juste après, pour la recherche TikTok / Instagram.
    phrase = (o.get("accroche") or {}).get("phrase")
    ouvre = f"{phrase}\n" if phrase else ""
    tiktok = (f"{ouvre}{head}, avec le code {o['code']} ⚡\n{avent}{via} {SIGN_LINK} → backed.fr\n{CTA_LIGNE}\n\n{tags}").replace("\n ", "\n")
    insta = (f"{ouvre}{head} ⚡\n{render.short(o['benefit'], 120)}\nCode {o['code']}"
             + (f", partagé par {o['creator']}" if o["creator"] else "")
             + f".\n\n{avent}{CTA_LIGNE}\n\n{SIGN_LINK} → lien en bio\n\n{insta_tags}")
    return tiktok, insta


def top_sub(items=None):
    """Sous-titre du top 3 (vidéo) : les marques les plus recherchées (Search Console)."""
    return "Les codes en tendance"


def texts_top(items):
    def gain(o):
        return render.first_clause(o["benefit"], 80).rstrip(" .") if o["benefit"] else ""

    def via(o):
        return f", partagé par {o['creator']}" if o["creator"] else ""

    lines = "\n".join(f"{i + 1}. {o['brand']} — {o['code']}" for i, o in enumerate(items))
    rich_insta = "\n\n".join(f"{i + 1}. {o['brand']}" + (f" : {gain(o)}" if gain(o) else "") + f"\nCode {o['code']}{via(o)}"
                              for i, o in enumerate(items))
    n = len(items)  # marques les plus en hausse dans la Search Console cette semaine
    head_tt, head_ig = f"Les {n} codes promo en tendance cette semaine. 🔥", f"Les {n} codes promo en tendance cette semaine 🔥"
    tiktok = (f"{head_tt}\n{lines}\n"
              f"Enregistre pour plus tard. {SIGN}\n\n#codepromo #bonplan #youtube")
    insta = (f"{head_ig}\n\n{rich_insta}\n\n"
             f"Enregistre ce post. {SIGN_LINK} → lien en bio\n\n#codepromo #bonplan #youtube")
    return tiktok, insta


def post_item(o):
    """Une offre pour les posts image (ticket, tampon) : créateur, marque, gain court, code."""
    return {"creator": o["creator"], "brand": o["brand"], "gain": couverture.gain_court(o), "code": o["code"]}


def texts_ticket(items, numero):
    lines = "\n".join(f"• {o['creator']} × {o['brand']} : {o['gain']} avec {o['code']}" for o in items)
    insta = (f"Ticket N°{numero} 🧾 Les {len(items)} codes de la semaine, vérifiés :\n\n{lines}\n\n"
             f"Enregistre ce ticket pour ton prochain achat. {SIGN_LINK} → lien en bio\n\n"
             "#codepromo #bonplan #reduction #youtube #backed")
    tiktok = (f"Ticket N°{numero} 🧾 les {len(items)} codes de la semaine, vérifiés. Enregistre-le pour ton prochain achat.\n"
              f"{SIGN_LINK} → backed.fr\n\n#codepromo #bonplan #reduction #youtube #backed")
    return tiktok, insta


def texts_tampon(o):
    insta = (f"Le code le plus copié de la semaine sur Backed ✓\n\n{o['creator']} × {o['brand']} : {o['gain']} avec le code "
             f"{o['code']}.\n\n{SIGN_LINK} → lien en bio\n\n#codepromo {tag(o['brand'])} {tag(o['creator'])} #bonplan #backed")
    tiktok = (f"Le code le plus copié de la semaine ✓ {o['creator']} × {o['brand']} : {o['gain']}, code {o['code']}.\n"
              f"{SIGN_LINK} → backed.fr\n\n#codepromo {tag(o['brand'])} {tag(o['creator'])} #bonplan #backed")
    return tiktok, insta


def texts_calendrier():
    insta = ("🎁 Le calendrier de l'avent Backed est ouvert : 24 jours, 24 codes.\n\n"
             "Chaque matin (7h30, 9h le week-end), une case s'ouvre : le code d'un créateur que tu suis, vérifié, pour tes "
             "cadeaux de Noël. Case n°1 demain matin.\n\nActive les notifications pour ne rater aucune case.\n"
             "💬 Une marque à trouver pour tes cadeaux ? Écris-la en commentaire, on te trouve le code de ton créateur.\n\n"
             f"{SIGN_LINK} → lien en bio\n\n#calendrierdelavent #codepromo #noel #cadeaudenoel #bonplan")
    tiktok = ("Le calendrier de l'avent Backed : 24 jours, 24 codes 🎁 Chaque matin, le code d'un créateur. "
              "Case n°1 demain à 7h30, abonne-toi pour ne rater aucune case.\n"
              "💬 Une marque à trouver pour tes cadeaux ? Écris-la en commentaire.\n\n"
              "#calendrierdelavent #codepromo #noel #cadeaudenoel #bonplan")
    return tiktok, insta


def texts_gonfle(o, day):
    c = case_avent(day)
    via = f", le code {de(o['creator'])}" if o["creator"] else ""
    detail = render.first_clause(o.get("benefit") or "", 80).rstrip(" .")
    avent = f"🎁 Case n°{c} du calendrier de l'avent Backed.\n" if c else ""
    base = f"Le prix dégonfle 🎈 Code promo {o['brand']} {mois_fr(day)} : -{o['pct']} % avec le code {o['code']}{via}."
    insta = (f"{base}\n{detail}.\n\n{avent}{CTA_LIGNE}\n\n{SIGN_LINK} → lien en bio\n\n"
             f"#codepromo {tag(o['brand'])}" + (f" {tag(o['creator'])}" if o["creator"] else "") + " #calendrierdelavent #reduction")
    tiktok = (f"{base}\n{avent}{SIGN_LINK} → backed.fr\n{CTA_LIGNE}\n\n"
              f"#codepromo #codepromo{tag(o['brand'])[1:]} {tag(o['brand'])}" + (f" {tag(o['creator'])}" if o["creator"] else "") + " #calendrierdelavent")
    return tiktok, insta


def texts_commentaire():
    tiktok = ("Écris une marque en commentaire 👇 on te répond avec le code de ton créateur, vérifié. "
              "Parfait pour les cadeaux de Noël.\n\n#codepromo #bonplan #noel #cadeaudenoel #backed")
    insta = ("Écris une marque en commentaire 👇\nOn te répond avec le code de ton créateur, vérifié. "
             f"Parfait pour les cadeaux de Noël.\n\n{SIGN_LINK} → lien en bio\n\n#codepromo #bonplan #noel #cadeaudenoel #backed")
    return tiktok, insta


def block_special(title, name, tiktok, insta, quand="Reel Instagram et TikTok à 12h"):
    """Vidéo spéciale (décembre) : Reel Instagram et TikTok à 12h (le lancement du calendrier : la veille, 20h)."""
    return (f"## {title}\n\nVidéo spéciale : `{name}` ({quand})\n\n"
            f"**TikTok**\n```\n{tiktok}\n```\n\n**Instagram**\n```\n{insta}\n```\n\n")


def block_post(title, stem, tiktok, insta):
    files = (f"Images : `{stem}-instagram.png` (post Instagram 4:5) · `{stem}-tiktok.png` (TikTok, mode photo)\n")
    return f"## {title}\n\n{files}\n**TikTok**\n```\n{tiktok}\n```\n\n**Instagram**\n```\n{insta}\n```\n\n"


def texts_youtube(o, day=None, bonus=False):
    """Titre (100 caractères max) et description du Short YouTube. Le titre suit la recherche : « code promo
    <marque> <mois> <année> », la remise, puis le code."""
    gain = o["disc"] or o.get("gain") or render.hook_gain(o.get("benefit") or "", 50).rstrip(" .…")
    title = f"Code promo {o['brand']}" + (f" {mois_fr(day)}" if day else "") + (f" : {gain}" if gain else "")
    if len(title) + len(o["code"]) + 9 <= 100:
        title += f" (code {o['code']})"
    c = case_avent(day) if day and not bonus else None
    desc = ((o["benefit"] + "\n" if o["benefit"] else "")
            + f"Code : {o['code']}" + (f", partagé par {o['creator']} dans sa vidéo YouTube" if o["creator"] else "")
            + f"\n👉 backed.fr/marque/{o['slug']}\n\n"
            + (f"🎁 Case n°{c} du calendrier de l'avent Backed : un code par jour jusqu'au 24 décembre.\n" if c else "")
            + f"{CTA_LIGNE}\n\n{SIGN} Tous les codes promo des créateurs YouTube, "
            f"au même endroit. Gratuit, sans compte.\n\n#codepromo #codepromo{tag(o['brand'])[1:]} #bonplan #shorts")
    return title[:100], desc


def texts_youtube_top(items):
    what = "en tendance"
    title = f"Les {len(items)} codes promo {what} cette semaine : " + ", ".join(o["brand"] for o in items)
    if len(title) > 100:
        title = f"Les {len(items)} codes promo {what} cette semaine"
    desc = ("\n".join(f"{i + 1}. {o['brand']} — code {o['code']}" + (f" ({o['creator']})" if o["creator"] else "")
                       for i, o in enumerate(items))
            + f"\n\n{SIGN} Tous les codes → backed.fr\n\n#codepromo #bonplan #shorts")
    return title, desc


def ranking_note(items, since, source):
    """Ce sur quoi repose le top 3, pour vérifier avant de publier (pas publié)."""
    rows = "\n".join(f"| {i + 1} | {o['brand']} | {o.get('trend_rank', '?')} | {o['code']} | {o['creator'] or '—'}"
                     f"{' ⭐' if o.get('gros') else ''} | {o['week']} | {o['clicks']} |" for i, o in enumerate(items))
    return (f"Classement : {source}, qui ont un code valable toute la semaine ; pour chacune, le code de son plus gros "
            f"créateur (⭐ : au moins {GROS // 1_000_000} M d'abonnés YouTube), sinon son code le plus copié. Au moins un "
            "gros créateur dans le top 3.\n\n"
            "| # | Marque | Rang (hausse) | Code | Créateur | Clics 7 jours | Clics au total |\n"
            f"|---|---|---|---|---|---|---|\n{rows}\n")


SOURCE_GSC = "les marques dont la page backed.fr monte le plus dans la Search Console (impressions des 7 derniers jours)"
SOURCE_SECOURS = "⚠️ Search Console indisponible cette semaine : marques de secours de scripts/reels/tendances.txt"


def block(title, video, tiktok, insta, yt=None):
    files = f"Vidéo : `{video}` — TikTok + Reel Instagram + story Instagram (la même vidéo) + YouTube Shorts\n"
    out = (f"## {title}\n\n{files}\n"
           f"**TikTok**\n```\n{tiktok}\n```\n\n**Instagram**\n```\n{insta}\n```\n\n")
    if yt:
        out += f"**YouTube Shorts** — titre\n```\n{yt[0]}\n```\nDescription\n```\n{yt[1]}\n```\n\n"
    return out


# ------------------------------------------------------------------ aperçu (pour vérifier sans télécharger le zip)
def preview_sheet(rows, path, w=270):
    """Planche JPEG : une ligne d'images par entrée (vidéos : accroche, code, fin)."""
    from PIL import Image
    if not rows:
        return
    h_of = lambda im: int(im.height * w / im.width)  # noqa: E731
    H = sum(max(h_of(im) for im in r) + 16 for r in rows)
    Wd = max(len(r) for r in rows) * (w + 16)
    sheet = Image.new("RGB", (Wd, H), (255, 255, 255))
    y = 0
    for r in rows:
        for i, im in enumerate(r):
            sheet.paste(im.convert("RGB").resize((w, h_of(im))), (i * (w + 16), y))
        y += max(h_of(im) for im in r) + 16
    sheet.save(path, quality=82)


def video_stills(shots):
    t, out = 0.0, []
    for dur, _ in shots:
        out.append(render.render(shots, t + min(dur - 0.05, max(1.2, dur * 0.7))))
        t += dur
    return out


# ------------------------------------------------------------------ main
def next_sunday(today):
    return today + dt.timedelta(days=(6 - today.weekday()) % 7 or 7)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out/semaine")
    ap.add_argument("--fixture", help="JSON {offers, brands, creators} au format de l'API Airtable (pour tester)")
    ap.add_argument("--start", help="Dimanche de la semaine (AAAA-MM-JJ), jour du top 3 ; codes du jour du lundi au samedi "
                                    "suivants. Par défaut le prochain dimanche. Lot spécial : premier jour des marques imposées")
    ap.add_argument("--no-video", action="store_true", help="Ne génère que publications.md")
    ap.add_argument("--preview", help="Dossier où écrire un aperçu léger (planches JPEG + publications.md)")
    ap.add_argument("--no-logo", action="store_true", help="Ne télécharge pas les logos des marques")
    ap.add_argument("--classique", action="store_true", help="Anciennes vidéos (Pillow) au lieu des vidéos premium (Chromium)")
    ap.add_argument("--marques", help="Marques imposées, séparées par des virgules, un jour chacune à partir de --start "
                                      "(lot spécial : pas de top 3). « Marque » prend le code de son plus gros créateur, « Marque:CODE » impose un code, "
                                      "« Marque:CODE@AAAA-MM-JJ » impose aussi le jour (plusieurs codes le même jour possibles)")
    a = ap.parse_args()

    data = json.load(open(a.fixture, encoding="utf-8")) if a.fixture else load_from_airtable()
    start = dt.date.fromisoformat(a.start) if a.start else next_sunday(dt.date.today())
    # Le top 3 sort le dimanche (le week-end), puis un « Code du jour » du lundi au samedi. Lot spécial : un jour par
    # marque imposée, à partir de --start.
    # Décembre (décision de Louis du 30/11) : pas de top 3. Il ne faisait pas mieux qu'un code seul (médiane ~250 vues sur
    # TikTok) et n'a jamais été enregistré ; le dimanche devient une case du calendrier comme les autres : 7 codes du jour.
    sans_top = start.month == 12 and not a.marques
    first = 0 if (a.marques or sans_top) else 1
    week_end = (start + dt.timedelta(days=6)).isoformat()  # samedi : dernier « Code du jour »
    top_day = start  # le dimanche (deux jours après le vendredi où le script tourne)
    only = a.marques.split(",") if a.marques else None
    trending, source = (None, SOURCE_GSC) if only else (trends_search_console(), SOURCE_GSC)
    if trending is None and not only:
        trending, source = trends(), SOURCE_SECOURS
    subs = data.get("subs") or youtube_subscribers(data)   # fixture : {"subs": {id du créateur: abonnés}}
    recent = set() if (only or a.fixture) else last_lot_codes(f"semaine du {date_fr(start)}")
    print(f"⭐ Gros créateurs (au moins {GROS // 1_000_000} M d'abonnés YouTube) : "
          f"{sum(v >= GROS for v in subs.values())} parmi les {len(subs)} créateurs des offres actives", flush=True)
    # Une marque sans logo net (au moins 64 px) n'est pas choisie : la vidéo afficherait son initiale.
    has_logo = None if (a.no_logo or a.fixture) else (
        lambda o: logos.fetch(o["brand"], o["website"], o["logo_urls"], o["slug"]) is not None)
    daily, top, n_offers, n_creators, since, missing = pick_offers(data, dt.date.today(), valid_until=week_end, only=only,
                                                                   trending=trending, subs=subs, recent=recent,
                                                                   has_logo=has_logo, n_daily=7 if sans_top else 6,
                                                                   n_top=0 if sans_top else 3)
    if not daily:
        sys.exit("Aucune offre active avec code et marque : rien à générer.")
    # Pas de chiffre qui bouge chaque jour dans les vidéos : elles sont générées le vendredi pour toute la semaine.
    proof = "Les codes promo de tes créateurs YouTube"
    os.makedirs(a.out, exist_ok=True)
    # Logos haute définition, téléchargés maintenant (le champ Logo d'Airtable est souvent un favicon de 32 px)
    logo_log = []
    for o in daily + top:
        o["logo"] = None if a.no_logo else logos.fetch(o["brand"], o["website"], o["logo_urls"], o["slug"])
        logo_log.append(f"{o['brand']} : " + (f"{o['logo'].width}×{o['logo'].height} px" if o["logo"] else "pas de logo net"))
    print("🖼️  Logos — " + " · ".join(dict.fromkeys(logo_log)), flush=True)
    vid_rows = []

    # Vidéos premium (pages HTML rendues dans Chromium, voir scripts/motion) ; --classique : anciennes vidéos Pillow.
    mot = None
    if not a.classique:
        import moteur
        mot = moteur.Moteur().__enter__()

    def make_video(kind, payload, path, variante):
        """Renvoie (durée, ou None sans vidéo ; images pour l'aperçu)."""
        if mot:
            tpl, data = (("code_du_jour.html", moteur.offer_data(payload)) if kind == "offre"
                         else ("top3.html", moteur.top_data(payload, kicker=top_sub(payload).upper())))
            dur = None if a.no_video else mot.video(tpl, data, path, variante=variante)
            return dur, mot.images(tpl, data)
        shots = (render.offer_shots(payload, proof) if kind == "offre"
                 else render.top_shots(payload, proof, sub=top_sub(payload) + "."))
        dur = None if a.no_video else render.encode(shots, path, variante=variante)
        return dur, video_stills(shots)

    md = [f"# Publications Backed — semaine du {date_fr(start)}\n",
          f"Généré automatiquement depuis Airtable le {dt.date.today().isoformat()} : {n_offers} offres actives, "
          "une par marque, valables jusqu'au samedi. "
          + ("Décembre : pas de top 3, un code du jour tous les jours, dimanche compris. " if sans_top else
             f"Top 3 : {source}, qui ont un code valable, avec au moins un gros créateur. ")
          + f"Codes du jour : d'abord les gros "
          f"créateurs (⭐ au moins {GROS // 1_000_000} M d'abonnés YouTube ; celui du top 3 a aussi sa vidéo seule), puis "
          "les autres marques en hausse, puis les plus copiées (clics des 7 derniers jours, puis au total) ; les codes "
          "des lots précédents passent après. "
          + "Le nombre de nouvelles offres par jour n'a pas d'importance : 1 vidéo par jour, toujours.\n"]
    # Le top 3 d'abord : il se publie le dimanche, avec le classement de la semaine qui se termine.
    if len(top) < 2 and not only and not sans_top:
        md.append(f"## {date_fr(top_day)} — Top 3 de la semaine\n\n⚠️ Pas de top 3 : moins de 2 marques en hausse "
                  "ont un code valable cette semaine.\n")
    if len(top) >= 2:
        name = f"00-{top_day.isoformat()}-top{len(top)}.mp4"
        dur, stills = make_video("top", top, os.path.join(a.out, name), 3)
        if dur:
            # Première image = couverture TikTok : « TOP 3 », logos, marques et créateurs.
            couverture.appliquer(os.path.join(a.out, name), couverture.top(top))
            print(f"✅ {name} ({dur:.1f} s)", flush=True)
        vid_rows.append(stills)
        md.append(block(f"{date_fr(top_day)} — Top {len(top)} de la semaine", name, *texts_top(top),
                        yt=texts_youtube_top(top)))
        md.append(ranking_note(top, since, source))
    if missing:
        names = {(r["fields"].get("slug") or "").lower(): r["fields"].get("Name") for r in data["brands"]}
        shown = [names.get(k) or k for k in missing[:10]]
        md.append("### Marques en hausse sans code valable cette semaine\n\n" + ", ".join(shown)
                  + "\n\nRecherchées sur backed.fr, mais pas de code actif valable jusqu'au samedi : un code à ajouter ?\n")
    if getattr(pick_offers, "no_logo", None):
        md.append("### Marques écartées faute de logo net\n\n" + ", ".join(pick_offers.no_logo)
                  + "\n\nAjouter un logo carré (au moins 180 px) dans scripts/reels/logos/<slug>.png ou son adresse "
                  "dans scripts/reels/logos/sources.json.\n")
    jour_de = lambda i, o: o.get("jour") or start + dt.timedelta(days=first + i)  # noqa: E731
    for i, o in enumerate(daily):
        day = jour_de(i, o)
        stem = f"{i + 1:02d}-{day.isoformat()}-{o['slug']}"
        name = f"{stem}.mp4"
        o["accroche"], o["cta"] = accroche(o, day, i), CTA
        dur, stills = make_video("offre", o, os.path.join(a.out, name), i % 4)
        if dur and o.get("creator"):
            # Première image = couverture TikTok (thumbnailOffset 0) : créateur, logo et marque, remise.
            couverture.appliquer(os.path.join(a.out, name), couverture.offre(o))
        if dur:
            print(f"✅ {name} ({dur:.1f} s)", flush=True)
        vid_rows.append(stills)
        star = f" (⭐ {o['creator']})" if o.get("gros") else ""
        acc = o["accroche"]
        md.append(block(f"{date_fr(day)} — {o['brand']}{star}", name, *texts_offer(o, day), yt=texts_youtube(o, day))
                  + f"Accroche (modèle « {acc['modele']} ») : {' / '.join(acc['lignes'])}\n")
    for i in range(len(daily), 0 if only else 6):  # pas assez d'offres valables toute la semaine
        day = start + dt.timedelta(days=first + i)
        md.append(f"## {date_fr(day)} — pas de nouvelle vidéo\n\nPas assez d'offres valables toute la semaine : "
                  "republie la vidéo qui a le mieux marché, ou saute ce jour.\n")
    # Rythme du 12/12 : 3 TikTok et 2 Shorts par jour. En plus du code du jour, deux codes d'autres marques :
    # 12h30 sur TikTok, 18h sur TikTok et YouTube Shorts.
    if not only:
        pris = {o["brand"].lower() for o in daily + top}
        for heure, sur_youtube in (("12h30", False), ("18h00", True)):
            extra = pick_offers(data, dt.date.today(), valid_until=week_end, trending=trending, subs=subs,
                                recent=recent, has_logo=has_logo, n_daily=len(daily), n_top=0, exclude=pris)[0]
            pris |= {o["brand"].lower() for o in extra}
            # décalage d'un jour le soir : pas le même créateur à midi et le soir
            if sur_youtube:
                extra = extra[1:] + extra[:1]
            for i, o in enumerate(extra):
                day = start + dt.timedelta(days=first + i)
                name = f"{i + 1:02d}b-{day.isoformat()}-{heure}-{o['slug']}.mp4"
                o["logo"] = None if a.no_logo else logos.fetch(o["brand"], o["website"], o["logo_urls"], o["slug"])
                # 12h30 décalé d'un cran : chaque jour mélange « remise d'abord » et « interpellation »
                o["accroche"], o["cta"] = accroche(o, day, i + (heure == "12h30"), bonus=True), CTA
                dur, stills = make_video("offre", o, os.path.join(a.out, name), (i + 2) % 4)
                if dur and o.get("creator"):
                    couverture.appliquer(os.path.join(a.out, name), couverture.offre(o))
                if dur:
                    print(f"✅ {name} ({dur:.1f} s)", flush=True)
                vid_rows.append(stills)
                tiktok = texts_offer(o, day, bonus=True)[0]
                bloc = (f"## {date_fr(day)} — Bonus {heure} : {o['brand']}\n\nVidéo bonus : `{name}` "
                        f"(TikTok{' + YouTube Shorts' if sur_youtube else ''})\n\n**TikTok**\n```\n{tiktok}\n```\n\n"
                        f"Accroche (modèle « {o['accroche']['modele']} ») : {' / '.join(o['accroche']['lignes'])}\n\n")
                if sur_youtube:
                    titre, desc = texts_youtube(o, day, bonus=True)
                    bloc += f"**YouTube Shorts** — titre\n```\n{titre}\n```\nDescription\n```\n{desc}\n```\n\n"
                md.append(bloc)
    # Posts image (Instagram + TikTok mode photo), dans la grille de novembre 2026 : le tampon « le plus copié » du
    # mercredi et le ticket de caisse du dimanche suivant (les codes déjà sortis dans la semaine, rien d'avance).
    post_files = []
    avent = any(case_avent(start + dt.timedelta(days=first + k)) for k in range(7))
    if mot and daily and not only and not avent:   # décembre (calendrier de l'avent) : tout en vidéo, pas de posts image
        import posts
        rendu = posts.Posts(browser=mot._browser)
        md.append("# Posts image\n\nPublier en post Instagram (pas en Reel) et en post photo TikTok.\n")
        plus = getattr(pick_offers, "plus_copie", None)
        if plus:
            day = start + dt.timedelta(days=first + 2)
            stem = f"03b-{day.isoformat()}-tampon-{plus['slug']}"
            item = post_item(plus)
            post_files += rendu.rendre(posts.tampon(item, sous=day.strftime("%d.%m.%Y")), os.path.join(a.out, stem))
            clics = f", {plus['week']} clics en 7 jours" if plus["week"] else ""
            md.append(block_post(f"{date_fr(day)} — Tampon : le code le plus copié ({plus['brand']}{clics})", stem,
                                 *texts_tampon(item)))
        lundi, samedi = start + dt.timedelta(days=first), start + dt.timedelta(days=first + len(daily) - 1)
        day = start + dt.timedelta(days=first + 6)   # le dimanche qui suit le samedi
        numero = lundi.isocalendar()[1]
        items = [post_item(o) for o in daily]
        stem = f"07-{day.isoformat()}-ticket-n{numero}"
        post_files += rendu.rendre(posts.ticket(items, numero, posts.periode_fr(lundi, samedi)), os.path.join(a.out, stem))
        md.append(block_post(f"{date_fr(day)} — Ticket N°{numero} (les codes de la semaine)", stem, *texts_ticket(items, numero)))
        print(f"🧾 posts image : {', '.join(os.path.basename(p) for p in post_files)}", flush=True)
    # Décembre : tout en vidéo (special.html), dans la DA « grille ». Lancement du calendrier de l'avent le 1er ; chaque
    # jour, avec le code du jour, le ticket à gratter en story vidéo (il révèle le code et la remise) ; un jour par lot,
    # « écris une marque » (les commentaires) ; un autre, la plus grosse remise de la semaine en chiffre gonflé.
    # Vidéos spéciales : Reel Instagram à 10h et TikTok à 12h (voir plan_buffer.py).
    jours = [(jour_de(i, o), o) for i, o in enumerate(daily)]
    if mot and any(case_avent(d) for d, _ in jours):
        import special
        md.append("# Décembre : calendrier de l'avent, à gratter, gonflé, commentaires\n\nTout en vidéo 9:16. Code du "
                  "jour à 7h30 (9h le week-end). Vidéos spéciales : Reel Instagram et TikTok à 12h. Ticket à gratter : story "
                  "Instagram vidéo, sans lien, avec le code du jour (7h30 ; 9h le week-end) : la pièce révèle le code.\n")
        noms = []

        def spe(data, nom):
            path = os.path.join(a.out, nom)
            if not a.no_video:
                mot.video("special.html", data, path)
                print(f"✅ {nom}", flush=True)
            vid_rows.append(mot.images("special.html", data))
            noms.append(path)

        dates = sorted({d for d, _ in jours if case_avent(d)})
        autres = [d for d in dates if d.day != 1]
        dec1 = any(d.day == 1 for d in dates)
        # « écris une marque » : le lendemain du lancement, sinon le 2e jour du lot
        ecris = autres[0] if dec1 and autres else (autres[1] if len(autres) > 1 else None)
        for i, (d, o) in enumerate(jours):
            c = case_avent(d)
            if c:
                nom = f"{i + 1:02d}g-{d.isoformat()}-gratte-{o['slug']}.mp4"
                h = "9h" if d.weekday() >= 5 else "7h30"
                spe(special.gratte(o, couverture.gain_court(o), c), nom)
                md.append(f"## {date_fr(d)} — Story à gratter ({h}, case {c})\n\n"
                          f"Story vidéo : `{nom}` (story Instagram, sans lien : la pièce révèle le code et la remise)\n")
        if dec1:
            d = next(d for d in dates if d.day == 1)
            veille = d - dt.timedelta(days=1)   # lancement la veille à 20h : « case n°1 : demain, 7h30. »
            nom = f"00c-{veille.isoformat()}-calendrier.mp4"
            spe(special.calendrier(1, "demain, 9h." if d.weekday() >= 5 else "demain, 7h30."), nom)
            md.append(block_special(f"{date_fr(veille)} — Lancement du calendrier de l'avent", nom, *texts_calendrier(),
                                    quand="Reel Instagram et TikTok à 20h"))
        if ecris:
            sortis = [o for d, o in jours if d < ecris] or [o for d, o in jours if d != ecris]
            bulles = [{"q": f"code promo {o['brand']} ?", "r": f"{o['code']}, le code {de(o['creator'])} : {couverture.gain_court(o)}"
                       if o["creator"] else f"{o['code']} : {couverture.gain_court(o)}"} for o in sortis[-2:]]
            nom = f"{[x[0] for x in jours].index(ecris) + 1:02d}c-{ecris.isoformat()}-ecris-une-marque.mp4"
            spe(special.typo(["ÉCRIS", "UNE", "MARQUE."], "acide", "en commentaire ↓ on te trouve le code", bulles=bulles,
                             cover=["UNE MARQUE À TROUVER ?", "écris-la en commentaire", "on te trouve le code de ton créateur"]), nom)
            md.append(block_special(f"{date_fr(ecris)} — Écris une marque (commentaires)", nom, *texts_commentaire()))
        gros = [(d, o) for d, o in jours if o["pct"] and o["pct"] >= 15 and case_avent(d) and d.day != 1 and d != ecris
                and os.path.exists(os.path.join(special.FONDS, f"gonfle-{o['pct']}-alpha.webp"))]
        if gros:
            d, o = max(gros, key=lambda x: x[1]["pct"])
            nom = f"{[x[1] for x in jours].index(o) + 1:02d}c-{d.isoformat()}-gonfle-{o['slug']}.mp4"
            spe(special.gonfle(o, o["pct"], case_avent(d)), nom)
            md.append(block_special(f"{date_fr(d)} — Gonflé : la plus grosse remise de la semaine", nom, *texts_gonfle(o, d)))
        post_files += noms
        print(f"🎁 décembre : {', '.join(os.path.basename(p) for p in noms)}", flush=True)
    if not only and (start + dt.timedelta(days=7)).month != 12:
        md.append(f"## {date_fr(start + dt.timedelta(days=7))} — Top 3\n\nIl sera généré le vendredi soir d'avant, avec "
                  "les chiffres de la semaine : c'est le premier fichier du lot suivant.\n")

    if mot:
        mot.__exit__(None, None, None)
    with open(os.path.join(a.out, "publications.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    print(f"📝 {os.path.join(a.out, 'publications.md')}")
    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        preview_sheet(vid_rows, os.path.join(a.preview, "videos.jpg"))
        with open(os.path.join(a.preview, "publications.md"), "w", encoding="utf-8") as f:
            f.write("\n".join(md))
        for p in post_files:
            if p.endswith("-instagram.png"):
                from PIL import Image
                Image.open(p).convert("RGB").resize((540, 675)).save(os.path.join(a.preview, os.path.basename(p)[:-4] + ".jpg"), quality=85)
        with open(os.path.join(a.preview, "logos.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(dict.fromkeys(logo_log)) + "\n")
        print(f"👀 aperçu dans {a.preview}")


if __name__ == "__main__":
    main()
