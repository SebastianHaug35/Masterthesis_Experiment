# Masterarbeit – LaTeX

Formatvorlage wie in der Bachelorarbeit (2024, Drive: `Masterthesis/Bachelorthesis`): KOMA `scrartcl`, 12 pt, A4, Ränder oben/unten 25 mm (seitlich Standard), 1,5-zeilig, Times New Roman im ganzen Text, XeLaTeX, nummerierte Zitate.

## Bauen
```
latexmk thesis.tex      # Ergebnis: dist/thesis.pdf
```

## Vorher einmalig
- HM-Logo liegt unter `assets/branding/hm_logo.pdf` im Repo, nichts zu tun
- Schrift Times New Roman installiert haben (sonst Ersatz TeX Gyre Termes)

## Arbeitsweise
- Inhalt entsteht im Claude Doc „Masterarbeit – Entwurf“; nur abgesegnete Sätze werden hierher übertragen.
- Offene Stellen: `\offen{...}` (rot im PDF) – vor Abgabe muss keines mehr übrig sein.
- Quellen: nur in `literatur.bib`, zitieren mit `\cite{schluessel}`.
