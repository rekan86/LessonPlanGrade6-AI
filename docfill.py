import copy, io
from docx import Document
from docx.oxml.ns import qn

DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday"]
COLS = ["objectives", "materials", "sequence", "assessment", "closure"]

def write(cell, items):
    """Replace cell text with (style_paragraph, text) pairs, keeping formatting."""
    for p in list(cell.paragraphs):
        p._p.getparent().remove(p._p)
    for style, text in items:
        p = copy.deepcopy(style)
        run = next(iter(p.findall(qn("w:r"))), None)
        rpr = run.find(qn("w:rPr")) if run is not None else None
        for child in list(p):
            if child.tag != qn("w:pPr"):
                p.remove(child)
        r = p.makeelement(qn("w:r"), {})
        if rpr is not None:
            r.append(copy.deepcopy(rpr))
        t = r.makeelement(qn("w:t"), {})
        t.text = text
        r.append(t)
        p.append(r)
        cell._tc.append(p)

def build(info, days):
    doc = Document("template.docx")
    head, table = doc.tables[0], doc.tables[1]
    sample = table.cell(1, 2).paragraphs
    heading, bullet = copy.deepcopy(sample[0]._p), copy.deepcopy(sample[1]._p)
    obj = table.cell(1, 1).paragraphs
    plain = copy.deepcopy(obj[0]._p)
    obj_bullet = copy.deepcopy(obj[2]._p)
    for (r, c, key) in [(0,1,"topic"), (0,3,"subject"), (0,5,"grade"),
                        (1,1,"teacher"), (1,3,"dates"), (1,5,"week")]:
        cell = head.cell(r, c)
        write(cell, [(copy.deepcopy(cell.paragraphs[0]._p), str(info[key]))])
    for row, day in enumerate(days[:5], start=1):
        for col, key in enumerate(COLS, start=1):
            items = []
            for line in str(day.get(key, "")).split("\n"):
                line = line.strip()
                if not line:
                    continue
                if line.startswith("# "):
                    items.append((heading, line[2:]))
                elif line.startswith("- "):
                    items.append((obj_bullet if col == 1 else bullet, line[2:]))
                else:
                    items.append((plain, line))
            write(table.cell(row, col), items or [(plain, "")])
    out = io.BytesIO()
    doc.save(out)
    out.seek(0)
    return out
