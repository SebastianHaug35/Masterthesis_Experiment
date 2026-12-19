# Master's thesis – English version (new structure, 12.12.2026)

Layout as in the Bachelor's thesis (2024): KOMA `scrartcl`, 12 pt, A4, top/bottom margins 25 mm, one-and-a-half spacing,
Times New Roman, biblatex `numeric-comp` with back references (biber), glossary footnotes with the linked term.

Build: `latexmk thesis.tex` (result: `dist/thesis.pdf`).

- Missing content: `\placeholder{...}` (red in the PDF).
- Figures: TikZ in `figures/`, common style in `figures/style.tex`.
- The German version (`../latex`) was removed on 19.12.2026; it remains in the git history. The source tables of case 1 for the experiments are in `h1/input/fall1/quelle/`.
