# Dokumente Fall 3 (nicht im Repository)

Die PDFs sind frei erhältlich, unterliegen aber dem Urheberrecht von STMicroelectronics. Einmal herunterladen und
mit genau diesem Dateinamen hier ablegen (Liste und URLs: `python -m src.dokument_werkzeuge --fall fall3 --liste`):

| Datei | Dokument |
| --- | --- |
| `rm0090.pdf` | RM0090 Reference Manual STM32F405/415, STM32F407/417, STM32F427/437, STM32F429/439 |
| `stm32f407vg.pdf` | Datenblatt STM32F405xx/STM32F407xx |

Danach `python -m src.dokument_werkzeuge --fall fall3 --test`: zerlegt die PDFs in nummerierte Abschnitte
(Cache `.<datei>.json` daneben) und zeigt die Zahl der Abschnitte.
