#!/usr/bin/env python3
"""
Vitrines de Clermont : prépare les fichiers de données du site pour les 22 villes-centres des métropoles.

Usage (une seule commande) :
    python3 preparer_donnees.py
Le programme télécharge la base SIRENE la plus récente sur data.gouv.fr (environ 3 Go), fait tous les calculs
et écrit les fichiers dans le dossier « sortie ». Il faut Python 3.9 ou plus et le module duckdb (pip install duckdb).

Si vous avez déjà les fichiers SIRENE au format parquet :
    python3 preparer_donnees.py --etab StockEtablissement_utf8.parquet --ul StockUniteLegale_utf8.parquet
"""
import argparse, json, math, os, re, shutil, sys, urllib.request
try:
    import duckdb
except ImportError:
    sys.exit("Il manque le module duckdb. Installez-le avec :  pip install duckdb   puis relancez.")

ICI = os.path.dirname(os.path.abspath(__file__))
NAF = {"boulangerie":["10.71C","10.71D","47.24Z"],"boucherie":["10.13B","47.22Z"],"primeur":["47.21Z"],"poissonnerie":["47.23Z"],"caviste":["47.25Z"],"superette":["47.11A","47.11B","47.11C","47.29Z"],"supermarche":["47.11D","47.11E","47.11F"],"tabac":["47.26Z"],"presse":["47.62Z"],"librairie":["47.61Z"],"disques":["47.63Z"],"habillement":["47.71Z"],"chaussures":["47.72A","47.72B"],"bijouterie":["47.77Z"],"jouets":["47.65Z"],"sport":["47.64Z"],"fleuriste":["47.76Z"],"telephonie":["47.41Z","47.42Z","47.43Z","95.12Z"],"autres_detail":["47.78C"],"pharmacie":["47.73Z"],"optique":["47.78A"],"resto_trad":["56.10A"],"resto_rapide":["56.10C"],"bar":["56.30Z"],"coiffure":["96.02A"],"beaute":["96.02B"],"bien_etre":["96.04Z"],"pressing":["96.01A","96.01B"],"cordonnerie":["95.23Z"],"sport_salle":["93.13Z"],"banque":["64.19Z"],"immobilier":["68.31Z"],"voyage":["79.11Z"],"auto_ecole":["85.53Z"],"vente_distance":["47.91A","47.91B"]}
VILLES = [("63113","Clermont-Ferrand",146351),("75056","Paris",2103778),("13055","Marseille",886040),("69123","Lyon",519127),("31555","Toulouse",514819),
 ("06088","Nice",357737),("44109","Nantes",327734),("34172","Montpellier",310240),("67482","Strasbourg",293771),("33063","Bordeaux",267991),("59350","Lille",238246),
 ("35238","Rennes",230890),("83137","Toulon",179116),("42218","Saint-Étienne",173136),("21231","Dijon",161830),("38185","Grenoble",156140),("29019","Brest",142346),
 ("37261","Tours",139259),("57463","Metz",122572),("76540","Rouen",117662),("45234","Orléans",116357),("54395","Nancy",103671)]
