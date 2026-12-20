# -*- coding: utf-8 -*-
"""
Main assembly script for the complete Master's Thesis on
Zero-Calibration Transferable Physics-Informed Digital Twin for Fault Diagnostics
"""
import os
import sys
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

from docx_helpers import set_p_rtl
from fault_thesis_modules.front_matter import add_front_matter
from fault_thesis_modules.chapter1 import add_chapter_1
from fault_thesis_modules.chapter2 import add_chapter_2
from fault_thesis_modules.chapter3 import add_chapter_3
from fault_thesis_modules.chapter4 import add_chapter_4
from fault_thesis_modules.chapter5 import add_chapter_5
from fault_thesis_modules.chapter6 import add_chapter_6
from fault_thesis_modules.chapter7 import add_chapter_7
from fault_thesis_modules.references import add_references

def build_complete_thesis():
    print("Initializing document...")
    doc = docx.Document()

    # Configure page setup: A4 with 1.0 inch margins
    for section in doc.sections:
        section.page_width = Inches(8.27)
        section.page_height = Inches(11.69)
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

        # Page numbering footer
        footer = section.footer
        p_ft = footer.paragraphs[0]
        set_p_rtl(p_ft, WD_ALIGN_PARAGRAPH.CENTER)
        r1 = p_ft.add_run("- ")
        r1.font.name = 'Arial'
        r1.font.size = Pt(10)
        fldSimple = OxmlElement('w:fldSimple')
        fldSimple.set(qn('w:instr'), 'PAGE')
        p_ft._p.append(fldSimple)
        r2 = p_ft.add_run(" -")
        r2.font.name = 'Arial'
        r2.font.size = Pt(10)

    print("Building Front Matter...")
    add_front_matter(doc)

    print("Building Chapter 1 (Introduction & Motivation)...")
    add_chapter_1(doc)

    print("Building Chapter 2 (Electromagnetic Transients & Fault Dynamics)...")
    add_chapter_2(doc)

    print("Building Chapter 3 (Dimensionless Similitude Theory)...")
    add_chapter_3(doc)

    print("Building Chapter 4 (PINO Fault Engine Architecture)...")
    add_chapter_4(doc)

    print("Building Chapter 5 (EMTP Simulation & Zero-Shot Verification)...")
    add_chapter_5(doc)

    print("Building Chapter 6 (Substation Integration & Techno-Economic Impact)...")
    add_chapter_6(doc)

    print("Building Chapter 7 (Conclusions & Future Work)...")
    add_chapter_7(doc)

    print("Building Academic References (40 IEEE Citations)...")
    add_references(doc)

    output_filename = "Master_Thesis_Physics_Informed_Digital_Twin.docx"
    print(f"Saving primary document: {output_filename} ...")
    doc.save(output_filename)

    # Calculate statistics
    total_paras = len(doc.paragraphs)
    total_tables = len(doc.tables)
    word_count = sum(len(p.text.split()) for p in doc.paragraphs)
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                word_count += sum(len(p.text.split()) for p in cell.paragraphs)

    print("=" * 60)
    print("THESIS DOCUMENT GENERATION COMPLETED SUCCESSFULLY!")
    print(f"Total Paragraphs: {total_paras}")
    print(f"Total Tables: {total_tables}")
    print(f"Total Word Count: {word_count}")
    print(f"Primary Output: {output_filename}")
    print("=" * 60)

if __name__ == "__main__":
    build_complete_thesis()
