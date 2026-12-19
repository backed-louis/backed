# Vidéos de la semaine (TikTok / Reels)

Génère chaque semaine 7 vidéos verticales (1080×1920) dans la DA « Chiffres et preuves », les visuels
qui vont avec, et le fichier `publications.md` avec les textes TikTok, Instagram et YouTube Shorts de
chaque jour. La phrase de Backed, « Avant de payer, passe par Backed. », termine chaque
vidéo, chaque visuel et chaque texte.

## Automatique

Le workflow **Vidéos de la semaine** tourne chaque vendredi vers 18h (heure de Paris en hiver), pour que le lot
soit prêt au réveil le samedi (GitHub retarde parfois les tâches planifiées de plusieurs heures).
Chaque run prépare :

- le top 3 du dimanche : « Les codes en tendance », les marques dont la page backed.fr monte le plus dans
  la Search Console (impressions des 7 derniers jours contre la moyenne des 4 semaines d'avant, au moins 30 impressions,
  `gsc.py`) qui ont un code valable jusqu'à la fin de la semaine suivante, dans l'ordre du classement (on descend dans
  la liste quand on n'a pas le code d'une marque), vidéo `00-…-top3.mp4` et textes en tête de `publications.md` ; juste
  après, les marques en hausse qui n'ont pas de code valable (un code à ajouter ?) ;
- du lundi au samedi suivants : 1 vidéo « Code du jour » par jour ;
- chaque vidéo se publie sur TikTok, en Reel et en story Instagram (la même vidéo), et en YouTube Shorts.
- la story Instagram porte un sticker lien suivi vers la page de la marque : `https://www.backed.fr/l/story/marque/<slug>`
  (champ `metadata.instagram.link` du post Buffer ; `https://www.backed.fr/l/story` pour le top 3). Les clics sont
  comptés dans la table Airtable « Liens suivis ». Liens des bios : `backed.fr/l/tiktok`, `/l/instagram`, `/l/youtube`.

Pas de carrousel de la semaine (arrêté en novembre 2026) : il donnait tous les codes d'avance, sans effet d'attente.
Chaque code sort le jour même, une seule fois.

## Test des accroches (depuis le lot du 27 décembre 2026)

Quand la remise est chiffrée, une vidéo sur deux ouvre sur la remise seule (« remise d'abord » : « -15 % chez Saily,
le code de Squeezie »), l'autre sur une interpellation qui garde la remise en géant (« tu paies plein pot chez Saily ?
-15 % »). Les bonus de 12h30 sont décalés d'un cran, pour que chaque jour mélange les deux. La même phrase ouvre la
légende TikTok et Instagram, juste avant « Code promo <marque> <mois> » (gardé pour la recherche) ; les titres YouTube
ne changent pas. Le relevé TikTok du lundi classe chaque vidéo dans le champ Accroche de la table Vidéos TikTok et
compare les médianes de vues ; conclusion prévue au relevé du 11 janvier 2027.

## Posts image (Instagram + TikTok mode photo)

Depuis fin novembre 2026, chaque lot prépare aussi deux posts image, dans la grille de la nouvelle identité (une paire de
couleurs par post, grain papier, tampon, ticket de caisse, typo géante ; maquette dans la planche de branding, page
« Instagram — grille test ») :

- **mercredi** : le tampon « LE PLUS COPIÉ · CODE VÉRIFIÉ » sur le code le plus copié des 7 derniers jours
  (`03b-…-tampon-<marque>`) ;
- **dimanche suivant** : le ticket de caisse « TICKET N°<semaine> » avec les codes sortis du lundi au samedi
  (`07-…-ticket-n<semaine>`) : rien n'est donné d'avance.

Chaque post sort en deux formats : `-instagram.png` (4:5, 1080 × 1350, post Instagram, pas un Reel) et `-tiktok.png`
(9:16, post photo TikTok). Le contenu tient dans la zone 3:4 que montrent les grilles des profils. Les textes sont dans
`publications.md`, section « Posts image ». Rendus par `scripts/motion/posts.py` (Chromium, comme les vidéos premium).

