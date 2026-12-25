# H5b – Vorab-Festlegung (von Sebastian freigegeben am 22.12.2026, 19:46 Uhr, eingefroren)

Freigegeben. Ab jetzt werden Hypothese, Testschritte und Auswertung nicht mehr geändert; der Kaggle-Lauf findet genau einmal statt, und sein Ergebnis zählt in jedem Fall.

## Aufteilung von H5

- **H5a (Wechsel des Bereichs, Fall 1):** unverändert die bisherige H5 (GerLayQA → Fall 1, MRR, Wilcoxon). Ergebnis liegt vor: abgelehnt.
- **H5b (selber Bereich, Fall 3):** neu, wird mit dem Bestätigungstest unten entschieden.

## Hypothese H5b

DE: Ein Cross-Encoder, der auf erzeugten Anweisungen zu Abschnitten eines technischen Referenzhandbuchs trainiert wurde, platziert für neue Schritte aus den fürs Training gesperrten Kapiteln desselben Handbuchs den richtigen Abschnitt weiter oben als derselbe Cross-Encoder ohne Training.

EN: A cross-encoder fine-tuned on generated instructions for the sections of a technical reference manual ranks the correct section for new steps from held-out chapters of the same manual higher than the same cross-encoder without training (rank of the first reference, one-sided Wilcoxon signed-rank test, p < 0.05).

## Aufbau (unverändert gegenüber dem Vortest)

- Korpus: RM0090 (STM32F405/407/415/417/42x/43x), 1 237 Abschnitte (`split.py`).
- Für das Training gesperrt: Kapitel 3 (Flash), 6 und 7 (RCC), 8 (GPIO), 30 (USART).
- Training: 775 Anweisungen zu 511 Abschnitten (`trainingsanweisungen.txt`), je Anweisung 1 Positiv, 5 schwierige und 5 zufällige Negative (8 525 Paare), bge-reranker-v2-m3, 2 Epochen, lr 2e-5, Batch 16, max_len 384, Saaten 42, 1, 2.
- Die Modelle aus dem Vortest wurden nicht gespeichert; alle drei Saaten werden mit demselben Verfahren neu trainiert. Das Training wird nicht mehr angepasst.

## Testschritte

- 32 neue Schritte in `h1/src/h5/stm32/testschritte_h5b.json` (Abfrage = Name + Beschreibung, Referenz = Abschnitte in `vorgaben`).
- Herkunft: Registerzugriffe aus Beispielcode von ST (STM32CubeF4, LL- und HAL-Beispiele), die in den gesperrten Kapiteln beschrieben sind und keinem der 16 Schritte aus Fall 3 entsprechen. Kapitel 6 (RCC der F42x/43x) liefert keine eigenen Schritte, weil sich Fall 3 auf den STM32F407 bezieht (Kapitel 7).
- Anzahl: 32 sind doppelt so viele wie im Vortest und decken alle vier Bereiche ab (Flash 8, RCC 10, GPIO 6, USART 8).
- Formuliert hat sie Claude (wie die Trainingsanweisungen). Die Zuordnung zu den Abschnitten sollte eine Fachperson prüfen.
- SHA-256 der Datei zum Zeitpunkt dieses Entwurfs: `488ad6e26373a18277506f5fee310338b7de4b1130281947a1187754689e5da5` (eingefroren; jeder Lauf schreibt die Prüfsumme in seine Ausgabe).

