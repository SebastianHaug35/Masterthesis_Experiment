# Master's thesis – English version (new structure, 12.12.2026)

Layout as in the Bachelor's thesis (2024): KOMA `scrartcl`, 12 pt, A4, top/bottom margins 25 mm, one-and-a-half spacing,
Times New Roman, biblatex `numeric-comp` with back references (biber), glossary footnotes with the linked term.

Build: `latexmk thesis.tex` (result: `dist/thesis.pdf`).

- Missing content: `\placeholder{...}` (red in the PDF).
- Estimated values (Chapter 5 before the final runs): `\est{0.95}` for a number, environment `estimated` for text that
  depends on estimates; both are red with "EST"/"ESTIMATE". Source: `h1/schaetzung/`. With `\finalversiontrue` in
  `preamble.tex` the build stops at every remaining estimate, so set it before submission.
- Figures: TikZ in `figures/`, common style in `figures/style.tex`.
- The German version in `../latex` stays unchanged.