Pour les temps forts (Cyber Monday, Noël, soldes), un post typo géante à la demande :

```
python3 scripts/motion/posts.py typo --mots CYBER MON DAY. --fond violet --pied "les codes de tes créateurs" --out out/cyber
```

`--fond` : `violet`, `nuit` ou `acide` ; `--surligne-dernier` met le dernier mot sur une étiquette (ex. `PASSE PAR BACKED.`).

Les vidéos et les visuels montrent le logo de la marque. Il est téléchargé pendant le run : icône haute
définition du site (Google, 256 px, puis `apple-touch-icon`), sinon le logo d'Airtable. En dessous de 64 px,
pas de logo (la vidéo garde le nom de la marque seul). La liste est dans `logos.txt` de l'aperçu.

Un aperçu léger (planche `videos.jpg`, `publications.md`, `logos.txt`) est poussé sur
la branche `semaine-apercu`, remplacée à chaque run : pratique pour vérifier sans télécharger le zip.

Pour récupérer les fichiers : GitHub → onglet **Actions** → **Vidéos de la semaine** →
dernier run → en bas, **Artifacts** → `backed-semaine-N` (zip, gardé 30 jours).
Les textes s'affichent aussi directement dans le résumé du run.

Pour lancer à la main : **Actions → Vidéos de la semaine → Run workflow**
(champ optionnel : date du premier jour).

## Décembre 2026 : tout en vidéo, DA « grille »

Constat fin novembre : les vidéos plafonnaient autour de 200 vues sur TikTok et n'étaient regardées qu'une seconde en
moyenne. Depuis le 30 novembre, tout sort en vidéo 9:16, dans la DA « grille » : aplats violet / acide / nuit, grain
papier, typo géante, surligneur acide, tampon. Pas de posts image pendant le calendrier (ni tampon, ni ticket).

- **Code du jour** (`code_du_jour.html`, ~9 s) : cinq plans en coupe franche, chacun monte du bas en 0,16 s :
  accroche (violet), l'offre (acide, la remise en géant), le code (nuit : le code se tape, le tampon « CODE VÉRIFIÉ »
  claque), « tu paies moins. et tu soutiens <créateur>. » (violet), la fin Backed. Quatre accroches tournent d'un jour à
  l'autre : « fan d'Amixem ? voilà le code. », « tu paies encore plein pot chez X ? », « ne commande pas chez X sans ce
  code. », « le code d'Amixem chez X. » (ligne « Accroche » de `publications.md`).
- **Horaires (depuis le 1er décembre, décision de Louis du 30/11)** : tout le matin. Code du jour à 7h30 (9h le
  week-end) sur TikTok, Reel, story avec lien et Short YouTube (30 min après) : un code sorti tôt a toute la journée
  pour être vu, copié, enregistré, et un calendrier de l'avent s'ouvre le matin. Nos TikTok de novembre ne montraient
  presque pas d'écart entre midi, 19h et 21h (médianes 200 à 255 vues) : l'heure compte moins que le rendez-vous.
  Vidéos spéciales à 12h ; story à gratter avec le code du jour, qui révèle le code (pas de teasing la veille,
  décision de Louis du 30/11).
- **Pas de top 3 en décembre** (décision de Louis du 30/11) : sur TikTok, le top 3 ne faisait pas mieux qu'un code
  seul (médiane ~250 vues sur 6 publications) et n'a jamais été enregistré ; il prenait aussi la place d'une case du
  calendrier. En décembre, le lot du vendredi fait donc 7 codes du jour, du dimanche au samedi (dimanche à 9h). À
  revoir en janvier (piste : « ça expire cette semaine »).
