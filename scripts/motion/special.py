"""Vidéos spéciales (special.html) : données et rendu. Utilisé par generate_week.py (décembre) et en ligne de commande.

  python3 scripts/motion/special.py typo --mots CYBER MON DAY. --fond violet --pied "les codes de tes créateurs" \\
      --lignes "avant de payer," "vérifie le code" "de ton créateur." --out out/cyber-monday.mp4
"""
import argparse
import base64
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FONDS = os.path.join(HERE, "fonds")
# zone argentée du ticket à gratter dans fonds/gratter-9x16.jpg (coins haut-gauche, haut-droit, bas-droit, bas-gauche)
QUAD_GRATTE = [[188, 848], [722, 806], [770, 1056], [212, 1100]]


def data_uri(nom, mime=None):
    mime = mime or ("image/webp" if nom.endswith(".webp") else "image/jpeg")
    return f"data:{mime};base64," + base64.b64encode(open(os.path.join(FONDS, nom), "rb").read()).decode()


def de(nom):
    return ("d'" if nom[:1].lower() in "aeiouyhéèêàâîôû" else "de ") + nom


def kicker(case):
    return f"CALENDRIER DE L'AVENT · CASE {case}" if case else "CODE DU JOUR"


def typo(mots, fond="violet", pied="", lignes=None, bulles=None, cover=None):
    return {"type": "typo", "mots": mots, "fond": fond, "hl": True, "pied": pied, "lignes": lignes, "bulles": bulles,
            "outro": True, "cover": cover}


def gonfle(o, pct, case=None):
    nom = f"gonfle-{pct}-alpha.webp"
    if not os.path.exists(os.path.join(FONDS, nom)):
        return None
    return {"type": "gonfle", "png": data_uri(nom), "kicker": kicker(case), "marque": o["brand"], "createur": o.get("creator") or "",
            "code": o["code"], "outro": True, "cover": ["LE PRIX DÉGONFLE", f"-{pct} % chez {o['brand']}", f"code {o['code']}"]}


def calendrier(case=1):
    return {"type": "calendrier", "img": data_uri("cadeau-9x16.jpg"), "case": case, "outro": True,
            "cover": ["LE CALENDRIER DE L'AVENT", "24 jours. 24 codes.", "un code de créateur par jour"]}


def gratte(o, gain, case=None):
    return {"type": "gratte", "img": data_uri("gratter-9x16.jpg"), "quad": QUAD_GRATTE, "kicker": kicker(case),
            "marque": o["brand"], "createur": o.get("creator") or "", "gain": gain, "outro": False}


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    import moteur
    ap = argparse.ArgumentParser()
    ap.add_argument("type", choices=["typo"])
    ap.add_argument("--mots", nargs="+", required=True)
    ap.add_argument("--fond", default="violet", choices=["violet", "acide", "nuit"])
    ap.add_argument("--pied", default="")
    ap.add_argument("--lignes", nargs="+")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    with moteur.Moteur() as m:
        print(m.video("special.html", typo(a.mots, a.fond, a.pied, a.lignes, cover=[" ".join(a.mots[:-1]), a.mots[-1], a.pied]), a.out))
