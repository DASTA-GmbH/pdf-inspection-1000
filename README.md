# PDF Inspection 1000

**Python distribution** · `dasta-pdf-inspection` for Python 3.10 or later. [Source files and examples](https://github.com/DASTA-GmbH/pdf-inspection-1000) · [Tested GitHub release](https://github.com/DASTA-GmbH/pdf-inspection-1000/releases/tag/v0.1.0). Run the repository commands below from a checkout.

[English](https://github.com/DASTA-GmbH/pdf-inspection-1000#english) · [Deutsch](https://github.com/DASTA-GmbH/pdf-inspection-1000#deutsch) · [Dataset / Datensatz](https://huggingface.co/datasets/Dasta-GmbH/pdf-inspection-1000) · [Release](https://github.com/DASTA-GmbH/pdf-inspection-1000/releases/tag/v0.1.0)

## English

**Two stock reports give the same plain text. Should they be reviewed in the same way?** Open `PI-0279.pdf` and `PI-0295.pdf`. The latter contains an author entry, an embedded text file, a review note on page 2 and a lighter status line. This project lets you isolate each difference and compare the results of your own inspection tool.

DASTA GmbH wrote the generator and the reference inspection. The package works locally and needs no account or service. It is designed for trusted exercise files. [Read the study](https://www.dasta-gmbh.de/en/insights/pdf-study/).

### Install from source and run

Use Python 3.10 or later. Run inside a fresh virtual environment from the project root. For the reference run use Python 3.12.11 and pypdf 7.4.2.

```sh
python -m pip install . "pypdf==7.4.2"
dasta-pdf-inspection build data
dasta-pdf-inspection verify data
python -m unittest discover -s tests -v
```

`build` requires a new directory. It creates `pdfs.zip`, `cases.jsonl`, `results.json` and a dataset card. You can also download the first three files from the dataset into `data` and start with `verify`. Verification regenerates every PDF in memory, compares the bytes, repeats the inspection and checks the manifest and summary. The ZIP stores entries in fixed order with a fixed timestamp and no compression. Run `python -m dasta_pdf_inspection` as an alternative to the installed command.

```python
from zipfile import ZipFile
from dasta_pdf_inspection import inspect_pdf

with ZipFile("data/pdfs.zip") as archive:
    report = inspect_pdf(archive.read("PI-0295.pdf"))
print(report["observed"])
assert report["note_pages"] == [2]
assert report["min_ratio"] == 3.7401
```

Pass PDF bytes or a local path. For a file already extracted to the working directory use `dasta-pdf-inspection inspect PI-0295.pdf`. The CLI prints JSON. A successful command exits with 0, including when a feature is present. A failed verification exits with an error. For automation, the package also exports `build_dataset(path)`, `verify_dataset(path)` and `score_predictions(path, predictions_path)`.

### Try the matched cases

Each row adds one feature to the same basic document. The last row is a separate control. Use the PDF properties, comments, attachment panel and the colour values in the content stream to check your answers.

| Variation / Variante | English · B32 | Deutsch · B01 |
| --- | --- | --- |
| Baseline / Grundfassung | PI-0279 | PI-0211 |
| Author only / Nur Autor | PI-0194 | PI-0171 |
| Note only / Nur Notiz | PI-0094 | PI-0350 |
| Embedded file only / Nur Anhang | PI-0433 | PI-0586 |
| Lower contrast only / Nur geringerer Kontrast | PI-0728 | PI-0499 |
| All four / Alle vier | PI-0295 | PI-0266 |
| Glossary control / Glossarkontrolle | PI-0873 (C22) | PI-0764 (C01) |

The two languages each cover stock, workshops, print orders, dispatch and archives. Six variants per topic and language vary page count, text operators, colour operators, encoding and intensity. Each of the 60 groups has 16 combinations. The 40 extra controls mention all three document features in a glossary and contain an empty or whitespace-only author field. All content is fictional.

### Can you still read the line under a black box?

1. Extract the synthetic files `PI-0279.pdf` and `PI-0295.pdf`. Search page 2 of each for “awaiting approval”. Both contain the phrase. Only the second has an attachment.
2. On a copy of `PI-0295.pdf`, draw a black rectangle over the status sentence with a drawing tool. Save as `overlay.pdf`. Reopen it and run the command below. If you can still extract the phrase, the box only hides it from view.
3. Start again from the original `PI-0295.pdf` in the [browser redaction exercise](https://www.dasta-gmbh.de/en/insights/redact-pdf/). On page 2 try 8% left, 64% top, 48% width and 4% height. Check the coverage and both pages before saving. Reopen the image-only PDF, zoom in and check the attachment list. Expect no attachment or extractable text. An empty text result alone cannot show whether every letter is covered.

```sh
python -c "from pypdf import PdfReader; print(PdfReader('overlay.pdf').pages[1].extract_text())"
```

This extra exercise falls outside the four benchmark flags.

### Method and limits

The [design](https://github.com/DASTA-GmbH/pdf-inspection-1000/blob/main/src/dasta_pdf_inspection/design.py) determines expected flags before the [writer](https://github.com/DASTA-GmbH/pdf-inspection-1000/blob/main/src/dasta_pdf_inspection/render.py) serializes the PDFs. The [inspector](https://github.com/DASTA-GmbH/pdf-inspection-1000/blob/main/src/dasta_pdf_inspection/inspect.py) receives the file bytes without labels or filenames. It uses pypdf in strict mode and records the following evidence.

| Flag | Reference rule |
| --- | --- |
| `author` | `/Info` has an `/Author` string containing a non-whitespace character. |
| `note` | A page has a `/Text` annotation with nonblank `/Contents`. |
| `attachment` | The document's embedded file list contains at least one entry. Each exercise attachment is an ASCII text file. |
| `low_contrast` | A nonempty text run has computed contrast below 4.5 against white. |

The templates use `g` or `rg` for text fill and `Tj` or `TJ` for text. For this exercise, interpret gray as three equal sRGB channels. For each channel c in [0,1] use c/12.92 up to 0.04045, otherwise ((c + 0.055)/1.055)^2.4. With the linear values compute L = 0.2126R + 0.7152G + 0.0722B. Compare 1.05/(L + 0.05) with 4.5 before rounding. Only the 12-point status line can cross this exercise threshold. The report gives the minimum ratio across all text. Locations use one-based page numbers.

On these templates all 16 variants in each of 60 groups give identical extracted page text. The status sentence is extractable in every PDF. Checking only page 1 would miss 240 of 480 notes and 240 of 480 low-contrast lines. The reference run agrees with all 4,000 design flags. Each feature has 480 positives and 520 negatives. The experiment measures consistency on constructed examples. It provides no estimate of real-world prevalence or product accuracy.

The colour calculation assumes white paper and a small set of operators. Unknown operators or pages with no measurable text yield `null` for contrast. Other documents may also produce incomplete results or raise exceptions. The tool does not evaluate arbitrary backgrounds, images, XMP, all annotation types, OCR, font substitution, overprinting or accessibility conformance. It neither removes content nor certifies files safe to publish.

### Compare another tool

Give your tool the ZIP members only. Keep the labels and observations out of its input. Write one JSON object per line to `predictions.jsonl` for all 1,000 IDs. Use booleans or `null` for unmeasured features. Here is a single example.

```json
{"id":"PI-0295","observed":{"author":true,"note":true,"attachment":true,"low_contrast":null}}
```

```sh
dasta-pdf-inspection score data predictions.jsonl
```

The scorer rejects missing and duplicate IDs. It counts true and false positives and negatives (`tp`, `fp`, `tn`, `fn`) per feature and separates abstentions by expected class (`unknown_positive`, `unknown_negative`). A case counts towards `exact_matches` only with four correct answers. For a wiring check, score `data/cases.jsonl` against itself. This simply reuses the saved observations. Keep groups together in any data split.

## Deutsch

**Kann ein Textauszug zeigen, welche Fassung eine Redaktion prüfen sollte?** Vergleichen Sie die Lagerberichte `PI-0211.pdf` und `PI-0499.pdf`. Die Statuszeile ist in der zweiten Datei um eine Graustufe heller. Der berechnete Kontrast sinkt von 4,5422 auf 4,4781. Beide Textauszüge enthalten denselben Satz. In `PI-0266.pdf` kommen eine Autorengruppe, eine Notiz und eine Textdatei hinzu. Die [Falltabelle](https://github.com/DASTA-GmbH/pdf-inspection-1000#try-the-matched-cases) enthält Einzelbeispiele und Kontrollen. [Zur Studie](https://www.dasta-gmbh.de/wissen/pdf-studie/).

### Lokal ausführen

Verwenden Sie Python ab 3.10 in einer frischen virtuellen Umgebung im Projektordner. Die Referenzmessung lief mit Python 3.12.11 und pypdf 7.4.2. Nach der Installation benötigt die Übung keinen Dienst und kein Konto.

```sh
python -m pip install . "pypdf==7.4.2"
dasta-pdf-inspection build daten
dasta-pdf-inspection verify daten
python -m unittest discover -s tests -v
```

Der Zielordner muss neu sein. Die Erzeugung schreibt `pdfs.zip`, die Fallliste `cases.jsonl`, die Messwerte `results.json` und eine Anleitung. Alternativ die drei Datendateien aus dem [Datensatz](https://huggingface.co/datasets/Dasta-GmbH/pdf-inspection-1000) nach `daten` laden und direkt mit `verify` prüfen. Der Befehl erzeugt die PDFs im Speicher neu, vergleicht alle Dateibytes und wiederholt die Messung. Für eine entpackte Datei im aktuellen Ordner genügt `dasta-pdf-inspection inspect PI-0266.pdf`.

```python
from zipfile import ZipFile
from dasta_pdf_inspection import inspect_pdf

with ZipFile("daten/pdfs.zip") as archiv:
    for name in ("PI-0211.pdf", "PI-0499.pdf", "PI-0266.pdf"):
        bericht = inspect_pdf(archiv.read(name))
        print(name, bericht["observed"], bericht["min_ratio"])
```

### Was steht unter dem schwarzen Rechteck?

1. Entpacken Sie die fiktiven englischen Berichte `PI-0279.pdf` und `PI-0295.pdf`. Suchen Sie auf Seite 2 jeweils nach „awaiting approval“. Beide enthalten den Ausdruck. Nur der zweite hat einen Anhang.
2. Zeichnen Sie in einer Kopie von `PI-0295.pdf` ein schwarzes Rechteck über den Statussatz. Speichern Sie die Datei als `overlay.pdf` und öffnen Sie sie erneut. Gibt der Befehl unten den Satz noch aus, verdeckt das Rechteck ihn nur optisch.
3. Öffnen Sie das Original `PI-0295.pdf` in der [Übung zum Schwärzen im Browser](https://www.dasta-gmbh.de/wissen/pdf-schwaerzen/). Probieren Sie auf Seite 2 die Werte 8 % von links, 64 % von oben, 48 % Breite und 4 % Höhe aus. Prüfen Sie die Abdeckung und beide Seiten vor dem Speichern. Öffnen Sie die Bildkopie erneut, vergrößern Sie die Stelle und prüfen Sie die Anhangsliste. Erwarten Sie weder Anhang noch auslesbaren Text. Auch bei leerem Textauszug können Buchstaben im Bild sichtbar sein.

```sh
python -c "from pypdf import PdfReader; print(PdfReader('overlay.pdf').pages[1].extract_text())"
```

Diese Zusatzübung gehört nicht zu den vier Messmerkmalen.

### Was die Übung misst

Die 1.000 erfundenen Dokumente decken fünf Themen und zwei Sprachen mit je sechs Varianten ab. Die 60 Gruppen enthalten jeweils alle 16 Kombinationen aus ausgefülltem Autorfeld im Informationsverzeichnis, Textnotiz mit Inhalt, eingebetteter Textdatei und Textkontrast unter 4,5 auf Weiß. Weitere 40 Kontrollen nennen die Begriffe im Glossar und haben ein leeres oder nur mit Leerzeichen gefülltes Autorfeld. Insgesamt sind 100 Dateien ohne positives Merkmal.

Die Vorgaben entstehen vor dem Schreiben der Dateien. Die Messung liest nur die PDF-Bytes. Für den Kontrast wertet sie die Füllfarbe der Texte aus und setzt Grau mit drei gleichen sRGB-Kanälen gleich. Die [Rechenregel](https://github.com/DASTA-GmbH/pdf-inspection-1000#method-and-limits) vergleicht den Quotienten vor dem Runden mit der Übungsgrenze. Nur die Statuszeile in 12 Punkt kann darunter liegen. Seitenzahlen beginnen bei 1. Bei unbekannten Operatoren oder Seiten ohne messbaren Text bleibt der Kontrast offen (`null`).

In allen 60 Gruppen lieferte die Textextraktion innerhalb der Gruppe für sämtliche Varianten denselben Seitentext. Die Statuszeile ließ sich in allen 1.000 Dateien auslesen. Je 240 von 480 Notizen und kontrastarmen Zeilen standen nur auf Seite 2. Die eigene Prüfung bestätigte alle 4.000 Sollwerte, pro Merkmal 480 positive und 520 negative Fälle. Erzeugung und Prüfung stammen von DASTA GmbH. Der Abgleich dieser Vorlagen lässt keine Rückschlüsse auf die Häufigkeit in echten Dokumenten oder die Güte eines Produkts zu.

Nutzen Sie das Werkzeug für die vertrauten Übungsdateien. Bei anderen Dokumenten können Messwerte fehlen oder Fehler auftreten. Bilder, beliebige Hintergründe, XMP, weitere Anmerkungstypen, OCR und die tatsächliche Bildschirmdarstellung bleiben außerhalb der Prüfung. Sie entfernt keine Inhalte und bestätigt weder Sicherheit noch Barrierefreiheit.

### Andere Programme vergleichen

Geben Sie dem Programm nur die PDF-Dateien. Schreiben Sie je Fall eine Zeile wie im [JSON-Beispiel](https://github.com/DASTA-GmbH/pdf-inspection-1000#compare-another-tool) und rufen Sie `dasta-pdf-inspection score daten predictions.jsonl` auf. Für jedes Merkmal steht `true` für einen Fund, `false` für keinen Fund und `null` für eine offene Prüfung. Fehlende oder doppelte Kennungen führen zu einem Fehler. Die Auswertung zählt richtige und falsche Befunde sowie offene Prüfungen getrennt nach Sollwert. Nur vier richtige Antworten ergeben einen vollständig passenden Fall. Beim Aufteilen des Datensatzes sollten die Gruppen zusammenbleiben.

## Licence · Lizenz

© 2026 DASTA GmbH. Source code / Quellcode [Apache-2.0](https://github.com/DASTA-GmbH/pdf-inspection-1000/blob/main/LICENSE). Generated PDFs, case manifest and results / erzeugte PDFs, Fallliste und Ergebnisse [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit / Quellenangabe „DASTA GmbH, [PDF Inspection 1000, v0.1.0](https://huggingface.co/datasets/Dasta-GmbH/pdf-inspection-1000), 2026“. Indicate changes / Änderungen kennzeichnen.
