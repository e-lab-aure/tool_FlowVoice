# FlowVoice

Outil Windows de dictee vocale par raccourci clavier.  
Maintenir le raccourci pour parler, relacher pour coller le texte transcrit directement dans la zone active.

---

## Prerequis - serveur ASR

FlowVoice necessite le serveur de transcription **Lex-IA** en fonctionnement sur un PC avec GPU.

> **Repo serveur :** [e-lab-aure/tool_transcript_Lex-IA](https://github.com/e-lab-aure/tool_transcript_Lex-IA)

Suivre les instructions d'installation du repo serveur, puis noter l'adresse IP de la machine GPU.

---

## Installation

**1. Cloner le repo**
```
git clone https://github.com/e-lab-aure/tool_FlowVoice.git
cd tool_FlowVoice
```

**2. Creer l'environnement virtuel et installer les dependances**
```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

**3. Configurer la connexion au serveur**

Copier `.env.example` en `.env` et renseigner l'IP de la machine GPU :
```
FLOWVOICE_HOST=192.168.1.x     <- IP de la machine avec Lex-IA
FLOWVOICE_PORT=5000
FLOWVOICE_LANGUAGE=fr          <- langue par defaut (ou auto)
FLOWVOICE_MAX_DURATION=600     <- duree max d'une dictee en secondes
```

**4. Lancer**
```
run.bat
```

Une icone microphone apparait dans la barre des taches (pres de l'horloge).

---

## Utilisation

### Dicter du texte

| Action | Resultat |
|---|---|
| Maintenir `CTRL + ESPACE` | Debut de l'enregistrement (icone rouge pulse) |
| Relacher `CTRL + ESPACE` | Transcription envoyee au serveur (icone orange) |
| ~1-2 secondes apres | Texte colle automatiquement dans la zone active |

Le texte est insere exactement la ou le curseur se trouvait avant d'appuyer sur le raccourci - zone de texte, editeur, navigateur, etc.

### Indicateurs visuels (coin bas-droite de l'ecran)

| Couleur | Etat |
|---|---|
| Rouge pulse | Enregistrement en cours |
| Orange anime | Transcription en cours |
| Vert | Texte colle avec succes |
| Rouge fixe | Erreur (serveur inaccessible, silence detecte...) |

---

## Menu systray

Clic droit sur l'icone microphone dans la barre des taches :

- **Actif** - activer / desactiver FlowVoice sans le fermer
- **Langue** - choisir la langue de transcription (auto-detection disponible)
- **Raccourci** - changer la combinaison de touches
- **Demarrer avec Windows** - lancer FlowVoice automatiquement au demarrage
- **Quitter** - fermer l'application

Les reglages sont sauvegardes automatiquement.

---

## Langues supportees

`auto` `fr` `en` `de` `es` `it` `pt` `nl` `pl` `ru` `zh` `ja` `ko` `ar`

---

## Structure du projet

```
flowvoice.py          - point d'entree, machine a etats
config.py             - configuration reseau (.env)
settings.py           - preferences utilisateur (settings.json)
hotkey_listener.py    - detection du raccourci clavier global
recorder.py           - capture audio (16 kHz mono)
api_client.py         - envoi au serveur Lex-IA
overlay.py            - indicateur visuel flottant
paste_helper.py       - collage dans la fenetre active
shortcut_dialog.py    - dialogue de changement de raccourci
tray.py               - icone systray et menu
```
