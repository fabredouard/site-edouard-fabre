# Site Edouard Fabre — mode d'emploi

Deux pages (Accueil et Portfolio) partagent le même en-tête et le même pied de page.
La section **Disponible** de l'accueil se met à jour toute seule d'après ta boutique SumUp.

## 1. Mise en ligne (une seule fois, environ 20 minutes)

Le site est hébergé gratuitement sur GitHub Pages. La mise à jour automatique est assurée par GitHub, toutes les heures.

1. Crée un compte sur https://github.com, puis un nouveau dépôt **public** nommé `site-edouard-fabre`.
2. Dans le dépôt : **Add file → Upload files**. Glisse tout le contenu de ce dossier (`docs`, `update_boutique.py`, `requirements.txt`, `LISEZ-MOI.md`, et le dossier `.github` s'il est visible), puis **Commit changes**.
3. Si le dossier `.github` n'apparaît pas (fichier caché sur ton ordinateur) : **Add file → Create new file**, tape comme nom `.github/workflows/boutique.yml`, colle le contenu de `boutique.yml.txt`, puis **Commit**.
4. **Settings → Pages → Build and deployment → Source : GitHub Actions**.
5. Onglet **Actions** → « Mise à jour de la boutique et publication du site » → **Run workflow**. Après environ une minute, l'adresse du site s'affiche dans **Settings → Pages** (du type `ton-compte.github.io/site-edouard-fabre`).

## 2. Avoir une adresse à ton nom

1. Réserve `edouardfabre.fr` (ou autre) chez OVH, Gandi ou Infomaniak, à ton nom.
2. Chez le vendeur du domaine, zone DNS : quatre enregistrements **A** pour `@` vers `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`, et un **CNAME** `www` vers `ton-compte.github.io`.
3. **Settings → Pages → Custom domain** : saisis ton domaine, puis coche **Enforce HTTPS** quand il devient disponible (jusqu'à quelques heures).
4. Le domaine `edouardfabre.fr` est déjà renseigné dans le site (pages, sitemap, robots.txt, fichier CNAME). Rien à modifier.

## 2 bis. Être trouvé sur Google (10 minutes)

1. Ouvre https://search.google.com/search-console et ajoute ton domaine.
2. Valide la propriété (une ligne à ajouter dans la zone DNS, chez le vendeur du domaine).
3. Menu « Sitemaps » : saisis `sitemap.xml` et envoie.
4. Demande l'indexation des deux pages (« Inspection de l'URL », puis « Demander une indexation »).
5. Mets l'adresse partout : bio Instagram, signature d'e-mail, pages des galeries et salons qui te présentent.

## 3. Comment la boutique alimente la section Disponible

- Toutes les heures, le script lit ta boutique (catégorie « Gouache »).
- Il garde les œuvres **en stock**, les plus récentes d'abord (le numéro le plus élevé dans le nom, par exemple « Gouache O029 »), jusqu'à **8** œuvres.
- Dès qu'une œuvre est vendue (stock à 0), elle disparaît du site à la prochaine mise à jour, et la suivante prend sa place.
- Le **nom**, le **prix**, la **première photo** et le **format** viennent de la fiche produit SumUp. Pour changer un titre ou un prix, modifie la fiche dans SumUp.
- Dans la description de la fiche, garde ces deux lignes pour que le site les lise :
  `Médium: gouache sur papier vendue encadrée`
  `format: 30x40 cm`
- La mention « à partir de … € » se calcule sur les œuvres affichées.
- Chaque carte renvoie vers la fiche de l'œuvre dans la boutique.
- Mise à jour immédiate : onglet **Actions → Run workflow**.
- Si la boutique ne répond pas, le site garde sa dernière version.
- Réglages (en haut de `update_boutique.py`) : `MAX_CARDS` (nombre d'œuvres affichées) et `CATEGORIES` (pour ajouter d'autres catégories).

Limites à connaître :
- GitHub peut retarder une exécution programmée de quelques minutes, parfois davantage.
- Sur un dépôt public, GitHub suspend les tâches programmées après 60 jours sans aucune activité dans le dépôt, et t'envoie un e-mail. Dans ce cas, onglet Actions, bouton **Enable workflow** (un clic).
- Les œuvres qui ne sont pas dans la boutique (aquarelles, huiles) n'apparaissent pas dans Disponible : elles sont dans le Portfolio.

## 4. Section « Prochaine mise en ligne »

Elle est visible en haut de l'accueil, avec « Annoncées prochainement » et le mot-clé FABREED. Quand tu fixes une date, ouvre `docs/index.html`, repère `Annoncées prochainement` et remplace-le par la date et l'heure (par exemple « Samedi 20 décembre à 18 h »).

## 5. Contenu du dossier

- `docs/` : le site (pages, styles, polices, images, `sitemap.xml`, `robots.txt`, `favicon.svg`).
- `update_boutique.py` : lit la boutique et met à jour la section Disponible.
- `.github/workflows/boutique.yml` : lance le script toutes les heures et publie le site.
- `requirements.txt` : outil pour réduire les photos de la boutique.

Tu peux aussi n'envoyer que le dossier `docs` sur n'importe quel hébergeur : le site fonctionne, mais sans mise à jour automatique.
