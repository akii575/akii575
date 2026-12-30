#!/usr/bin/env python3
"""Aggiunge i satelliti dei visitatori e ridisegna gli SVG. Solo libreria standard.

Sicurezza: dalle issue si leggono numero, username e titolo. Il titolo serve solo per un confronto
in memoria: non viene mai stampato, scritto o passato a un comando. Il testo non viene mai letto.
Nei file entra soltanto lo username, validato con USER e poi escapato.
"""
import json, math, os, re, subprocess, sys
from html import escape
from pathlib import Path

QUI = Path(__file__).resolve().parent
RADICE = QUI.parent.parent
DATI = QUI / "equipaggio.json"
TITOLO = "Lancia il mio satellite"
MAX = 24
# regole di GitHub: 1-39 caratteri, lettere, cifre e trattini singoli, mai ai bordi
USER = re.compile(r"[A-Za-z0-9](?:-?[A-Za-z0-9]){0,38}", re.ASCII)
PHONE = 12  # su telefono i nomi di 24 satelliti sarebbero illeggibili: gli ultimi 12


def valido(u):
    return isinstance(u, str) and len(u) <= 39 and USER.fullmatch(u) is not None


def leggi(p=DATI):
    return [u for u in json.loads(p.read_text())] if p.exists() else []


def aggiungi(equipaggio, u):
    """Ritorna 'nuovo', 'presente' o 'rifiutato'. Modifica la lista solo se nuovo."""
    if not valido(u):
        return "rifiutato"
    if u.lower() in (x.lower() for x in equipaggio):
        return "presente"
    equipaggio.append(u)
    return "nuovo"


def f(v):
    return f"{v:.2f}".rstrip("0").rstrip(".").replace("-0", "0") if abs(v) < .005 else f"{v:.2f}".rstrip("0").rstrip(".")


def corpo(u, tinta, fg, bg, phone):
    lim = 12 if phone else 16
    nome = "il tuo nome" if u is None else escape(u if len(u) <= lim else u[:lim - 1] + "\u2026", quote=True)
    k = .75 if phone else .85
    pan = "".join(f'<path d="M{x} -4.5h12v9h-12zM{x+4} -4.5v9M{x+8} -4.5v9" fill="#9CCFCB" stroke="#0A1F26"/>' for x in (-17, 5))
    return (f'<g transform="scale({k})">{pan}<path d="M0 -6V-11" stroke="{fg}"/><circle cy="-12" r="2" fill="{tinta}"/>'
            f'<rect x="-4.5" y="-6" width="9" height="12" rx="2" fill="#EEF1E8" stroke="#0A1F26"/></g>'
            f'<text y="{20 if phone else 25}" font-size="{13 if phone else 15}" font-weight="600" text-anchor="middle" fill="{fg}" '
            f'stroke="{bg}" stroke-width="3" paint-order="stroke" stroke-linejoin="round">{nome}</text>')


def orbita(equipaggio, tema, phone):
    """Riempie prima l'anello esterno. Stessa matematica di orbiter() in design/build.py."""
    if not equipaggio:
        equipaggio = [None]  # posto libero, mostrato come invito
    fg, bg = ("#EEF1E8", "#0A1F26") if tema == "dark" else ("#0A1F26", "#EEF1E8")
    cx, cy = (180, 306) if phone else (440, 258)
    anelli = [(142, 148, 6, 120), (96, 98, 4, 90), (50, 50, 2, 60)] if phone else [(380, 146, 12, 120), (265, 98, 8, 90), (150, 52, 4, 60)]
    resto, dietro, davanti = equipaggio[-(PHONE if phone else MAX):], "", ""
    K = .1 if phone else .22
    for a, b, posti, T in anelli:
        gruppo, resto = resto[:posti], resto[posti:]
        for i, u in enumerate(gruppo):
            p = ((i / len(gruppo)) + .07 + a / 1000) % 1
            c, s = math.cos(2 * math.pi * p), math.sin(2 * math.pi * p)
            dentro = corpo(u, ("#F0532D", "#F4B740")[i % 2], fg, bg, phone)
            for cls, vis in (("bk", s <= 0), ("fr", s > 0)):
                g = (f'<g class="o"><g transform="translate({cx} {cy})"><g class="{cls}" opacity="{int(vis)}" style="--t:{T}s;animation-delay:{f(-p*T)}s">'
                     f'<g class="ox" style="--a:{a}px;--h:{T/2}s;animation-delay:{f(-p*T)}s;transform:translateX({f(a*c)}px)">'
                     f'<g class="oy" style="--b:{b}px;--s0:{1-K:.2f};--s1:{1+K:.2f};--h:{T/2}s;animation-delay:{f(-(p+.25)*T)}s;transform:translateY({f(b*s)}px) scale({f(1+K*s)})">'
                     f'{dentro}</g></g></g></g></g>\n')
                if cls == "bk":
                    dietro += g
                else:
                    davanti += g
    return dietro, davanti