- **Vidéos spéciales** (`special.html` + `special.py`) : Reel Instagram et TikTok à 12h. L'image 0 est la
  première scène complète (couverture TikTok).
  - **Calendrier de l'avent**, lancé la veille du 1er à 20h (`00c-…-calendrier.mp4`) : la boîte cadeau 3D animée
    (couvercle qui saute, tickets qui jaillissent ; `fonds/cadeau-anim-9x16.mp4`, posé sous la page par le moteur),
    « 24 jours. 24 codes. », la grille des 24 cases, « case n°1 : demain, 7h30. ». Du 1er au 24, le code du jour est
    la case du jour.
  - **Écris une marque** (`NNc-…-ecris-une-marque.mp4`) le lendemain du lancement (sinon le 2e jour du lot) : typo
    géante sur acide, puis des bulles de commentaires avec les vrais codes déjà sortis. On répond aux demandes avec un
    lot spécial.
  - **Gonflé** (`NNc-…-gonfle-<marque>.mp4`) : la plus grosse remise de la semaine (15 % et plus, hors 1er et jour des
    commentaires). Le chiffre 3D détouré (`fonds/gonfle-<n>-alpha.webp` : 10, 15, 20, 25, 30, 40, 50) gonfle, puis
    « le prix dégonfle. » et il s'écrase ; la marque et le code.
- **À gratter** (`NNg-<jour du code>-gratte-<marque>.mp4`, 6 s) : story Instagram vidéo à 7h30 (9h le week-end),
  avec le code du jour, sans lien : la pièce gratte tout le ticket 3D et révèle le code et la remise (« AMIXEM15 /
  -15 % sur l'ensemble du site »), qui n'apparaissent nulle part ailleurs ; créateur et marque au-dessus, logo de la marque
  en badge sur le coin du ticket ; « copie-le
  sur backed.fr » une fois gratté.
- **Cyber Monday** et autres typos d'un jour : `python3 scripts/motion/special.py typo --mots CYBER MON DAY. …`.
- **Recherche** : légendes et titres YouTube commencent par « Code promo <marque> <mois> <année> », puis la remise et
  le code.
- **Lot spécial daté** : `--marques "Oral-B:AMIXEM15@2026-12-01,…"` impose le jour de chaque code (plusieurs le même
  jour possibles).

Les rendus 3D (boîte cadeau, ticket à gratter, chiffres gonflés) viennent du studio three.js de la planche de branding ;
ils sont stockés dans `scripts/motion/fonds/`.

## Programmation Buffer

`scripts/reels/plan_buffer.py --depuis AAAA-MM-JJ` donne le plan de publication (JSON) des lots en cours
(`semaine-fichiers`, `lot-special` ; pour un même jour, le lot le plus récent compte) : heures, textes, fichiers et
réglages Buffer. Le forfait gratuit de Buffer n'accepte que 10 publications programmées par réseau : une tâche
planifiée de Claude programme deux fois par jour ce qui manque pour les 2 jours suivants, dans la limite des places
libres.


- Offres `Active` et non expirées, avec un code et une marque (nom + slug), comme sur le site.
- Les plus copiées d'abord : clics des 7 derniers jours (clics actuels − relevé « Suivi quotidien » d'il y a
  7 jours), puis clics au total, puis les plus récentes. Les clics sont regroupés par `Slug`
  (marque + créateur), comme sur le site (`lib/classement.ts`).
- Une seule offre par marque : celle de son plus gros créateur s'il a au moins 1 M d'abonnés YouTube (« gros
  créateur », ⭐ dans `publications.md`), sinon la plus copiée. Les abonnés viennent de l'API YouTube (champ `Channel ID`
  de la table Creators, secret `YOUTUBE_API_KEY`) ; sans réponse, le lot se fait comme avant, sans cette priorité.
