<p align="center">
  <img src="docs/hero.fr.webp" alt="Cinq écrans d'une story Claude Wrapped : le coût de l'année au prix de l'API, l'heure de pointe, la carte du modèle n°1, le vidéoclub du terminal et l'affiche résumé" width="100%">
</p>

<h1 align="center">Claude Wrapped</h1>

<p align="center">
  Ton année avec Claude Code, racontée comme un Spotify&nbsp;Wrapped.<br>
  <a href="https://zawnia.github.io/claude-wrapped/"><b>Voir la démo</b></a> (une utilisatrice fictive, aussi <a href="https://zawnia.github.io/claude-wrapped/en/">en anglais</a>) · <a href="README.md">Read in English</a>
</p>

---

**Claude Wrapped** est un skill pour [Claude Code](https://code.claude.com). Demande ton Wrapped à Claude et il :
- lit ton historique Claude Code en local ;
- cherche ce qui rend ton année unique ;
- te rend une page HTML à faire défiler du pouce, comme une story.

Tout le monde a les classiques : tes minutes, ton heure de pointe, tes projets phares, tes modèles préférés. Ensuite, Claude creuse les détails que toi seul as et écrit quelques écrans rien que pour toi. Par exemple le mot tapé 41 fois, le fichier que tu n'as jamais lâché, ou le prompt envoyé à 02:47.

Parcours tous les composants dans la [galerie d'écrans](https://zawnia.github.io/claude-wrapped/gallery/).

<p align="center">
  <img src="docs/yours.fr.webp" alt="Trois écrans perso : le prompt le plus tardif de l'année, les mots magiques et le fichier jamais lâché" width="100%"><br>
  <sub>Trois écrans écrits par Claude pour l'utilisatrice de la démo, à partir de son propre historique.</sub>
</p>

## Dans la story

| | |
|---|---|
| **Les chiffres** | Tokens échangés, ce que ton année aurait coûté au prix de l'API face à la moyenne publiée par Anthropic, temps passé avec Claude (en temps réel et cumulé sur les sessions parallèles), ton jour le plus fou |
| **Ton rythme** | Ton premier prompt de l'année retapé sous tes yeux, ton heure de pointe sur un histogramme à explorer, ton année mois par mois, ta plus longue série |
| **Ton métier** | Les langages touchés, ton top 5, lignes écrites, fichiers modifiés, commits et pull requests, skills lancés, connecteurs appelés |
| **Ton statut** | Chef d'orchestre, Oiseau de nuit, Accro aux skills, Politesse incarnée… choisi selon ta façon de travailler |
| **Tes projets** | Tous tes projets en mosaïque, un compte à rebours jusqu'au n°1, une pochette générée pour chacun |
| **Ton espace** | Tes commandes les plus lancées en cassettes VHS, sur l'étagère d'un vidéoclub à parcourir |
| **Tes modèles** | Un paquet à ouvrir et cinq cartes à collectionner, une par modèle préféré |
| **Tes écrans à toi** | 2 à 4 écrans sur tes manies, écrits par Claude à partir de tes données |
| **L'affiche** | Un résumé avec un bouton « copier », prêt à partager |

<p align="center">
  <img src="docs/year.fr.webp" alt="Quatre écrans universels : l'année mois par mois, la plus longue série, les langages touchés et la pochette du projet préféré" width="100%"><br>
  <sub>Quelques écrans universels : ton année mois par mois, ta plus longue série, tes langages et la pochette de ton projet préféré.</sub>
</p>

La page marche sur téléphone (tap, swipe, appui long pour mettre en pause) et sur ordinateur (flèches, espace, `P`). Elle respecte le réglage « réduire les animations » et tient dans un seul fichier. La story existe en français et en anglais : Claude l'écrit dans la langue où tu lui parles.

## Installer

Il te faut [Claude Code](https://code.claude.com) et Python 3.10 ou plus. Rien d'autre à installer.

**En plugin (recommandé).** Dans Claude Code :

```
/plugin marketplace add Zawnia/claude-wrapped
/plugin install wrapped@claude-wrapped
```

**Ou en copiant le dossier** dans tes skills perso :

```bash
git clone https://github.com/Zawnia/claude-wrapped
mkdir -p ~/.claude/skills && cp -r claude-wrapped/skills/claude-wrapped ~/.claude/skills/
```

```powershell
# Windows
git clone https://github.com/Zawnia/claude-wrapped
New-Item -ItemType Directory -Force "$env:USERPROFILE\.claude\skills" | Out-Null
Copy-Item -Recurse claude-wrapped\skills\claude-wrapped "$env:USERPROFILE\.claude\skills\"
```

## Utiliser

Ouvre Claude Code dans n'importe quel dossier et demande :

> Fais mon Claude Wrapped

Tu peux aussi lancer le skill directement avec `/wrapped:claude-wrapped`, ou `/claude-wrapped` si tu as copié le dossier.

Claude va :
1. Analyser ton historique. Ça prend une à deux minutes s'il est gros.
2. Te poser une seule série de questions : ton prénom, les pépites trouvées que tu veux garder, et si tu comptes partager la page.
3. Écrire tes écrans perso, construire la page, la vérifier en format téléphone et ordinateur, et te rendre `claude-wrapped-2026.html`.

Pour l'an dernier, demande « mon Claude Wrapped 2025 ». Pour un ami, copie son dossier `.claude` quelque part et indique-le à Claude.

## Vie privée

- **Tout tourne sur ta machine.** Les scripts n'utilisent que la bibliothèque standard de Python, sans aucun appel réseau, et rien n'est envoyé nulle part.
- **La page est un simple fichier HTML.** Elle charge une police depuis Google Fonts, c'est tout.
- **La page ne peut rien charger ni envoyer en arrière-plan.** Une Content-Security-Policy bloque toute requête, sauf celle de la police.
- **Elle montre ton premier prompt tel quel et les noms de tes projets.** Avant tout partage, Claude te demande s'il faut masquer quelque chose, par exemple un nom de client ou un chemin privé.
- **À la fin, Claude supprime ses fichiers de travail** (`facts.json`, `prompts.jsonl`), qui contiennent tes prompts.

## Comment c'est calculé

- **Sources.** Les transcripts de `~/.claude/projects`, dédoublonnés, car les sessions reprises recopient leur historique. `history.jsonl` et `stats-cache.json` complètent les mois dont les transcripts ont déjà été purgés.
- **Minutes.** Le temps compte tant qu'il y a moins de 15 minutes de silence entre deux événements d'une session. Le chiffre principal est en temps réel (sessions parallèles fusionnées) ; le chiffre cumulé les additionne.
- **Langages.** Extensions des fichiers que Claude a modifiés. **Commits et PR** : les `git commit` et `gh pr create` lancés par Claude.
- **Heures.** Dans le fuseau local de ta machine.
- **Coût API.** Les tokens de chaque message au prix public de son modèle : entrée, écritures de cache de 5 minutes et d'une heure, lectures de cache, sortie, mode rapide. Les prix sont une copie de [pydantic/genai-prices](https://github.com/pydantic/genai-prices). La comparaison se fait avec la moyenne qu'Anthropic publie pour Claude Code en entreprise : environ 13 $ par développeur et par jour actif, et moins de 30 $ pour 90 % d'entre eux ([source](https://code.claude.com/docs/en/costs)).

## Limites

- **Transcripts purgés.** Claude Code supprime les transcripts au bout de `cleanupPeriodDays` (30 jours par défaut). Pour les mois plus anciens, prompts et tokens survivent ailleurs, mais pas les minutes, les outils ni les commandes. Pour un Wrapped complet l'an prochain, garde plus d'historique dans `~/.claude/settings.json` :
  ```json
  { "cleanupPeriodDays": 400 }
  ```
- **Claude Code uniquement.** Les conversations claude.ai ne sont pas incluses, sauf si tu donnes ton export de données à Claude comme source de pépites.
- **Si tu ne codes pas**, les écrans sur les langages, les commandes et les commits sautent. La story est plus courte, et Claude compense avec plus d'écrans perso.

## Contribuer et licence

Issues et pull requests bienvenues : le guide est dans [CONTRIBUTING.md](CONTRIBUTING.md) (en anglais), la feuille de route dans les [issues](https://github.com/Zawnia/claude-wrapped/issues).

[MIT](LICENSE). Projet de fan non officiel, sans lien avec Anthropic ni Spotify. Claude est une marque d'Anthropic, Spotify Wrapped une marque de Spotify.
