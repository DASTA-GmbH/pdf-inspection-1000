"""Define the experimental design before any document is rendered or read."""

from dataclasses import dataclass
from hashlib import sha256
from itertools import product

LABELS = ("author", "note", "attachment", "low_contrast")

# title, primary item, unit, instruction, follow-up, review note
TOPICS = {
    "stock": {
        "de": ("Lagerbericht", "Versandkartons", "Stück",
               "Bestand mit der letzten Zählung abgleichen.",
               "Den bestätigten Wert ins Lagerbuch übernehmen.",
               "Sind die Rücksendungen schon eingerechnet?"),
        "en": ("Stock report", "Shipping boxes", "units",
               "Check the balance against the last count.",
               "Enter the confirmed quantity in the stock ledger.",
               "Does the count include returns?"),
    },
    "workshop": {
        "de": ("Kursplanung", "Freie Plätze", "Plätze",
               "Anmeldungen mit der Raumgröße abgleichen.",
               "Die Warteliste nach der Bestätigung aktualisieren.",
               "Ist der Nebenraum verfügbar?"),
        "en": ("Workshop plan", "Open seats", "seats",
               "Check registrations against room capacity.",
               "Update the waiting list after confirmation.",
               "Is the side room available?"),
    },
    "print": {
        "de": ("Druckauftrag", "Programmhefte", "Exemplare",
               "Seitenfolge am Probeexemplar prüfen.",
               "Die Auflage nach der Freigabe bestätigen.",
               "Ist die letzte Korrektur enthalten?"),
        "en": ("Print order", "Programmes", "copies",
               "Check the page order in the proof copy.",
               "Confirm the print run after approval.",
               "Does this include the latest correction?"),
    },
    "dispatch": {
        "de": ("Versandplan", "Auslieferung", "Pakete",
               "Die Etiketten den Versandgruppen zuordnen.",
               "Die Anzahl bei der Übergabe bestätigen lassen.",
               "Fehlt der Nachtrag für die zweite Tour?"),
        "en": ("Dispatch plan", "Delivery", "parcels",
               "Match the labels to the dispatch groups.",
               "Ask for confirmation of the count at handover.",
               "Is the second route missing its update?"),
    },
    "archive": {
        "de": ("Archivübergabe", "Jahresberichte", "Mappen",
               "Die Mappen nach Berichtsjahr sortieren.",
               "Die Signaturen ins Verzeichnis eintragen.",
               "Wurden die Dubletten bereits aussortiert?"),
        "en": ("Archive transfer", "Annual reports", "folders",
               "Sort the folders by reporting year.",
               "Record the reference numbers in the index.",
               "Have duplicates been removed?"),
    },
}


@dataclass(frozen=True)
class Case:
    group: str
    language: str
    topic: str
    variant: int
    decoy: bool
    author: bool
    note: bool
    attachment: bool
    low_contrast: bool

    @property
    def expected(self):
        return {key: getattr(self, key) for key in LABELS}

    @property
    def pages(self):
        return 1 + self.variant % 2

    @property
    def intensity(self):
        # The two intervals straddle the predefined 4.5 ratio on white.
        values = (119, 132, 142, 163, 177, 211) if self.low_contrast else (
            118, 113, 95, 86, 72, 32
        )
        return values[self.variant]

    @property
    def color_space(self):
        return "gray" if self.variant in (0, 3, 4) else "rgb"

    @property
    def quantity(self):
        return 12 + int(self.group[1:]) * 7 % 43


def cases():
    """Yield stable IDs without encoding the feature mask in the filename."""
    rows = []
    for i, (language, topic) in enumerate(product(("de", "en"), TOPICS)):
        for v in range(6):
            for flags in product((False, True), repeat=4):
                rows.append(Case(f"B{6*i+v+1:02d}", language, topic, v, False, *flags))
        for v in range(4):
            rows.append(Case(f"C{4*i+v+1:02d}", language, topic, v, True,
                             False, False, False, False))

    def order(case):
        mask = "".join(str(int(v)) for v in case.expected.values())
        return sha256((case.group + mask).encode("ascii")).digest()

    for i, case in enumerate(sorted(rows, key=order), 1):
        yield f"PI-{i:04d}", case
