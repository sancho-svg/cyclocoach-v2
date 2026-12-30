# CycloCoach : notice de dépannage

## Avant de toucher au code
1. `python3 tests/test_app.py` doit afficher tous les contrôles réussis.
2. Après une modification : augmenter `Version NN` dans `index.html`, relancer le contrôle, publier.
3. Ce dépôt est **public** : aucune donnée personnelle, aucune clé, aucune sauvegarde.

## Fichiers
| Fichier | Rôle |
|---|---|
| `index.html` | toute l'application (couches `<script>` successives : une fonction redéfinie plus bas remplace la précédente) |
| `sw.js` | fonctionnement sans réseau |
| `vendor/` | Leaflet 1.9.4 (affichage de la carte) |
| `commentateur.html`, `voix-worker.js`, `piper.js` | commentaire de sortie avec voix |
| `aide-cle.html` | créer la clé de sauvegarde |

## En cas de panne
| Symptôme | Que faire |
|---|---|
| Ancienne version affichée | fermer complètement l'application, rouvrir avec du réseau |
| « Sauvegardé » ne s'actualise plus | vérifier le réseau ; sinon créer une nouvelle clé (`aide-cle.html`) puis Désactiver / Activer |
| Téléphone changé ou effacé | installer l'application, créer une clé, l'activer, « Restaurer depuis GitHub » |
| Pas de météo | service Open-Meteo |
| Carte hors connexion impossible à préparer | service Overpass (`overpass-api.de`), réessayer plus tard |
| Fond de carte absent | service de tuiles ; le tracé et le guidage restent disponibles |
| Voix du commentateur absente | sites externes : cdnjs, jsDelivr, Hugging Face |
| Une nouveauté casse tout | revenir à la version précédente avec `git revert` |

## Sécurité
La clé de sauvegarde reste dans le téléphone, limitée au seul dépôt privé. Les pages refusent tout script
venant d'un autre site (règle `Content-Security-Policy`). Le code de voix externe tourne à part
(`voix-worker.js`), sans accès à l'endroit où la clé est rangée.