- Top 3 : au moins un gros créateur ; sinon la 3e place va à la marque en hausse suivante qui en a un.
- Couverture TikTok : la première image de chaque vidéo est une couverture dédiée, pensée pour la grille du profil
  (recadrage 3:4 au centre) : « LE CODE DE » + le créateur en très gros, le logo et la marque, puis la remise en énorme ;
  pour le top 3 : « TOP 3 », logos, marques et créateurs (`couverture.py`, 2 images ajoutées au début de la vidéo ;
  Louis veut voir le créateur et la marque, 27/11). Dans Buffer, mettre **`thumbnailOffset` 0** pour TikTok (première
  image, réglage par défaut de Buffer). Avec 1000 ms, les vidéos publiées du 23 au 26/11 ont eu l'en-tête de fin
  (barre de recherche vide, vers 6,5 s) au lieu de l'image à 1 s. Instagram : 1000 ms (la carte de remise).
  TikTok Studio permet d'importer une autre couverture sur une vidéo publiée, mais seulement dans les jours qui
  suivent la publication et une fois par jour (ça n'a plus marché à 5,5 jours le 27/11).
  `python3 scripts/reels/couverture.py --offre "Créateur" "Marque" logo.png "-10 %" couverture.jpg` donne l'image seule.
- Codes du jour : d'abord les gros créateurs (marques en hausse d'abord, puis les plus suivis), puis les autres marques
  en hausse dans la Search Console, puis les plus copiées ; les codes des lots précédents (branches `semaine-fichiers`
  et `lot-special`) passent après les autres. Pas les marques du top 3, sauf un gros créateur : il passe alors deux fois,
  seul et dans le top 3. Un seul code du jour par créateur dans la semaine ; à rang égal, une vraie remise (%, €,
  « offert ») avant un simple code créateur ou un jeu concours. Un lot relancé la même semaine ne compte pas comme
  lot précédent. Jamais de code du jour automatique pour les créateurs dont les offres visent un autre pays
  (`HORS_FRANCE` : MrBeast) ; un lot spécial peut les mettre en avant. La Search Console est lue avec un compte de service Google en lecture seule (secret `GSC_SERVICE_ACCOUNT`).
  Aucun chiffre de la Search Console n'est écrit nulle part (dépôt et journaux publics) : seulement l'ordre des marques.
  Si elle ne répond pas, le classement de secours est `tendances.txt`.
- Codes du jour : seulement les offres valables jusqu'au samedi (date de fin vide ou après).
- Le nombre de nouvelles offres par jour ne change rien : toujours 1 vidéo par jour. S'il manque des offres, le jour est marqué « pas de nouvelle vidéo » dans `publications.md`.
- Aucun compteur (nombre de codes, de créateurs) dans les vidéos, puisqu'elles sont préparées pour toute la semaine.
- Vidéos premium (depuis novembre 2026), dans le style du motion « Le réflexe Backed » : pages HTML
  `scripts/motion/code_du_jour.html` et `top3.html`, rendues image par image dans Chromium (`scripts/motion/moteur.py`).
  Code du jour (~9,7 s) : accroche (« Code du jour » + logo et marque, puis une carte premium en 3D avec l'avantage et le code à moitié masqué), la carte de l'offre arrive en 3D et le code est copié,
  le code s'envole et se colle au paiement (« Tu paies moins. Et tu soutiens <créateur>. »), fin Backed.
  Top 3 (~8,7 s) : « Top 3 de la semaine », la carte violette en 3D avec les trois codes à moitié masqués, qui se
  dévoilent l'un après l'autre, fin Backed.
  Tout reste dans la zone que l'interface TikTok / Reels ne recouvre pas. `--classique` : anciennes vidéos (Pillow).
- La remise affichée est le premier pourcentage de l'offre (5 à 90 %) ; les « jusqu'à -X % » ne sont pas
  traités comme une remise garantie.

## En local

```bash
pip install Pillow numpy scipy playwright && python -m playwright install chromium   # + ffmpeg installé
AIRTABLE_API_KEY=... AIRTABLE_BASE_ID=... python3 scripts/reels/generate_week.py --out out/semaine
# test sans Airtable (et sans télécharger les logos) :
python3 scripts/reels/generate_week.py --fixture scripts/reels/fixture.json --out out/test --no-logo --preview out/apercu
# carrousel « C'est quoi Backed ? » (à publier une fois et à épingler) :
python3 scripts/reels/visuels.py --about out/cest-quoi-backed --createurs 120 --codes 200
```

## Musique

Chaque vidéo a une musique originale synthétisée par `musique.py` (aucun sample, pas de droits d'auteur) : 4 variantes de fond qui tournent d'une vidéo à l'autre, et la même signature sonore sur le logo de fin. Le volume est normalisé pour les réseaux (-14 LUFS).

Polices : Syne, Inter et JetBrains Mono (licence SIL Open Font License, voir `fonts/`).
