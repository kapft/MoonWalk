# Reading and writing supported document formats.

from PySide6.QtGui import QPdfWriter
from PySide6.QtGui import QTextDocument
import re

def write_doc(kind, path, text):
    if kind == "docx":
        from docx import Document
        d = Document()
        for line in text.splitlines():
            d.add_paragraph(line)
        d.save(path)
    elif kind == "pptx":
        from pptx import Presentation
        prs = Presentation()
        blocks = [b.strip("\n") for b in re.split(r"\n-{3,}\n", text) if b.strip()]
        for block in blocks or [""]:
            lines = block.splitlines()
            slide = prs.slides.add_slide(prs.slide_layouts[1])
            slide.shapes.title.text = lines[0] if lines else ""
            slide.placeholders[1].text_frame.text = "\n".join(lines[1:])
        prs.save(path)
    else:  # pdf
        doc = QTextDocument()
        doc.setPlainText(text)
        writer = QPdfWriter(str(path))
        doc.print_(writer)