| Nr | Schritt | RM0090-Abschnitte | Quelle (STM32CubeF4/Projects/…) |
|---|---|---|---|
| B01 | Flash entsperren | 3.6.1, 3.9.3 | STM324xG_EVAL/Examples/FLASH/FLASH_EraseProgram: HAL_FLASH_Unlock() |
| B02 | Programmierbreite wählen | 3.6.2, 3.9.7 | STM324xG_EVAL/Examples/FLASH/FLASH_EraseProgram: VoltageRange = FLASH_VOLTAGE_RANGE_3 |
| B03 | Flash-Sektor löschen | 3.6.3, 3.9.7 | STM324xG_EVAL/Examples/FLASH/FLASH_EraseProgram: HAL_FLASHEx_Erase() |
| B04 | Wort in den Flash schreiben | 3.6.4, 3.9.7 | STM324xG_EVAL/Examples/FLASH/FLASH_EraseProgram: HAL_FLASH_Program(FLASH_TYPEPROGRAM_WORD, …) |
| B05 | Flash wieder sperren | 3.9.7, 3.6.1 | STM324xG_EVAL/Examples/FLASH/FLASH_EraseProgram: HAL_FLASH_Lock() |
| B06 | Fehler nach dem Programmieren auswerten | 3.9.5 | STM324xG_EVAL/Examples/FLASH/FLASH_EraseProgram: HAL_FLASH_GetError() |
| B07 | Vorabruf und Caches einschalten | 3.5.2, 3.9.1 | STM324xG_EVAL/Examples/FLASH/FLASH_EraseProgram: __HAL_FLASH_PREFETCH_BUFFER_ENABLE(), __HAL_FLASH_INSTRUCTION_CACHE_ENABLE(), __HAL_FLASH_DATA_CACHE_ENABLE() |
| B08 | Schreibschutz für Sektoren setzen | 3.7.4, 3.7.2, 3.9.9 | STM324xG_EVAL/Examples/FLASH/FLASH_WriteProtection: HAL_FLASH_OB_Unlock(), HAL_FLASHEx_OBProgram(OPTIONBYTE_WRP), HAL_FLASH_OB_Launch() |
| B09 | Externen Takt im Bypass-Betrieb nutzen | 7.2.1, 7.3.1 | STM32F411RE-Nucleo/Examples_LL/RCC/RCC_UseHSEasSystemClock: LL_RCC_HSE_EnableBypass() |
| B10 | Taktüberwachung einschalten | 7.2.7, 7.3.1 | STM32F411RE-Nucleo/Examples_LL/RCC/RCC_UseHSEasSystemClock: LL_RCC_HSE_EnableCSS() |
| B11 | Internen Oszillator einschalten | 7.2.2, 7.3.1 | STM32F411RE-Nucleo/Examples_LL/RCC/RCC_UseHSI_PLLasSystemClock: LL_RCC_HSI_Enable(), LL_RCC_HSI_IsReady() |
| B12 | Interrupt für stabilen Quarz freigeben | 7.3.4 | STM32F411RE-Nucleo/Examples_LL/RCC/RCC_UseHSEasSystemClock: LL_RCC_EnableIT_HSERDY() |
| B13 | Systemtakt an einem Pin ausgeben | 7.2.10, 7.3.3 | STM32F4-Discovery/Examples/RCC/RCC_ClockConfig: HAL_RCC_MCOConfig(RCC_MCO2, RCC_MCO2SOURCE_SYSCLK, RCC_MCODIV_2) |
| B14 | Takt für USART1 freigeben | 7.3.14 | STM32F411RE-Nucleo/Examples_LL/USART/USART_HardwareFlowControl: LL_APB2_GRP1_EnableClock(LL_APB2_GRP1_PERIPH_USART1) |
| B15 | Takt für DMA2 freigeben | 7.3.10 | STM32F411RE-Nucleo/Examples_LL/USART/USART_SyncCommunication_FullDuplex_IT: LL_AHB1_GRP1_EnableClock(LL_AHB1_GRP1_PERIPH_DMA2) |
| B16 | Ursache des letzten Resets ermitteln | 7.3.21, 7.1.1 | STM32F411RE-Nucleo/Examples_LL/IWDG/IWDG_RefreshUntilUserEvent: LL_RCC_IsActiveFlag_IWDGRST(), LL_RCC_ClearResetFlags() |
| B17 | Internen Niederfrequenz-Oszillator einschalten | 7.2.5, 7.3.21 | STM32F411RE-Nucleo/Examples_LL/IWDG/IWDG_RefreshUntilUserEvent: LL_RCC_LSI_Enable() |
| B18 | Takt der Echtzeituhr wählen | 7.2.8, 7.3.20, 7.2.4 | STM32F411RE-Nucleo/Examples_LL/RTC/RTC_Calendar: LL_RCC_LSE_Enable(), LL_RCC_SetRTCClockSource(), LL_RCC_EnableRTC() |
| B19 | Ausgang als Gegentakt oder offenen Drain schalten | 8.4.2, 8.3.10 | STM32F411RE-Nucleo/Examples_LL/GPIO/GPIO_InfiniteLedToggling: LL_GPIO_SetPinOutputType(…, LL_GPIO_OUTPUT_PUSHPULL) |
| B20 | Flankensteilheit einstellen | 8.4.3 | STM32F411RE-Nucleo/Examples_LL/USART/USART_Communication_Rx_IT: LL_GPIO_SetPinSpeed(…, LL_GPIO_SPEED_FREQ_HIGH) |
| B21 | Pull-up-Widerstand zuschalten | 8.4.4, 8.3.9 | STM32F411RE-Nucleo/Examples_LL/USART/USART_Communication_Rx_IT: LL_GPIO_SetPinPull(…, LL_GPIO_PULL_UP) |
| B22 | Leuchtdiode umschalten | 8.4.6, 8.4.7 | STM32F411RE-Nucleo/Examples_LL/GPIO/GPIO_InfiniteLedToggling: LL_GPIO_TogglePin() |
| B23 | Taster abfragen | 8.4.5, 8.3.9 | STM32F411RE-Nucleo/Examples_LL/USART/USART_HardwareFlowControl: LL_GPIO_IsInputPinSet(USER_BUTTON_GPIO_PORT, USER_BUTTON_PIN) |
| B24 | USART1 auf die Pins PA9 und PA10 legen | 8.4.10, 8.3.2 | STM32F411RE-Nucleo/Examples_LL/USART/USART_HardwareFlowControl: LL_GPIO_SetAFPin_8_15(GPIOA, LL_GPIO_PIN_9/10, LL_GPIO_AF_7) |
| B25 | Empfänger einschalten | 30.3.3, 30.6.4 | STM32F411RE-Nucleo/Examples_LL/USART/USART_Communication_Rx_IT: LL_USART_SetTransferDirection(…, LL_USART_DIRECTION_TX_RX) |
| B26 | Empfangsinterrupt freigeben | 30.4, 30.6.4 | STM32F411RE-Nucleo/Examples_LL/USART/USART_Communication_Rx_IT: LL_USART_EnableIT_RXNE() |
| B27 | Empfangenes Byte lesen | 30.3.3, 30.6.2, 30.6.1 | STM32F411RE-Nucleo/Examples_LL/USART/USART_Communication_Rx_IT: LL_USART_ReceiveData8() |
| B28 | Empfangsfehler behandeln | 30.6.6, 30.6.1, 30.3.3 | STM32F411RE-Nucleo/Examples_LL/USART/USART_Communication_Rx_IT: LL_USART_EnableIT_ERROR(), LL_USART_ClearFlag_ORE() |
| B29 | Hardware-Flusskontrolle einschalten | 30.3.14, 30.6.6 | STM32F411RE-Nucleo/Examples_LL/USART/USART_HardwareFlowControl: LL_USART_SetHWFlowCtrl(USART1, LL_USART_HWCONTROL_RTS_CTS) |
| B30 | Parität einstellen | 30.3.7, 30.6.4 | STM324xG_EVAL/Examples/UART/UART_Hyperterminal_IT: Parity = UART_PARITY_ODD |
| B31 | DMA für Senden und Empfangen freigeben | 30.3.13, 30.6.6 | STM32F411RE-Nucleo/Examples_LL/USART/USART_SyncCommunication_FullDuplex_DMA: LL_USART_EnableDMAReq_TX(), LL_USART_EnableDMAReq_RX() |
| B32 | Synchronen Takt ausgeben | 30.3.9, 30.6.5 | STM32F411RE-Nucleo/Examples_LL/USART/USART_SyncCommunication_FullDuplex_IT: LL_USART_EnableSCLKOutput(), LL_USART_ConfigClock() |

