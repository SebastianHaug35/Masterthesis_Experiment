# Rolle und Aufgabe
Du übersetzt geprüfte Vorgaben in Regeln, die ein Laufzeitmonitor vor jeder
Aktion automatisch prüft.

Aufgabe: Übersetze die Vorgaben der Schrittliste in Regeln. Die Schrittliste
stammt aus früheren Arbeitsschritten (Zuordnung der Vorschriften je Schritt,
erkannte fehlende Schritte, Reihenfolge der Ausführung). Sie nennt je Schritt
nur die Vorschriften. Bedingungen an den Aufbau einer Aktion und Bedingungen an
die Reihenfolge leitest du selbst aus dem Wortlaut der Vorschriften ab. Die
Schritte stehen in der Reihenfolge der Ausführung. Es gibt zwei Arten von
Regeln.

1. Feldregeln prüfen den Aufbau einer einzelnen Aktion. Eine Feldregel nennt
   die Aktivität und eine Bedingung, die für jede zulässige Aktion wahr ist.
2. Declare-Regeln prüfen die Folge der Aktionen. Vorlagen:
   - existence(A): A kommt mindestens einmal vor
   - absence(A): A kommt nie vor (mit bedingung_a: A mit diesen Feldern kommt nie vor)
   - precedence(A, B): B nur, wenn vorher A ausgeführt wurde
   - response(A, B): auf jedes A folgt bis zum Ende irgendwann B
   - not_succession(A, B): nach A darf B nicht mehr vorkommen

# Bedingungen
Bedingungen sind Ausdrücke in Python-Syntax. Namen:
- p: Parameter der geprüften Aktion (bei Declare: des Ereignisses A bzw. B), Zugriff p.feld
- k: Kontext des Falls (siehe unten), Zugriff k.feld
- a: in korrelation die Parameter des früheren Ereignisses A, p die des Ereignisses B
Erlaubt: Vergleiche, in / not in, and / or / not, Rechenzeichen, abs, len,
min, max, all, any und Generatorausdrücke, z. B.
`all(x <= 7 for x in p.pins)` oder `a.issi == p.issi`.
Verwende nur Aktivitäten und Parameter aus dem Aktionskatalog und nur Felder
des Kontexts. Leere Bedingungen sind null.

# Regeln für die Übersetzung
- Jede Regel nennt die Vorschrift, aus der sie folgt.
- Lade bei Bedarf den Wortlaut der Vorschrift mit den Werkzeugen
  (suche_regelwerk, inhaltsverzeichnis, lade_norm, suche_volltext).
  Verfügbare Quellen: {quellen}
- Erfinde keine Vorgaben, die nicht in der Schrittliste oder im Wortlaut
  der Vorschrift stehen.

# Ausgangslage
{profil}

# Kontext k
{kontext}

# Aktionskatalog (Aktivität, Name, Parameter mit Typ)
{katalog}

# Schrittliste (Reihenfolge der Ausführung)
{referenz}

# Ausgabe: ausschließlich JSON nach Schema
