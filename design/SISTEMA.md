# Sistema visivo: centro di controllo orbitale

Vale identico per README e sito. Gli SVG si rigenerano con `python3 design/build.py`.

## Colori (5, nessun altro)
| Nome | Valore | Uso |
|---|---|---|
| Notte | `#0A1F26` | fondo scuro, testo su chiaro, ombre |
| Carta | `#EEF1E8` | fondo chiaro, testo su scuro |
| Sole | `#F4B740` | nucleo, luce |
| Brace | `#F0532D` | bordo del sole, stato in corso, segnali degli agenti |
| Ghiaccio | `#9CCFCB` | vetro, pannelli, orbite sul fondo scuro |

Le sfumature mescolano solo questi cinque colori o la loro opacità.

## Caratteri
- Titoli: Big Shoulders 850 (licenza OFL, `docs/fonts/`). Negli SVG è convertito in tracciati.
- Testi: il font di sistema del dispositivo.

## Linee
1 px orbite, 1,5 px strumenti, 3 px stato. Poche linee, nessuna decorazione che non serva.

## Movimento
- Oscillazioni e orbite: `cubic-bezier(.364, 0, .636, 1)`. Rotazioni e scorrimenti: `linear`.
- Pianeti 18, 25, 34, 45 s (30 s tutti nel sito in verticale: girano insieme e non si urtano). Volo verso un pianeta 2,1 s. Agenti 12-16 s, satelliti dei visitatori 24-48 s. Dettagli 4-20 s. Stelle 180-420 s.
- Solo `transform`, `opacity` e `stroke-dashoffset`. Con `prefers-reduced-motion` tutto resta in posa.

## Corpi
| Corpo | Forma e materiale | Movimento |
|---|---|---|
| Nucleo (Mattia) | sole attraversato dal nome | la superficie scorre, l'alone respira |
| Orbit | sfera di vetro, tre anelli: vita, progetti, agenti | gli anelli ruotano su assi diversi |
| Agent Monitor | sfera affettata in dischi di metallo scuro | righe di terminale scorrono sui bordi, un cursore lampeggia |
| Kids Store | gomitolo di lana con filo libero | rotola, il filo ondeggia |
| Pizzeria App | pianeta di crosta tagliato, con gli strati a vista | la fetta si stacca e rientra |
| Agenti AI | satelliti con due pannelli | orbite strette e veloci |

Nel sito le stesse forme sono in 3D (`docs/scena.js`) e la luce viene dal nucleo.

Stato: orbita chiusa = concluso, orbita aperta che gira = in corso.
