# Délibérations: a drafting assistant for municipal council decisions

In France, every decision of a municipal council becomes a *délibération*: a formal document with fixed formulas, legal references, the
list of those present and the exact result of the vote. This web app turns a short form and a few plain sentences into a complete
draft in Word, in the house style of the municipality.

It was built for **one real user**, with nothing to install: it opens in a browser and can be added to a phone like an app. This repository is a **showcase**: how it works, and a few parts rewritten as readable samples. The app itself,
its address and its data stay private.

> **Built with Claude Code**, an AI coding assistant that wrote much of the code under my direction.

*Résumé en français [plus bas](#en-français).*

## What it does

- **A form, then your own words.** Date, people present and votes go into fields; the decision itself is explained in plain sentences.
- **The text appears while it is written**, and "make the second paragraph shorter" is enough to change it.
- **The style comes from examples.** The app reads earlier published decisions (Word, PDF or text) and follows their wording.
- **It does not guess.** What is missing is marked `[À COMPLÉTER : …]`, an uncertain legal reference `[À VÉRIFIER : …]`, and both are
  highlighted in the preview.
- **A finished Word file:** header, box with the numbers, attendance, framed title, body and signature block.
- **A history** of earlier decisions, encrypted.

## How it works

```mermaid
flowchart LR
  U["Browser or phone<br/>holds the data key"] -- HTTPS --> A["FastAPI app<br/>home server"]
  A --> R{"Standard act?"}
  R -- yes --> T["Fixed template<br/>no AI, instant"]
  R -- no --> C["Claude API<br/>instructions, examples, form"]
  T --> P["Draft in the browser<br/>open points highlighted"]
  C -- as it is written --> P
  P --> D[("SQLite<br/>encrypted records")]
  P --> W["Word file<br/>layout made by code"]
```

**Code does what must be exact, the model does the prose.** The header, the attendance list, the box with the numbers and the
signature block are built by code from the form. The model only writes the body. It must repeat the result of the vote exactly as
given, and mark it `[À VÉRIFIER : …]` when the numbers do not add up.

**Some acts need no AI.** Appointing the secretary or approving the minutes always follows the same sentence. A template writes them
instantly and for free, and the model takes over only when the vote is unusual.

**The fixed part is cached.** Instructions and examples are identical each time, so they go first and are cached by the API. Only the
form changes, which makes a series of drafts for the same meeting faster and cheaper.

## Security and privacy

The app is reachable from the internet, so it was designed with the assumption that somebody will try the door.

| Risk | Answer |
|---|---|
| Somebody gets the database file or a backup | Every record is encrypted (AES-256-GCM). The key is locked with the user's password and is never written to disk → [`vault.py`](samples/vault.py) |
| The person who runs the server is curious | A one-time invitation code creates the account, then it is worthless. The password is chosen by the user and known to nobody else |
| Password guessing | 5 mistakes per address, 30 in total, in 15 minutes → [`login_guard.py`](samples/login_guard.py) |
| Forgotten password | A recovery code, shown once. Without both, the data is lost, and the app says so |
| Injected scripts | A strict Content-Security-Policy: no inline script, no foreign source |
| Curious visitors | No API documentation, no open port on the router: a tunnel leads to this one app only |
| A lost phone | "Sign out all devices", and a new password without encrypting everything again |

**Limits, honestly.** Encryption protects the stored data, not a running server that somebody controls. While a draft is being
written, the form and the examples are sent to the Claude API. And a draft stays a draft: a person reads it, completes the marks and signs.

## What went wrong, and what I changed

A full review in December 2026 started the app with a fake AI and an empty database, and then did in a real browser what users do on a bad day: stop
halfway, lose the connection, open another document too early. The server held. The interface did not:

- **Half a text replaced a whole one.** When a correction was interrupted, the unfinished text was saved over the finished one, and the screen
  said "saved". → A text counts as finished only when the server has said so; until then the old one stays. *The end of a stream is
  information too: without it, nothing is complete.*
- **The text landed in the wrong document.** Opening an older draft while a new one was being written mixed the two. → No other document
  opens until the writing has ended.
- **Old documents changed with the present.** A new council member could appear in a decision from last year. → Each record keeps its own list of
  members. *A document remembers its own time.*

Each of these is now a test: 12 in a real browser, 6 on the server, all without the AI and without real data.

## Samples

| File | What it shows |
|---|---|
| [`samples/vault.py`](samples/vault.py) | Envelope encryption: one data key, two locks (password and recovery code) |
| [`samples/login_guard.py`](samples/login_guard.py) | Rate limit per address and in total |
| [`samples/open_points.py`](samples/open_points.py) | Finding what the model left open |

```bash
pip install cryptography
python3 -m unittest discover -s tests
```

They are English rewrites of parts of the app, with their own tests.

**Stack:** Python, FastAPI, SQLite, `cryptography`, python-docx, Claude API, plain HTML/CSS/JavaScript (installable web app), systemd,
Tailscale Funnel. It runs on my [home server](https://github.com/halisenturk/homelab).

## En français

Une application web qui rédige des projets de délibérations du conseil municipal. On remplit un court formulaire, on explique la décision
avec ses propres mots, et l'application prépare un document Word complet, dans le style habituel de la commune. Elle n'invente rien : ce qui
manque est marqué « À COMPLÉTER », une référence juridique incertaine « À VÉRIFIER ». L'en-tête, les présences et le bloc de signature sont
produits par le programme, pas par l'IA. Les données enregistrées sont chiffrées avec une clé que seul l'utilisateur peut ouvrir.
Une personne relit, complète et signe. Dix-huit tests, dont douze dans un vrai navigateur, vérifient notamment qu'aucun texte ne se perd en cas de coupure.

## License

The code in `samples/` and `tests/` is under the [MIT license](LICENSE).
