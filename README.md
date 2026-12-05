# Vitrines des grandes villes

Étude de marché en ligne sur les commerces de vitrine des 22 grandes villes françaises (les villes-centres des 22 métropoles), réalisée uniquement avec des données publiques.

Projet du cours **Smart Marketing · Marketing digital**, M2 MAE, IAE Clermont Auvergne, décembre 2026.
Auteurs : Gaétan Canaguier et Virgile Fernandez.

## Ce que fait le site

- **Les grandes villes** : vue d'ensemble des 22 villes (tendances par catégorie, survie à 3 ans, chaînes et indépendants, revenu, immobilier, villes jumelles).
- **Votre ville** : portrait d'une ville choisie, comparée à la médiane des 21 autres, avec la matrice des opportunités.
- **Où ouvrir ?** : outil d'aide à la décision avec quatre entrées (un commerce, une ville, les deux, ou aucune idée), une note sur 10 et les rues commerçantes où s'installer.
- **Annexes** : glossaire, limites des données et sources.

## Le chemin de la donnée

1. **Sources publiques** : SIRENE (INSEE, fichier du 1er mai 2026), populations et revenus (INSEE : recensement, RFL, Filosofi, IRIS), ventes immobilières (DVF, DGFiP), grands axes et contours (IGN Géoplateforme).
2. **Traitement** (`traitement/preparer_donnees.py`, Python + DuckDB) :
   - filtre des 22 villes et des codes d'activité (NAF) ;
   - regroupement en 35 catégories de commerces ;
   - calcul du nombre de commerces ouverts chaque 1er janvier depuis 2000, des ouvertures et fermetures, de la survie à 3 ans, de la part des chaînes et des réseaux ;
   - agrégation par carreaux de 200 m pour les zones commerçantes.
3. **Fichiers de données agrégées** (`data/*.js`) : uniquement des comptages, aucune donnée individuelle.
4. **Page web** (`index.html`) : les graphiques et l'outil sont calculés dans le navigateur (Observable Plot et D3, hébergés avec la page).

Pour mettre les données à jour : voir `traitement/LISEZMOI.txt` (un seul script à lancer, qui télécharge le dernier fichier SIRENE et recrée les fichiers de `data/`).

## Organisation des dossiers

```
index.html          la page du site
data/               données agrégées lues par la page (et data/plans/ : fonds de carte IGN)
lib/                bibliothèques de graphiques (D3, Observable Plot)
fonts/              polices (Archivo, Literata, IBM Plex Mono)
traitement/         script de préparation des données et données fixes
```

## Données personnelles (RGPD)

SIRENE contient des données personnelles sur les entrepreneurs individuels. Le site ne publie que des comptages agrégés : aucun nom, aucune adresse, aucune position exacte. Une rue n'est nommée que si son carreau de 200 m compte au moins 15 commerces de vitrine. Les établissements dont la diffusion est refusée ne sont pas localisés. Le site n'utilise ni cookie ni traceur.

## Intelligence artificielle

Le code et une partie des textes ont été rédigés avec l'assistance de Claude (Anthropic), puis relus et validés par les auteurs, qui en assument le contenu. Le site lui-même n'est pas un système d'IA : la note sur 10 est un calcul expliqué dans l'onglet « Où ouvrir ? ».

## Licences

- Données : Licence ouverte Etalab 2.0 (INSEE, DGFiP, IGN). Sources détaillées dans l'onglet Annexes.
- D3 et Observable Plot : licence ISC.
- Polices Archivo, Literata et IBM Plex Mono : SIL Open Font License.