CATEGORIES = [{"id": "boulangerie", "label": "Boulangerie-pâtisserie", "famille": "Alimentaire"}, {"id": "boucherie", "label": "Boucherie-charcuterie", "famille": "Alimentaire"}, {"id": "primeur", "label": "Primeur (fruits et légumes)", "famille": "Alimentaire"}, {"id": "poissonnerie", "label": "Poissonnerie", "famille": "Alimentaire"}, {"id": "caviste", "label": "Caviste", "famille": "Alimentaire"}, {"id": "superette", "label": "Supérette, épicerie, alimentation générale", "famille": "Alimentaire"}, {"id": "supermarche", "label": "Supermarché, hypermarché", "famille": "Alimentaire"}, {"id": "tabac", "label": "Tabac", "famille": "Équipement de la personne & loisirs"}, {"id": "presse", "label": "Presse, papeterie", "famille": "Équipement de la personne & loisirs"}, {"id": "librairie", "label": "Librairie", "famille": "Équipement de la personne & loisirs"}, {"id": "disques", "label": "Disques, vidéo", "famille": "Équipement de la personne & loisirs"}, {"id": "habillement", "label": "Habillement", "famille": "Équipement de la personne & loisirs"}, {"id": "chaussures", "label": "Chaussures, maroquinerie", "famille": "Équipement de la personne & loisirs"}, {"id": "bijouterie", "label": "Bijouterie, horlogerie", "famille": "Équipement de la personne & loisirs"}, {"id": "jouets", "label": "Jeux, jouets", "famille": "Équipement de la personne & loisirs"}, {"id": "sport", "label": "Articles de sport", "famille": "Équipement de la personne & loisirs"}, {"id": "fleuriste", "label": "Fleuriste, jardinerie", "famille": "Équipement de la personne & loisirs"}, {"id": "telephonie", "label": "Téléphonie, informatique", "famille": "Équipement de la personne & loisirs"}, {"id": "autres_detail", "label": "Autres commerces spécialisés (cosmétique, cigarette électronique…)", "famille": "Équipement de la personne & loisirs"}, {"id": "pharmacie", "label": "Pharmacie", "famille": "Santé & optique"}, {"id": "optique", "label": "Opticien", "famille": "Santé & optique"}, {"id": "resto_trad", "label": "Restaurant traditionnel", "famille": "Restauration"}, {"id": "resto_rapide", "label": "Restauration rapide", "famille": "Restauration"}, {"id": "bar", "label": "Bar, débit de boissons", "famille": "Restauration"}, {"id": "coiffure", "label": "Coiffure, barbier", "famille": "Services à la personne"}, {"id": "beaute", "label": "Soins de beauté, onglerie", "famille": "Services à la personne"}, {"id": "bien_etre", "label": "Bien-être, spa, entretien corporel", "famille": "Services à la personne"}, {"id": "pressing", "label": "Pressing, blanchisserie", "famille": "Services à la personne"}, {"id": "cordonnerie", "label": "Cordonnerie", "famille": "Services à la personne"}, {"id": "sport_salle", "label": "Salle de sport", "famille": "Services à la personne"}, {"id": "banque", "label": "Agence bancaire", "famille": "Services marchands"}, {"id": "immobilier", "label": "Agence immobilière", "famille": "Services marchands"}, {"id": "voyage", "label": "Agence de voyage", "famille": "Services marchands"}, {"id": "auto_ecole", "label": "Auto-école", "famille": "Services marchands"}, {"id": "vente_distance", "label": "Vente à distance, e-commerce", "famille": "Hors boutique"}]

"""Calcule les données SIRENE du site « Vitrines de Clermont » pour une liste de villes.
Entrées : StockEtablissement et StockUniteLegale (parquet), date du fichier.
Sorties : dictionnaires prêts à écrire dans data/commerces.js, data/extra.js, data/carreaux_clermont.js."""

CLF = "63113"
ANNEES = list(range(2000, 2027))
SEUIL_CHAINE, SEUIL_ENSEIGNE = 5, 15
JAUDE_L93 = (706349, 6519735)   # place de Jaude, Lambert 93
COM = """CASE WHEN codeCommuneEtablissement LIKE '751%' THEN '75056' WHEN codeCommuneEtablissement LIKE '6938%' THEN '69123'
  WHEN codeCommuneEtablissement LIKE '132%' THEN '13055' ELSE codeCommuneEtablissement END"""