## Kennzahl und Entscheidung (programmiert in `auswertung_h5b.py`)

1. Je Schritt: Rang des am besten platzierten Referenzabschnitts unter allen 1 237 Abschnitten.
2. Trainiert: Median dieses Rangs über die drei Saaten. Untrainiert: ein Lauf.
3. Einseitiger Wilcoxon-Vorzeichen-Rang-Test (trainiert < untrainiert) über die 32 Schritte. H5b ist gestützt bei p < 0,05, sonst nicht gestützt.
4. Zusätzlich berichtet, ohne Einfluss auf die Entscheidung: Test je Saat, MRR, R@10, Median-Rang.

## Stellung der bisherigen Läufe

Die 16 Schritte aus Fall 3 und die 42 erzeugten Testanweisungen (Läufe vom 19. bis 22.12.) sind der Vortest. Sie haben H5b erst nahegelegt und werden in der Thesis offen als Vortest genannt.

## Durchführung

Kaggle-Notebook `h1/colab/h5b_stm32_kaggle.ipynb` (Basislinie + 3 Saaten, nur Testmenge h5b, ~4–5 h), danach `python -m src.h5.stm32.auswertung_h5b --ordner <ergebnisse_h5b>`.

## Ergebnis (Kaggle-Lauf 22./23.12.2026, Commit a0eca70, Prüfsumme stimmt)

H5b gestützt: Median-Rang 5,5 → 2, 18 Schritte besser, 9 gleich, 5 schlechter, einseitiger Wilcoxon p = 0,0041. Je Saat p = 0,003 / 0,039 / 0,014; MRR 0,37 → 0,48–0,56; R@10 0,45 → 0,58–0,65. Einzelheiten: `laeufe_h5b/auswertung_h5b.md`.
