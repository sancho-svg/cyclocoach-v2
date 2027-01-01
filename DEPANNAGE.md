# CycloCoach : notice de dépannage

## Avant de toucher au code
1. `python3 tests/test_app.py` doit afficher tous les contrôles réussis.
2. Après une modification : augmenter `Version NN` dans `index.html`, relancer le contrôle, publier.
3. Ce dépôt est **public** : aucune donnée personnelle, aucune clé, aucune sauvegarde.

4. GitHub relance ce contrôle à chaque publication (onglet Actions), après la mise en ligne : il prévient, il ne bloque pas.
5. Démarrage : `coach()` et `render()` ne sont lancés qu'une fois, dans le dernier `<script>`. Ne pas les rappeler à la fin de chaque couche.
9. Cadence : une grille par objectif dans `GRILLE` (endu, fluide, climb, force) ; `objectifDe(séance)` choisit laquelle.
8. Mot technique affiché : toujours l'ajouter au tableau `LEX`. Calcul d'une note modifié : augmenter `FI_CALC`.
7. Fiche coureur : `fiche()` recalcule tout depuis `rides` ; les notes ne sont jamais enregistrées. `plan.prov` garde les sorties mesurées par le téléphone tant que leur FIT n'est pas importé.
6. Zones et plafonds cardio : tout part de `seuil()`.

## Fichiers
| Fichier | Rôle |
|---|---|
| `index.html` | toute l'application (couches `<script>` successives : une fonction redéfinie plus bas remplace la précédente) |
| `sw.js` | fonctionnement sans réseau |
| `vendor/` | Leaflet 1.9.4 (affichage de la carte) |
| `coureur.jpg` | portrait par défaut de la fiche coureur, tiré de l'icône |
| `aide-cle.html` | créer la clé de sauvegarde |

## En cas de panne
| Symptôme | Que faire |
|---|---|
| Ancienne version affichée | fermer complètement l'application, rouvrir avec du réseau |
| « Sauvegardé » ne s'actualise plus | vérifier le réseau ; sinon créer une nouvelle clé (`aide-cle.html`) puis Désactiver / Activer |
| FIT « interrompue » | nouvel essai automatique toutes les 5 min ou au changement de réseau (Wi-Fi ou 4G) |
| Pas de carte en sortie libre sans réseau | onglet Séance, « Préparer » sous « Sortie libre » (service Overpass) |
| Puissance absente de la fiche | elle se calcule depuis les FIT gardés dans le téléphone, 5 s après l'ouverture ; clé IndexedDB `puiss`, recalculable (augmenter `PW.v`) |
| Effort non rempli | cardio absent plus de la moitié de la sortie : choisir la note à la main |
| Note Plat sans météo dans « Pourquoi » | Open-Meteo (`api` et `archive-api`) n'a pas répondu ; nouvel essai à chaque ouverture |
| Téléphone changé ou effacé | installer l'application, créer une clé, l'activer, « Restaurer depuis GitHub » |
| Pas de météo | service Open-Meteo |
| Carte hors connexion impossible à préparer | service Overpass (`overpass-api.de`), réessayer plus tard |
| Fond de carte absent | service de tuiles ; le tracé et le guidage restent disponibles |
| Une nouveauté casse tout | revenir à la version précédente avec `git revert` |

## Sécurité
La clé de sauvegarde reste dans le téléphone, limitée au seul dépôt privé. Les pages refusent tout script
venant d'un autre site (règle `Content-Security-Policy`).
