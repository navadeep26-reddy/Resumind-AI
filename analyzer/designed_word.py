"""Editable Word shapes using the same page coordinates as the PDF."""
from io import BytesIO
from docx import Document
from docx.oxml import OxmlElement
from docx.shared import Mm, Pt, RGBColor
from docx.text.paragraph import Paragraph
from lxml import etree
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase.pdfmetrics import stringWidth

V = '{urn:schemas-microsoft-com:vml}'
SCALE = A4[0] / 500


def editable_word(pages):
    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Mm(210), Mm(297)
    serial = 1024
    for index, commands in enumerate(pages):
        anchor = doc.add_paragraph()
        anchor.paragraph_format.page_break_before = bool(index)
        for kind, top, x, *args in commands:
            serial += 1
            pic = OxmlElement('w:pict')
            anchor.add_run()._r.append(pic)
            shape = etree.SubElement(pic, V + ('oval' if kind == 'circle' else 'rect'), nsmap={'v': V[1:-1]})
            shape.set('id', f'_x0000_s{serial}')
            shape.set('stroked', 'f')
            if kind == 'text':
                value, face, size, ink, *alignment = args
                width = min(499-x, stringWidth(value, face, size)*1.07+5)
                if alignment:
                    x, width, align = alignment
                height = size*1.42
                top -= size*.055
                shape.set('filled', 'f')
                box = etree.SubElement(shape, V+'textbox', inset='0,0,0,0')
                box.set('style','mso-fit-shape-to-text:t')
                content = OxmlElement('w:txbxContent')
                box.append(content)
                para = Paragraph(OxmlElement('w:p'), anchor._parent)
                content.append(para._p)
                if alignment:
                    para.alignment = 1 if align == 'center' else 2
                fmt = para.paragraph_format
                fmt.space_before = fmt.space_after = Pt(0)
                fmt.line_spacing = Pt(size*SCALE*1.22)
                run = para.add_run(value)
                run.font.name = 'Times New Roman' if face.startswith('Times') else 'Arial'
                run.font.size = Pt(round(size*SCALE*2)/2)
                run.font.bold = face.endswith('Bold')
                run.font.color.rgb = RGBColor.from_string(ink[1:])
            elif kind == 'rect':
                width, height, fill = args
                shape.set('fillcolor', fill)
            else:
                radius, fill = args
                x -= radius
                width = height = 2*radius
                shape.set('fillcolor', fill)
                shape.set('stroked', 't')
                shape.set('strokecolor', '#801b1b' if radius<5 else '#ffffff')
                shape.set('strokeweight', '0.6pt' if radius<5 else '1.5pt')
            shape.set('style', f'position:absolute;margin-left:{x*SCALE:.2f}pt;'
                      f'margin-top:{top*SCALE:.2f}pt;width:{width*SCALE:.2f}pt;'
                      f'height:{height*SCALE:.2f}pt;z-index:{serial};'
                      'mso-position-horizontal-relative:page;mso-position-vertical-relative:page')
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()