def disegna(equipaggio, dest=None):
    dest = dest or RADICE / "assets"
    equipaggio = [u for u in equipaggio if valido(u)]  # anche il file dati viene ricontrollato
    tot = len(equipaggio)
    conta = "Nessun satellite in orbita: il primo posto è tuo." if not tot else "1 satellite in orbita. Aggiungi il tuo." if tot == 1 else f"{tot} satelliti in orbita. Aggiungi il tuo."
    desc = conta + (" Gli ultimi: " + ", ".join(equipaggio[-MAX:]) + "." if tot else "")
    for tema in ("dark", "light"):
        for phone in (False, True):
            nome = f'{"phone-" if phone else ""}{tema}.svg'
            dietro, davanti = orbita(equipaggio, tema, phone)
            t = (QUI / f"modello-{nome}").read_text()
            for k, v in (("@@DESC@@", escape(desc)), ("@@CONTA@@", escape("Il primo posto in orbita è tuo." if phone and not tot else conta)), ("@@DIETRO@@", dietro), ("@@DAVANTI@@", davanti)):
                t = t.replace(k, v)
            (dest / f"satelliti-{nome}").write_text(t)


# ---------- GitHub ----------
def run(*args):
    """Mai una shell: ogni argomento resta un argomento."""
    return subprocess.run(args, check=True, capture_output=True, text=True, cwd=RADICE).stdout


RISPOSTE = {
    "nuovo": "Satellite in orbita, @{u}. Lo vedi nel [profilo](https://github.com/{o}) entro qualche minuto.\n\nYour satellite is in orbit.",
    "presente": "Il tuo satellite è già in orbita, @{u}: ne basta uno a testa.\n\nYour satellite is already in orbit.",
    "rifiutato": "Questo account non può lanciare un satellite: accetto solo utenti normali di GitHub.\n\nOnly regular GitHub users can launch a satellite.",
}


def main():
    repo = os.environ["GITHUB_REPOSITORY"]
    # Si lavorano tutte le richieste aperte: se GitHub scarta un'esecuzione in coda, la recupera la successiva.
    issue = json.loads(run("gh", "api", f"repos/{repo}/issues?state=open&sort=created&direction=asc&per_page=100"))
    richieste = [(int(i["number"]), i["user"]["login"]) for i in issue
                 if "pull_request" not in i and (i.get("title") or "").strip() == TITOLO]
    if not richieste:
        return print("Nessuna richiesta.")
    equipaggio, esiti = leggi(), []
    for num, u in richieste:
        esiti.append((num, u, aggiungi(equipaggio, u)))
    if any(e == "nuovo" for *_, e in esiti):
        DATI.write_text(json.dumps(equipaggio, indent=1) + "\n")
        disegna(equipaggio)
        run("git", "config", "user.name", "github-actions[bot]")
        run("git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")
        run("git", "add", "assets", ".github/satelliti/equipaggio.json")
        run("git", "commit", "-m", "Nuovo satellite in orbita")
        run("git", "pull", "--rebase")
        run("git", "push")
    for num, u, e in esiti:
        testo = RISPOSTE[e].format(u=u, o=repo.split("/")[0]) if e != "rifiutato" else RISPOSTE[e]
        run("gh", "api", f"repos/{repo}/issues/{num}/comments", "-f", f"body={testo}")
        run("gh", "api", "-X", "PATCH", f"repos/{repo}/issues/{num}", "-f", "state=closed", "-f", "state_reason=completed")
        print(f"Issue {num}: {e}")


if __name__ == "__main__":
    if sys.argv[1:] == ["disegna"]:
        disegna(leggi())
    else:
        main()
