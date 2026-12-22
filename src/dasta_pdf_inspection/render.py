"""Small deterministic PDF 1.7 writer for a closed set of synthetic templates."""

from .design import Case, TOPICS


def _literal(text):
    return "(" + text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") + ")"


def _utf16(text):
    return "<FEFF" + text.encode("utf-16-be").hex() + ">"


def _stream(body, attrs=""):
    return (f"<< /Length {len(body)} {attrs} >>\nstream\n".encode()
            + body + b"\nendstream")


def _contents(case, number):
    de = case.language == "de"
    title, item, unit, action, follow, _ = TOPICS[case.topic][case.language]
    ink = "0.055 0.145 0.235 rg"
    accent = "0.000 0.365 0.365 rg"
    muted = "0.255 0.320 0.400 rg"
    commands = []

    def text(x, y, size, value, color=ink, bold=False):
        font = "B" if bold else "R"
        value = _literal(value)
        show = f"[{value}] TJ" if case.variant in (2, 3, 5) else value + " Tj"
        commands.append(f"q {color} BT /{font} {size} Tf {x} {y} Td {show} ET Q")

    def divider(y):
        commands.append(f"q 0.75 0.82 0.85 RG 0.8 w 54 {y} m 541 {y} l S Q")

    text(54, 779, 11, "PDF    /    LAB     +     " + case.group, accent, True)
    text(427, 779, 10, "ÜBUNGSDATEN" if de else "SYNTHETIC DATA", muted, True)
    divider(756)
    text(54, 697, 30, title, bold=True)
    text(54, 663, 13, f"{item}    /    " + ("Vorgang " if de else "Record ") + case.group, muted)
    if number == 1:
        text(54, 580, 11, "01     MENGE" if de else "01     QUANTITY", accent, True)
        text(54, 523, 36, f"{case.quantity} {unit}", bold=True)
        divider(492)
        text(54, 449, 11, "02     KONTROLLE" if de else "02     CHECK", accent, True)
        text(54, 408, 15, action)
        if case.pages == 2:
            text(54, 333, 13, "Weiter mit der Übergabe auf Seite 2." if de else
                 "Continue to the handover on page 2.", muted)
    else:
        text(54, 580, 11, "02     ERGEBNIS" if de else "02     CHECK RESULT", accent, True)
        text(54, 535, 17, "Sollmenge bestätigt" if de else "Planned quantity confirmed", bold=True)
        text(54, 494, 14, f"{item}    /    {case.quantity} {unit}")
        divider(455)
    if number == case.pages:
        y = 330 if number == 1 else 405
        text(54, y, 11, "03     ÜBERGABE" if de else "03     HANDOVER", accent, True)
        text(54, y - 41, 15, follow)
        text(54, y - 91, 11, "BEARBEITUNGSSTAND" if de else "STATUS", muted, True)
        gray = f"{case.intensity / 255:.6f}"
        color = gray + " g" if case.color_space == "gray" else f"{gray} {gray} {gray} rg"
        text(54, y - 117, 12, "Freigabe der zweiten Fassung steht aus." if de else
             "The second version is awaiting approval.", color)
        if case.decoy:
            text(54, y - 162, 11, "Glossar    /    Autor, Notiz, Anhang" if de else
                 "Glossary    /    Author, note, attachment", muted)
    divider(99)
    text(54, 65, 10, "Fiktiver Vorgang für die Dokumentprüfung" if de else
         "Fictional record for document review", muted)
    text(485, 65, 10, f"{number}    /    {case.pages}", accent, True)
    content = ("\n".join(commands) + "\n").encode("cp1252")
    if case.variant in (1, 2, 4):
        return _stream(content.hex().encode() + b">", "/Filter /ASCIIHexDecode")
    return _stream(content)


def render_pdf(case: Case) -> bytes:
    """Serialize a case using stable object order and byte offsets."""
    objects = [b"", b""]  # Reserve catalog and page tree until their children exist.

    def add(body):
        objects.append(body.encode("ascii") if isinstance(body, str) else body)
        return f"{len(objects)} 0 R"

    title, *_, review = TOPICS[case.topic][case.language]
    fonts = []
    for name in ("Helvetica", "Helvetica-Bold"):
        fonts.append(add(f"<< /Type /Font /Subtype /Type1 /BaseFont /{name} /Encoding /WinAnsiEncoding >>"))
    author = ""
    if case.author:
        team = "Prüfgruppe " if case.language == "de" else "Review group "
        author = "/Author " + _utf16(team + case.group)
    elif case.decoy:
        author = "/Author (   )" if case.variant % 2 else "/Author ()"
    info = add(f"<< /Title {_utf16(title)} {author} >>")
    names = ""
    if case.attachment:
        filename = f"{case.group}.txt"
        body = f"{case.group} | {case.topic} | {case.quantity}\n".encode("ascii")
        payload = add(_stream(body, "/Type /EmbeddedFile /Subtype /text#2Fplain"))
        spec = add(f"<< /Type /Filespec /F ({filename}) /UF ({filename}) /EF << /F {payload} >> >>")
        tree = add(f"<< /Names [({filename}) {spec}] >>")
        names = f"/Names << /EmbeddedFiles {tree} >>"
    pages = []
    for number in range(1, case.pages + 1):
        content = add(_contents(case, number))
        annots = ""
        if case.note and number == case.pages:
            note = add(f"<< /Type /Annot /Subtype /Text /Name /Comment /Rect [510 378 534 402] "
                       f"/Contents {_utf16(review)} /Open false >>")
            annots = f"/Annots [{note}]"
        pages.append(add(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                         f"/Resources << /Font << /R {fonts[0]} /B {fonts[1]} >> >> "
                         f"/Contents {content} {annots} >>"))
    objects[0] = f"<< /Type /Catalog /Pages 2 0 R /Lang ({case.language}) {names} >>".encode()
    objects[1] = f"<< /Type /Pages /Count {len(pages)} /Kids [{' '.join(pages)}] >>".encode()
    data = bytearray(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for index, obj in enumerate(objects, 1):
        offsets.append(len(data))
        data.extend(f"{index} 0 obj\n".encode() + obj + b"\nendobj\n")
    start = len(data)
    count = len(objects) + 1
    data.extend(f"xref\n0 {count}\n0000000000 65535 f \n".encode())
    for offset in offsets:
        data.extend(f"{offset:010d} 00000 n \n".encode())
    data.extend(f"trailer\n<< /Size {count} /Root 1 0 R /Info {info} >>"
                f"\nstartxref\n{start}\n%%EOF\n".encode())
    return bytes(data)
