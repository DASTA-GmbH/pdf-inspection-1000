---
pretty_name: PDF Inspection 1000
license: cc-by-4.0
language:
- de
- en
tags:
- pdf
- synthetic
- document-processing
- metadata
- document-analysis
configs:
- config_name: default
  data_files:
  - split: test
    path: cases.jsonl
---

# PDF Inspection 1000

[English](#english) · [Deutsch](#deutsch) · [PDFs](https://huggingface.co/datasets/Dasta-GmbH/pdf-inspection-1000/resolve/main/pdfs.zip) · [JSONL](https://huggingface.co/datasets/Dasta-GmbH/pdf-inspection-1000/resolve/main/cases.jsonl) · [Results](https://huggingface.co/datasets/Dasta-GmbH/pdf-inspection-1000/resolve/main/results.json) · [Code](https://github.com/DASTA-GmbH/pdf-inspection-1000)

## English

**How much does a plain-text export miss?** Compare `PI-0279.pdf` and `PI-0295.pdf`. Both report 21 units of stock. In the second file the document properties list a review group, a note on page 2 asks about returns, the file panel lists `B32.txt` and the status line is lighter. The extracted page text is identical.

DASTA GmbH constructed these synthetic records for publication review exercises and regression tests. All records, groups and quantities are invented. The PDFs use five topics, two languages and six variants per topic and language. Each of the 60 groups has all 16 combinations of four binary features. A further 40 controls have a glossary mentioning author, note and attachment, plus a blank or empty author field. This makes 100 controls with no positive flags, including one per group. The test split contains 500 German and 500 English documents.

### Inspect the data

Download the ZIP for the files and the JSONL for labels. The viewer shows the manifest only. A ZIP member has the exact name in `file`. No extraction is needed to read a case.

```python
import json
from hashlib import sha256
from zipfile import ZipFile

with open("cases.jsonl", encoding="utf-8") as rows:
    case = next(r for r in map(json.loads, rows) if r["id"] == "PI-0295")
with ZipFile("pdfs.zip") as archive:
    data = archive.read(case["file"])
assert sha256(data).hexdigest() == case["sha256"]
print(case["expected"], case["note_pages"])
```

| JSONL key | Meaning |
| --- | --- |
| `id`, `file`, `sha256` | Stable case ID, ZIP member, SHA-256 of PDF bytes |
| `group`, `topic`, `language`, `decoy` | Matched group B01–B60 or extra control C01–C40, subject, de/en, glossary control |
| `expected`, `observed` | Four booleans set by design and separately read from PDF bytes |
| `pages`, `note_pages`, `low_contrast_pages` | Page count and one-based page lists, empty when absent |
| `status_color_space`, `status_gray_8bit` | Intended status line colour operator family and neutral channel value from 0 to 255 |
| `min_ratio` | Lowest text-to-white ratio in the file, rounded to four decimal places after comparison |

The four flags cover a nonblank document information author (`author`), a page text annotation with content (`note`), an embedded plain-text file (`attachment`) and a text fill ratio below 4.5 against white (`low_contrast`). Only the status line crosses that threshold. The code treats grayscale as equal sRGB channels. This is a fixed exercise rule.

### What the reference run found

In every group, pypdf 7.4.2 returned the same page text across all 16 variants. It extracted the status sentence in all 1,000 files. Only page 2 held the note in 240 of 480 cases with notes. The same count applies to low contrast. Across the 1,500 pages, the reference inspection agreed with 480 positives and 520 negatives per feature. The design determines the frequencies. The generator and the reference inspector share a project, so the results measure consistency on these templates. They cannot establish accuracy on real files, safety or accessibility conformance.

To compare another tool, give it only the PDF bytes. Hold the labels and observations back until scoring. Keep whole groups together if making subsets. See the [reproduction and scoring guide](https://github.com/DASTA-GmbH/pdf-inspection-1000) and the [study](https://www.dasta-gmbh.de/en/insights/pdf-study/).

## Deutsch

**Was fehlt in einem reinen Textauszug?** Vergleichen Sie `PI-0211.pdf` und `PI-0499.pdf`. Im zweiten Lagerbericht ist die Statuszeile um eine Graustufe heller. Der berechnete Kontrast sinkt von 4,5422 auf 4,4781 und unterschreitet die für diese Übung festgelegte Grenze von 4,5. Der ausgelesene Seitentext bleibt gleich. In `PI-0266.pdf` finden Sie zusätzlich eine Autorengruppe, eine Notiz und eine eingebettete Textdatei.

DASTA GmbH hat alle Vorgänge, Mengen und Gruppen für diese Übung erfunden. Fünf Themen, zwei Sprachen und je sechs Varianten ergeben 60 Gruppen mit jeweils allen 16 Merkmalskombinationen. Dazu kommen 40 Kontrollen, die Begriffe wie „Anhang“ nur im Glossar erwähnen und ein leeres oder nur mit Leerzeichen gefülltes Autorfeld haben. Zusammen mit den 60 Grundfassungen enthalten 100 PDFs keines der vier Merkmale. Je 500 Dokumente sind deutsch und englisch.

Die Vorschau zeigt die Fallliste. Laden Sie `pdfs.zip` und `cases.jsonl` herunter. Das Python-Beispiel oben liest eine Datei direkt aus dem Archiv und vergleicht die Prüfsumme. Die Zeile enthält Fallkennung, Dateinamen, Gruppe, Thema, Sprache und die Kennzeichnung der zusätzlichen Kontrollen (`decoy`). Die Vorgaben stehen unter `expected`, die Messwerte unter `observed`. Geprüft werden ein ausgefülltes Autorfeld (`author`), eine Textnotiz mit Inhalt (`note`), eine eingebettete Textdatei (`attachment`) und ein Textkontrast unter 4,5 auf Weiß (`low_contrast`). Seitenzahlen beginnen bei 1. Farbraum und Grauwert beschreiben die Statuszeile. `min_ratio` ist der kleinste berechnete Kontrast im Dokument, nach dem Vergleich auf vier Nachkommastellen gerundet.

In allen 60 Gruppen lieferte pypdf 7.4.2 für die 16 Fassungen jeweils denselben Seitentext. Die Statuszeile ließ sich in allen 1.000 PDFs auslesen. Je 240 von 480 Notizen und kontrastarmen Zeilen standen ausschließlich auf der zweiten Seite. Die Referenzprüfung bestätigte auf insgesamt 1.500 Seiten je Merkmal 480 positive und 520 negative Fälle. Diese Häufigkeiten sind vorgegeben. Erzeugung und Prüfung kommen aus demselben Projekt. Der Abgleich erlaubt keine Aussage zur Verbreitung in echten Dokumenten, zur Sicherheit oder zur Barrierefreiheit.

Geben Sie anderen Prüfprogrammen nur die PDFs. Nutzen Sie Sollwerte und Messergebnisse erst zur Auswertung. Halten Sie beim Aufteilen vollständige Gruppen zusammen. Die [Anleitung](https://github.com/DASTA-GmbH/pdf-inspection-1000#deutsch) und die [Studie](https://www.dasta-gmbh.de/wissen/pdf-studie/) erläutern das Vorgehen.

## Attribution · Quellenangabe

DASTA GmbH (2026), [PDF Inspection 1000, v0.1.0](https://huggingface.co/datasets/Dasta-GmbH/pdf-inspection-1000). PDFs, cases and results / PDFs, Fallliste und Ergebnisse © DASTA GmbH, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Indicate changes when adapting the data. Bitte Änderungen an den Daten kenntlich machen. [Source code / Quellcode](https://github.com/DASTA-GmbH/pdf-inspection-1000) · Apache-2.0.