def construire(etab, ul, date_fichier, villes, categories, db=":memory:"):
    con = duckdb.connect(db)
    pairs = ",".join(f"('{n}','{c}')" for c, ns in NAF.items() for n in ns)
    con.sql(f"CREATE OR REPLACE TABLE nafcat AS SELECT * FROM (VALUES {pairs}) t(naf, cat)")
    con.sql(f"""CREATE OR REPLACE TABLE e AS SELECT s.siren, {COM} v, s.codePostalEtablissement cp, s.dateCreationEtablissement dc, s.dateDebut dd,
        s.etatAdministratifEtablissement etat, s.enseigne1Etablissement ens, s.coordonneeLambertAbscisseEtablissement x, s.coordonneeLambertOrdonneeEtablissement y,
        n.cat, u.categorieJuridiqueUniteLegale cj, u.sexeUniteLegale sexe
      FROM read_parquet('{etab}') s JOIN nafcat n ON n.naf = s.activitePrincipaleEtablissement
      LEFT JOIN (SELECT siren, categorieJuridiqueUniteLegale, sexeUniteLegale FROM read_parquet('{ul}')) u USING (siren)
      WHERE s.dateCreationEtablissement IS NOT NULL""")
    codes = [v["code"] for v in villes]
    vin = ",".join(f"'{c}'" for c in codes)
    actif = lambda d: f"dc <= DATE '{d}' AND (etat = 'A' OR dd > DATE '{d}')"
    A_FICHIER = "etat = 'A'"

    def table(q):
        return con.sql(q).fetchall()

    # Stock au 1er janvier
    stock = {v: {c["id"]: [0] * len(ANNEES) for c in categories} for v in codes}
    for v, c, an, n in table(f"""SELECT v, cat, an, count(*) FILTER (WHERE dc <= make_date(an, 1, 1) AND (etat = 'A' OR dd > make_date(an, 1, 1)))
        FROM e, range(2000, 2027) t(an) WHERE v IN ({vin}) GROUP BY ALL"""):
        stock[v][c][ANNEES.index(an)] = n
    creations = {v: {c["id"]: {} for c in categories} for v in codes}
    for v, c, an, n in table(f"SELECT v, cat, year(dc), count(*) FROM e WHERE v IN ({vin}) AND year(dc) BETWEEN 2000 AND 2025 GROUP BY ALL"):
        creations[v][c][str(an)] = n
    fermetures = {v: {c["id"]: {} for c in categories} for v in codes}
    for v, c, an, n in table(f"SELECT v, cat, year(dd), count(*) FROM e WHERE v IN ({vin}) AND etat = 'F' AND year(dd) BETWEEN 2000 AND 2025 GROUP BY ALL"):
        fermetures[v][c][str(an)] = n

    # Propriété : chaîne (entreprise avec au moins 5 commerces ouverts en France) ; réseau (enseigne portée par au moins 15 entreprises
    # distinctes de la même catégorie en France), hors chaîne ; entrepreneur individuel (catégorie juridique 1000) et son sexe
    proprio = {}
    for cle, cond in [("2015", actif("2015-01-01")), ("2026", A_FICHIER)]:
        con.sql(f"CREATE OR REPLACE TABLE ch AS SELECT siren, count(*) n FROM e WHERE {cond} GROUP BY 1")
        con.sql(f"""CREATE OR REPLACE TABLE res AS SELECT cat, upper(trim(ens)) en FROM e WHERE {cond} AND ens IS NOT NULL AND ens <> '[ND]'
                    GROUP BY 1, 2 HAVING count(DISTINCT siren) >= {SEUIL_ENSEIGNE}""")
        proprio[cle] = {v: {} for v in codes}
        for v, c, tot, ei, chn, fr, f, m in table(f"""SELECT v, e.cat, count(*), count(*) FILTER (WHERE cj = 1000),
              count(*) FILTER (WHERE coalesce(ch.n, 0) >= {SEUIL_CHAINE}),
              count(*) FILTER (WHERE coalesce(ch.n, 0) < {SEUIL_CHAINE} AND (e.cat, upper(trim(e.ens))) IN (SELECT cat, en FROM res)),
              count(*) FILTER (WHERE cj = 1000 AND sexe = 'F'), count(*) FILTER (WHERE cj = 1000 AND sexe = 'M')
            FROM e LEFT JOIN ch USING (siren) WHERE v IN ({vin}) AND {cond} GROUP BY ALL"""):
            proprio[cle][v][c] = {"total": tot, "ei": ei, "chaine": chn, "franchise": fr, "ei_f": f, "ei_m": m}
    # Enseignes de réseau les plus présentes à Clermont (réseau défini à la date du fichier)
    ens_clf = [{"cat": c, "enseigne": en, "n": n} for c, en, n in table(f"""SELECT e.cat, upper(trim(e.ens)) en, count(*) n FROM e
        WHERE v = '{CLF}' AND {A_FICHIER} AND (e.cat, upper(trim(e.ens))) IN (SELECT cat, en FROM res) GROUP BY ALL ORDER BY n DESC, en LIMIT 30""")]
    createurs = {v: {} for v in codes}
    for v, c, tot, ei, f in table(f"""SELECT v, cat, count(*), count(*) FILTER (WHERE cj = 1000), count(*) FILTER (WHERE cj = 1000 AND sexe = 'F')
        FROM e WHERE v IN ({vin}) AND dc >= DATE '2022-01-01' GROUP BY ALL"""):
        createurs[v][c] = {"total": tot, "ei": ei, "ei_f": f}
    survie = {v: {} for v in codes}
    for v, c, cr, vi in table(f"""SELECT v, cat, count(*), count(*) FILTER (WHERE etat = 'A' OR dd > dc + INTERVAL 3 YEAR)
        FROM e WHERE v IN ({vin}) AND year(dc) BETWEEN 2015 AND 2021 GROUP BY ALL"""):
        survie[v][c] = {"crees": cr, "vivants": vi}
    data = {"meta": {"source": f"INSEE, base SIRENE, stocks Établissements et Unités légales au {date_fichier}", "annees": ANNEES,
                     "seuil_chaine": SEUIL_CHAINE, "seuil_enseigne": SEUIL_ENSEIGNE},
            "villes": villes, "categories": categories, "stock": stock, "creations": creations, "fermetures": fermetures,
            "proprio": proprio, "createurs_recents": createurs, "survie3": survie, "enseignes_clermont": ens_clf}

    # Extra : mois d'ouverture (Clermont / autres villes), codes postaux de Clermont
    vit = "cat <> 'vente_distance'"
    mois = {"clf": [0] * 12, "gv": [0] * 12}
    for est_clf, m, n in table(f"""SELECT v = '{CLF}', month(dc), count(*) FROM e WHERE v IN ({vin}) AND {vit} AND year(dc) BETWEEN 2015 AND 2025
        AND NOT (month(dc) = 1 AND day(dc) = 1) GROUP BY ALL"""):
        mois["clf" if est_clf else "gv"][m - 1] = n
    quartiers = [list(r) for r in table(f"""SELECT CASE WHEN cp IS NULL OR cp = '[ND]' THEN '[ND]' ELSE cp END cpx, cat,
        count(*) FILTER (WHERE {actif('2015-01-01')}), count(*) FILTER (WHERE {actif('2026-01-01')})
        FROM e WHERE v = '{CLF}' AND {vit} GROUP BY ALL HAVING count(*) FILTER (WHERE {actif('2015-01-01')}) + count(*) FILTER (WHERE {actif('2026-01-01')}) > 0 ORDER BY 1, 2""")]
    extra = {"mois": mois, "naf": NAF, "quartiers": quartiers}

    # Carreaux de 200 m pour Clermont (aucune position individuelle)
    cats = [c["id"] for c in categories if c["id"] != "vente_distance"]
    pts = table(f"""SELECT TRY_CAST(x AS DOUBLE), TRY_CAST(y AS DOUBLE), cat, year(dc), CASE WHEN etat = 'F' THEN year(dd) ELSE 0 END
        FROM e WHERE v = '{CLF}' AND {vit} AND TRY_CAST(x AS DOUBLE) IS NOT NULL AND (etat = 'A' OR year(dd) > 2000)""")
    PAS = 200
    X0 = math.floor(min(p[0] for p in pts) / PAS) * PAS; Y0 = math.floor(min(p[1] for p in pts) / PAS) * PAS
    agg = {}
    for x, y, c, cr, fe in pts:
        k = (int((x - X0) // PAS), int((y - Y0) // PAS), cats.index(c), cr, fe)
        agg[k] = agg.get(k, 0) + 1
    carreaux = {"pas": PAS, "origine_lambert93": [X0, Y0], "cats": cats, "jaude": [JAUDE_L93[0] - X0, JAUDE_L93[1] - Y0],
                "note": "Commerces de vitrine de Clermont-Ferrand regroupés par carreau de 200 m (Lambert 93). Chaque ligne : [colonne, ligne, catégorie, année d'ouverture, année de fermeture (0 = ouvert), nombre]. Aucune position individuelle.",
                "c": sorted([list(k) + [n] for k, n in agg.items()])}
    return data, extra, carreaux


"""Zones commerçantes par ville : carreaux de 200 m avec le nombre de vitrines ouvertes, par catégorie,
et la rue principale des carreaux les plus commerçants (aucune position individuelle)."""

COM_Z = """CASE WHEN codeCommuneEtablissement LIKE '751%' THEN '75056' WHEN codeCommuneEtablissement LIKE '6938%' THEN '69123'
  WHEN codeCommuneEtablissement LIKE '132%' THEN '13055' ELSE codeCommuneEtablissement END"""
PAS_Z, SEUIL_POLE = 200, 15

def construire_zones(etab, villes, cats, origines=None, db=":memory:"):
    con = duckdb.connect(db)
    pairs = ",".join(f"('{n}','{c}')" for c, ns in NAF.items() for n in ns if c != "vente_distance")
    con.sql(f"CREATE OR REPLACE TABLE nafcat AS SELECT * FROM (VALUES {pairs}) t(naf, cat)")
    vin = ",".join(f"'{v}'" for v in villes)
    con.sql(f"""CREATE OR REPLACE TABLE z AS SELECT {COM_Z} v, n.cat, TRY_CAST(s.coordonneeLambertAbscisseEtablissement AS DOUBLE) x,
        TRY_CAST(s.coordonneeLambertOrdonneeEtablissement AS DOUBLE) y,
        trim(concat_ws(' ', s.typeVoieEtablissement, s.libelleVoieEtablissement)) rue, s.codePostalEtablissement cp
      FROM read_parquet('{etab}') s JOIN nafcat n ON n.naf = s.activitePrincipaleEtablissement
      WHERE s.etatAdministratifEtablissement = 'A' AND {COM_Z} IN ({vin}) AND TRY_CAST(s.coordonneeLambertAbscisseEtablissement AS DOUBLE) IS NOT NULL""")
    TYPES = {"AV": "avenue", "BD": "boulevard", "PL": "place", "R": "rue", "RUE": "rue", "CHE": "chemin", "RTE": "route", "IMP": "impasse", "ALL": "allée",
             "QUAI": "quai", "QU": "quai", "CRS": "cours", "PASS": "passage", "SQ": "square", "PROM": "promenade", "FG": "faubourg", "CHEM": "chemin",
             "RPT": "rond-point", "PLE": "parvis", "ESP": "esplanade", "GR": "grande rue", "VLA": "villa", "CTRE": "centre", "CCAL": "centre commercial", "MAIL": "mail"}
    PETITS = {"de", "du", "des", "la", "le", "les", "et", "sur", "aux", "au", "en"}
    MOTS_TYPE = {"rue", "avenue", "boulevard", "place", "chemin", "route", "impasse", "allée", "allee", "quai", "cours", "passage", "square", "promenade",
                 "faubourg", "rond-point", "parvis", "esplanade", "villa", "centre", "mail", "galerie", "quartier", "zone"}
    def mot(w, premier):
        if "'" in w:
            a, b = w.split("'", 1); return (a.lower() if a in ("d", "l") else a.capitalize()) + "'" + mot(b, False)
        if w in PETITS and not premier: return w
        return "-".join(p.capitalize() for p in w.split("-"))
    def joli(r):
        if not r: return None
        mots = r.split(" ", 1)
        t = TYPES.get(mots[0].upper())
        texte = (t + " " + mots[1]) if t and len(mots) > 1 else r
        ws = texte.lower().split()
        res = [mot(w, i == 0) for i, w in enumerate(ws)]
        if res and res[0].lower() in MOTS_TYPE: res[0] = res[0].lower()
        return " ".join(res)
    out = {}
    for v in villes:
        pts = con.sql(f"SELECT x, y, cat, rue, cp FROM z WHERE v = '{v}'").fetchall()
        if not pts: continue
        if origines and v in origines: X0, Y0 = origines[v]
        else: X0 = math.floor(min(p[0] for p in pts) / PAS_Z) * PAS_Z; Y0 = math.floor(min(p[1] for p in pts) / PAS_Z) * PAS_Z
        tot, parcat, rues = {}, {}, {}
        for x, y, c, rue, cp in pts:
            k = (int((x - X0) / PAS_Z), int((y - Y0) / PAS_Z))
            tot[k] = tot.get(k, 0) + 1
            parcat.setdefault(c, {}); parcat[c][k] = parcat[c].get(k, 0) + 1
            if rue and rue != "[ND]": rues.setdefault(k, {}); rues[k][(rue, cp)] = rues[k].get((rue, cp), 0) + 1
        poles = []
        for k, n in tot.items():
            if n >= SEUIL_POLE:
                top = max(rues.get(k, {}).items(), key=lambda kv: kv[1], default=None)
                nom = f"{joli(top[0][0])} ({top[0][1]})" if top else "secteur sans adresse diffusée"
                poles.append([k[0], k[1], n, nom])
        out[v] = {"o": [X0, Y0], "tous": sorted([[k[0], k[1], n] for k, n in tot.items()]), "poles": sorted(poles),
                  "cat": {c: sorted([[k[0], k[1], n] for k, n in d.items()]) for c, d in parcat.items()}}
    return {"pas": PAS_Z, "seuil_pole": SEUIL_POLE, "villes": out,
            "note": "Commerces de vitrine ouverts, regroupés par carreau de 200 m (Lambert 93). Rue principale des carreaux d'au moins 15 vitrines. Aucune position individuelle."}


# ---------- Téléchargement de SIRENE ----------
API = "https://www.data.gouv.fr/api/1/datasets/base-sirene-des-entreprises-et-de-leurs-etablissements-siren-siret/"
SECOURS = "https://huggingface.co/datasets/Data-Gouv-ML/base-sirene-des-entreprises-et-de-leurs-etablissements-siren-siret/resolve/main/data/"
MOIS = {"janvier": 1, "février": 2, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6, "juillet": 7, "août": 8, "aout": 8,
        "septembre": 9, "octobre": 10, "novembre": 11, "décembre": 12, "decembre": 12}

def trouver_ressources():
    """Cherche sur data.gouv.fr les fichiers parquet StockEtablissement et StockUniteLegale les plus récents."""
    with urllib.request.urlopen(API, timeout=60) as r:
        ds = json.load(r)
    res = {}
    for x in ds.get("resources", []):
        t, fmt = (x.get("title") or ""), (x.get("format") or "").lower()
        if "parquet" not in fmt and "parquet" not in t.lower() and not x.get("url", "").endswith(".parquet"):
            continue
        tl = t.lower().replace(" ", "")
        if "historique" in tl or "liens" in tl or "doublons" in tl:
            continue
        if "stocketablissement" in tl and "etab" not in res: res["etab"] = (x["url"], t)
        if "stockunitelegale" in tl and "ul" not in res: res["ul"] = (x["url"], t)
    if "etab" not in res or "ul" not in res:
        raise RuntimeError("fichiers parquet introuvables sur data.gouv.fr")
    return res

def telecharger(url, chemin):
    if os.path.exists(chemin) and os.path.getsize(chemin) > 10_000_000:
        print(f"  déjà présent : {chemin}"); return
    print(f"  téléchargement : {url}")
    tmp = chemin + ".part"
    with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0); fait = 0
        while True:
            bloc = r.read(8 << 20)
            if not bloc: break
            f.write(bloc); fait += len(bloc)
            if total: print(f"\r    {fait / total:5.1%} de {total / 1e9:.1f} Go", end="", flush=True)
    print(); os.replace(tmp, chemin)

def date_du_titre(titre):
    m = re.search(r"(\d{1,2})\s+([A-Za-zéûôè]+)\s+(\d{4})", titre or "")
    if m and m.group(2).lower() in MOIS:
        j = int(m.group(1)); return f"{'1er' if j == 1 else j} {m.group(2).lower()} {m.group(3)}"
    return None

def ecrire_js(chemin, nom, obj):
    with open(chemin, "w", encoding="utf-8") as f:
        f.write(f"window.{nom}=" + json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + ";\n")

def main():
    ap = argparse.ArgumentParser(description="Prépare les données du site Vitrines de Clermont.")
    ap.add_argument("--etab", help="fichier StockEtablissement au format parquet (sinon téléchargé)")
    ap.add_argument("--ul", help="fichier StockUniteLegale au format parquet (sinon téléchargé)")
    ap.add_argument("--date", help="date du fichier SIRENE, par exemple « 1er novembre 2026 »")
    ap.add_argument("--sortie", default=os.path.join(ICI, "sortie"))
    a = ap.parse_args()
    dossier = os.path.join(ICI, "sirene"); os.makedirs(dossier, exist_ok=True)
    date = a.date
    if not (a.etab and a.ul):
        print("1/3  Recherche de la base SIRENE la plus récente sur data.gouv.fr…")
        try:
            res = trouver_ressources()
            date = date or date_du_titre(res["etab"][1])
            print(f"  trouvé : {res['etab'][1]}")
            a.etab, a.ul = os.path.join(dossier, "StockEtablissement.parquet"), os.path.join(dossier, "StockUniteLegale.parquet")
            telecharger(res["etab"][0], a.etab); telecharger(res["ul"][0], a.ul)
        except Exception as e:
            print(f"  data.gouv.fr inaccessible ({e}).")
            print("  Copie de secours (Hugging Face, fichier du 1er mai 2026, plus ancien) : à n'utiliser que pour tester.")
            a.etab, a.ul = os.path.join(dossier, "StockEtablissement_mai2026.parquet"), os.path.join(dossier, "StockUniteLegale_mai2026.parquet")
            telecharger(SECOURS + "sirene-fichier-stocketablissement-du-01-mai-2026-format-parquet.parquet", a.etab)
            telecharger(SECOURS + "sirene-fichier-stockunitelegale-du-01-mai-2026-format-parquet.parquet", a.ul)
            date = a.date or "1er mai 2026"
    if not date:
        d = duckdb.sql(f"SELECT max(dateDernierTraitementEtablissement)::DATE FROM read_parquet('{a.etab}')").fetchone()[0]
        date = f"{d:%d/%m/%Y}"
    print(f"2/3  Calculs pour {len(VILLES)} villes (SIRENE au {date}), quelques minutes…")
    data, extra, carreaux = construire(a.etab, a.ul, date, [{"code": c, "nom": n, "pop": p} for c, n, p in VILLES], CATEGORIES,
                                       db=os.path.join(dossier, "calculs.duckdb"))
    print("3/3  Écriture des fichiers…")
    sortie = os.path.join(a.sortie, "data"); os.makedirs(sortie, exist_ok=True)
    ecrire_js(os.path.join(sortie, "commerces.js"), "DATA", data)
    ecrire_js(os.path.join(sortie, "extra.js"), "EXTRA", extra)
    ecrire_js(os.path.join(sortie, "carreaux_clermont.js"), "CARREAUX", carreaux)
    print("     zones commerçantes de chaque ville…")
    iris = json.load(open(os.path.join(ICI, "donnees_fixes", "iris_cellules.json"), encoding="utf-8"))
    zones = construire_zones(a.etab, [c for c, _, _ in VILLES], CATEGORIES, origines={v: d["o"] for v, d in iris.items()})
    for v, z in zones["villes"].items():  # revenu du quartier (IRIS, Filosofi 2021), en % de la ville
        cel = iris.get(v, {}).get("c", {})
        for p in z["poles"]: p.append(cel.get(f"{p[0]},{p[1]}"))
    zones["note_revenu"] = "Revenu médian du quartier (IRIS, Filosofi 2021), en % du revenu médian de la ville (5e valeur de chaque pôle)."
    ecrire_js(os.path.join(sortie, "zones.js"), "ZONES", zones)
    for f in ("social.js", "rfl.js", "filosofi_hist.js"):
        shutil.copy(os.path.join(ICI, "donnees_fixes", f), os.path.join(sortie, f))
    vit = [c["id"] for c in CATEGORIES if c["id"] != "vente_distance"]
    print("\nTerminé. Fichiers dans :", sortie)
    for v in data["villes"]:
        n = sum(data["stock"][v["code"]][c][-1] for c in vit)
        print(f"  {v['nom']:<18} {n:>7} commerces de vitrine au 1er janvier 2026")
    print("\nEnvoyez à Claude les 7 fichiers du dossier « sortie/data ».")

if __name__ == "__main__":
    main()
