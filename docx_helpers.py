# -*- coding: utf-8 -*-
"""
Docx Helpers with Native Microsoft Word OMML Equation Support,
Automatic LaTeX-to-Unicode Math Typography Cleaning,
and Professional Academic RTL Formatting
"""

import os
import re
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

import latex2mathml.converter
import mathml2omml

def clean_xml_string(s):
    if not isinstance(s, str):
        return str(s) if s is not None else ""
    return re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', s)

def clean_math_text(s):
    """
    Converts raw inline LaTeX syntax into clean, professional Unicode mathematical typography
    suitable for smooth, unscrambled bidirectional rendering in Arabic academic text.
    """
    if not isinstance(s, str):
        return str(s) if s is not None else ""
    
    # Specific math replacements
    replacements = [
        # Units and Dimensions
        (r'(\Omega/\text{km})', '(Ω/km)'),
        (r'(\text{H/km})', '(H/km)'),
        (r'(\text{S/km})', '(S/km)'),
        (r'(\text{F/km})', '(F/km)'),
        (r'(\text{m/s})', '(m/s)'),
        (r'(\text{rad/s})', '(rad/s)'),
        (r'[\Omega]', 'Ω'),
        (r'\Omega', 'Ω'),
        (r'\text{km}', 'km'),
        (r'\text{H}', 'H'),
        (r'\text{S}', 'S'),
        (r'\text{F}', 'F'),
        (r'\text{m}', 'm'),
        (r'\text{s}', 's'),
        (r'\text{kg}', 'kg'),
        (r'\text{A}', 'A'),
        
        # Operators and Relations
        (r'^\circ', '°'),
        (r'\circ', '°'),
        (r'\approx', '≈'),
        (r'\le', '≤'),
        (r'\ge', '≥'),
        (r'\ll', '<<'),
        (r'\gg', '>>'),
        (r'\in', '∈'),
        (r'\times', '×'),
        (r'\cdot', '·'),
        (r'\pm', '±'),
        (r'\ne', '≠'),
        (r'\to', '→'),
        (r'\sqrt{3}', '√3'),
        (r'\sqrt', '√'),
        (r'\frac{1}{2}', '0.5'),
        (r'\frac{1}{3}', '1/3'),
        (r'\frac{2\pi}{3}', '2π/3'),
        (r'\frac{\partial v^*}{\partial \xi}', '∂v*/∂ξ'),
        (r'\frac{\partial i^*}{\partial \tau}', '∂i*/∂τ'),
        (r'\frac{\partial v}{\partial x}', '∂v/∂x'),
        (r'\frac{\partial i}{\partial t}', '∂i/∂t'),
        (r'\frac{\partial^2 v}{\partial x^2}', '∂²v/∂x²'),
        (r'\partial', '∂'),
        
        # Greek Letters and Dimensionless Numbers
        (r'\xi_f^+', 'ξ_f⁺'),
        (r'\xi_f^-', 'ξ_f⁻'),
        (r'\xi_f', 'ξ_f'),
        (r'\xi', 'ξ'),
        (r'\rho_f', 'ρ_f'),
        (r'\rho', 'ρ'),
        (r'\tau', 'τ'),
        (r'\omega^*', 'ω*'),
        (r'\omega_0', 'ω_0'),
        (r'\omega', 'ω'),
        (r'\alpha^*', 'α*'),
        (r'\alpha', 'α'),
        (r'\beta^*', 'β*'),
        (r'\beta', 'β'),
        (r'\gamma', 'γ'),
        (r'\Gamma_R', 'Γ_R'),
        (r'\Gamma', 'Γ'),
        (r'\theta_{inc}', 'θ_inc'),
        (r'\theta', 'θ'),
        (r'\Delta \kappa', 'Δκ'),
        (r'\Delta', 'Δ'),
        (r'\lambda_{tel}', 'λ_tel'),
        (r'\lambda_{bc}', 'λ_bc'),
        (r'\lambda_{HIF}', 'λ_HIF'),
        (r'\lambda_{reg}', 'λ_reg'),
        (r'\lambda^*', 'λ*'),
        (r'\lambda', 'λ'),
        (r'\mu_r', 'μ_r'),
        (r'\varepsilon_r', 'ε_r'),
        (r'\sigma', 'σ'),
        (r'\phi', 'φ'),
        (r'\Theta', 'Θ'),
        (r'\Pi_1', 'Π_1'),
        (r'\Pi_2', 'Π_2'),
        (r'\Pi_3', 'Π_3'),
        (r'\Pi_4', 'Π_4'),
        (r'\Pi_5', 'Π_5'),
        (r'\Pi', 'Π'),
        
        # Script and Functional Spaces
        (r'\mathcal{L}_{tel}', 'L_tel'),
        (r'\mathcal{L}_{bc}', 'L_bc'),
        (r'\mathcal{L}_{HIF}', 'L_HIF'),
        (r'\mathcal{L}_{data}', 'L_data'),
        (r'\mathcal{L}_{total}', 'L_total'),
        (r'\mathcal{L}', 'L'),
        (r'\mathcal{S}^*', 'S*'),
        (r'\mathcal{S}_{dim}', 'S_dim'),
        (r'\mathcal{F}^{-1}', 'F⁻¹'),
        (r'\mathcal{F}', 'F'),
        (r'\mathcal{G}', 'G'),
        (r'\mathcal{K}', 'K'),
        (r'\mathcal{A}', 'A'),
        (r'\mathcal{U}', 'U'),
        (r'\mathbb{R}^{12}', 'R¹²'),
        (r'\mathbb{R}^n', 'Rⁿ'),
        (r'\mathbb{R}', 'R'),
        (r'\hat{y}_{class}', 'ŷ_class'),
        (r'\hat{x}_f', 'x̂_f'),
        (r'\hat{\xi}_f', 'ξ̂_f'),
        (r'\hat{\rho}_f', 'ρ̂_f'),
        (r'\hat{y}_{PINO}', 'ŷ_PINO'),
        (r'\Delta \hat{y}_t', 'Δŷ_t'),
        
        # Power System Variables
        (r'v^*(\xi, \tau)', 'v*(ξ, τ)'),
        (r'i^*(\xi, \tau)', 'i*(ξ, τ)'),
        (r'v^*(\xi_f, \tau)', 'v*(ξ_f, τ)'),
        (r'i_f^*(\tau)', 'i_f*(τ)'),
        (r'v_{wave}', 'v_wave'),
        (r'Z_{app}', 'Z_app'),
        (r'Z_{line}', 'Z_line'),
        (r'Z_{set,1}', 'Z_set,1'),
        (r'Z_c', 'Z_c'),
        (r'Z_L', 'Z_L'),
        (r'Z_1', 'Z_1'),
        (r'Z_2', 'Z_2'),
        (r'Z_0', 'Z_0'),
        (r'V_A', 'V_A'),
        (r'V_B', 'V_B'),
        (r'V_C', 'V_C'),
        (r'I_A', 'I_A'),
        (r'I_B', 'I_B'),
        (r'I_C', 'I_C'),
        (r'I_{A0}', 'I_A0'),
        (r'I_{A1}', 'I_A1'),
        (r'I_{A2}', 'I_A2'),
        (r'I_f', 'I_f'),
        (r'I_0', 'I_0'),
        (r'E_A', 'E_A'),
        (r'k_0', 'k_0'),
        (r'R_f', 'R_f'),
        (r'N_{col}', 'N_col'),
        (r'K_t', 'K_t'),
        (r'g_{arc}', 'g_arc'),
        (r'P_0', 'P_0'),
        (r'u_{arc}', 'u_arc'),
        (r'i_{arc}', 'i_arc'),
        (r'v^*', 'v*'),
        (r'i^*', 'i*'),
        (r'V_{base}', 'V_base'),
        (r'I_{base}', 'I_base'),
        (r'L_{dist}', 'L_dist'),
        (r'C_{dist}', 'C_dist'),
        (r'W_l', 'W_l'),
        (r'b_l', 'b_l'),
        (r'k_{max}', 'k_max'),
        (r'd_v', 'd_v'),
        (r'h_L', 'h_L'),
        (r'W_c', 'W_c'),
        (r'b_c', 'b_c'),
        (r'W_r', 'W_r'),
        (r'b_r', 'b_r'),
    ]
    
    for old, new in replacements:
        s = s.replace(old, new)
        
    # Strip any stray dollar signs
    s = s.replace('$', '')
    
    # Strip double backslashes
    s = s.replace('\\', '')
    
    return clean_xml_string(s)

def set_cell_rtl_and_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('w:top', top), ('w:bottom', bottom), ('w:left', left), ('w:right', right)]:
        node = OxmlElement(m)
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def set_cell_background(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shd)

def set_table_borders(table, color="B0C4DE", sz="6", val="single"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(f'''
        <w:tblBorders {nsdecls("w")}>
            <w:top w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>
            <w:bottom w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>
            <w:insideH w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>
            <w:insideV w:val="none"/>
            <w:left w:val="none"/>
            <w:right w:val="none"/>
        </w:tblBorders>
    ''')
    tblPr.append(borders)

def set_p_rtl(p, align=WD_ALIGN_PARAGRAPH.RIGHT):
    p.alignment = align
    pPr = p._p.get_or_add_pPr()
    bidi = OxmlElement('w:bidi')
    bidi.set(qn('w:val'), '1')
    pPr.append(bidi)

def set_run_rtl(r, font_name='Arial'):
    rPr = r._r.get_or_add_rPr()
    rtl = OxmlElement('w:rtl')
    rtl.set(qn('w:val'), '1')
    rPr.append(rtl)
    
    rFonts = OxmlElement('w:rFonts')
    rFonts.set(qn('w:ascii'), font_name)
    rFonts.set(qn('w:hAnsi'), font_name)
    rFonts.set(qn('w:cs'), font_name)
    rPr.append(rFonts)

def add_academic_heading(doc, text, level=1, rtl=True):
    h = doc.add_heading(level=level)
    if rtl:
        set_p_rtl(h, WD_ALIGN_PARAGRAPH.RIGHT if level > 1 else WD_ALIGN_PARAGRAPH.CENTER)
    else:
        h.alignment = WD_ALIGN_PARAGRAPH.LEFT if level > 1 else WD_ALIGN_PARAGRAPH.CENTER
    clean_t = clean_math_text(text)
    run = h.add_run(clean_t)
    run.font.name = 'Arial'
    run.bold = True
    if rtl:
        set_run_rtl(run, font_name='Arial')
    if level == 1:
        run.font.size = Pt(20)
        run.font.color.rgb = RGBColor(0x1D, 0x35, 0x57) # Deep Navy
        h.paragraph_format.space_before = Pt(24)
        h.paragraph_format.space_after = Pt(14)
    elif level == 2:
        run.font.size = Pt(15)
        run.font.color.rgb = RGBColor(0x2B, 0x5C, 0x8F) # Slate Blue
        h.paragraph_format.space_before = Pt(16)
        h.paragraph_format.space_after = Pt(8)
    elif level == 3:
        run.font.size = Pt(13)
        run.font.color.rgb = RGBColor(0x28, 0x72, 0x71) # Teal
        h.paragraph_format.space_before = Pt(12)
        h.paragraph_format.space_after = Pt(6)
    return h

def add_body_p(doc, text, bold_prefix="", italic=False, rtl=True):
    p = doc.add_paragraph()
    if rtl:
        set_p_rtl(p, WD_ALIGN_PARAGRAPH.JUSTIFY)
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.35
    p.paragraph_format.space_after = Pt(6)
    
    if bold_prefix:
        r_pre = p.add_run(clean_math_text(bold_prefix))
        r_pre.font.name = 'Arial'
        r_pre.font.size = Pt(11.5)
        r_pre.bold = True
        r_pre.font.color.rgb = RGBColor(0x1D, 0x35, 0x57)
        if rtl:
            set_run_rtl(r_pre, font_name='Arial')
        
    r = p.add_run(clean_math_text(text))
    r.font.name = 'Arial' if rtl else 'Times New Roman'
    r.font.size = Pt(11.5)
    r.italic = italic
    r.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
    if rtl:
        set_run_rtl(r, font_name='Arial')
    return p

def add_display_equation(doc, latex_str, eq_num=''):
    """
    Inserts a genuine native Microsoft Word OMML equation.
    Formatted cleanly in the center with an optional equation number.
    """
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(8)
    
    # Strip any accidental bracketed units inside LaTeX math
    clean_latex = latex_str.replace(r'[\Omega]', '').replace(r'\quad [\Omega]', '').strip()
    
    try:
        mathml = latex2mathml.converter.convert(clean_latex)
        omml = mathml2omml.convert(mathml)
        if 'xmlns:m' not in omml:
            omml = omml.replace('<m:oMath', '<m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"', 1)
        
        omml_elem = parse_xml(omml)
        p._p.append(omml_elem)
    except Exception as e:
        r_eq = p.add_run(clean_latex)
        r_eq.font.name = 'Cambria Math'
        r_eq.font.size = Pt(12)
        r_eq.italic = True
        
    if eq_num:
        r_num = p.add_run(f"    ({eq_num})")
        r_num.font.name = 'Arial'
        r_num.font.size = Pt(10.5)
        r_num.bold = True
        r_num.font.color.rgb = RGBColor(0x1D, 0x35, 0x57)
        
    return p

def add_callout_box(doc, title, content_list):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.columns[0].width = Inches(6.5)
    
    cell = table.cell(0, 0)
    set_cell_background(cell, "F0F4F8")
    set_cell_rtl_and_margins(cell, top=140, bottom=140, left=180, right=180)
    
    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(f'''
        <w:tcBorders {nsdecls("w")}>
            <w:top w:val="none"/>
            <w:left w:val="none"/>
            <w:bottom w:val="none"/>
            <w:right w:val="single" w:sz="24" w:space="0" w:color="1D3557"/>
        </w:tcBorders>
    ''')
    tcPr.append(borders)
    
    p = cell.paragraphs[0]
    set_p_rtl(p, WD_ALIGN_PARAGRAPH.RIGHT)
    r_title = p.add_run(clean_math_text(title) + "\n")
    r_title.bold = True
    r_title.font.name = 'Arial'
    r_title.font.size = Pt(12)
    r_title.font.color.rgb = RGBColor(0x1D, 0x35, 0x57)
    set_run_rtl(r_title, font_name='Arial')
    
    for item in content_list:
        p2 = cell.add_paragraph()
        set_p_rtl(p2, WD_ALIGN_PARAGRAPH.JUSTIFY)
        p2.paragraph_format.line_spacing = 1.25
        p2.paragraph_format.space_after = Pt(4)
        r_item = p2.add_run(clean_math_text(item))
        r_item.font.name = 'Arial'
        r_item.font.size = Pt(11)
        r_item.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
        set_run_rtl(r_item, font_name='Arial')
        
    p_after = doc.add_paragraph()
    p_after.paragraph_format.space_after = Pt(6)

def add_styled_table(doc, headers, data, col_widths=None):
    table = doc.add_table(rows=len(data) + 1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table, color="B0C4DE", sz="6")
    
    # Header Row
    hdr_cells = table.rows[0].cells
    for i, h_text in enumerate(headers):
        hdr_cells[i].text = clean_math_text(h_text)
        set_cell_background(hdr_cells[i], "1D3557")
        set_cell_rtl_and_margins(hdr_cells[i], top=120, bottom=120, left=140, right=140)
        p = hdr_cells[i].paragraphs[0]
        set_p_rtl(p, WD_ALIGN_PARAGRAPH.CENTER)
        for r in p.runs:
            r.font.name = 'Arial'
            r.font.size = Pt(10.5)
            r.bold = True
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            set_run_rtl(r, font_name='Arial')
            
    # Data Rows
    for row_idx, row_data in enumerate(data):
        row_cells = table.rows[row_idx + 1].cells
        bg_col = "F8FAFC" if row_idx % 2 == 1 else "FFFFFF"
        for col_idx, cell_value in enumerate(row_data):
            row_cells[col_idx].text = clean_math_text(str(cell_value))
            set_cell_background(row_cells[col_idx], bg_col)
            set_cell_rtl_and_margins(row_cells[col_idx], top=80, bottom=80, left=100, right=100)
            p = row_cells[col_idx].paragraphs[0]
            set_p_rtl(p, WD_ALIGN_PARAGRAPH.CENTER)
            for r in p.runs:
                r.font.name = 'Arial'
                r.font.size = Pt(10)
                r.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
                set_run_rtl(r, font_name='Arial')
                
    if col_widths:
        for row in table.rows:
            for idx, width in enumerate(col_widths):
                row.cells[idx].width = Inches(width)
                
    p_after = doc.add_paragraph()
    p_after.paragraph_format.space_after = Pt(8)

def add_figure_with_caption(doc, img_path, caption_text, figure_num):
    if os.path.exists(img_path):
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(12)
        p_img.paragraph_format.space_after = Pt(4)
        run_img = p_img.add_run()
        run_img.add_picture(img_path, width=Inches(6.0))
        
        p_cap = doc.add_paragraph()
        set_p_rtl(p_cap, WD_ALIGN_PARAGRAPH.CENTER)
        p_cap.paragraph_format.space_after = Pt(14)
        r_num = p_cap.add_run(f"شكل ({figure_num}): ")
        r_num.bold = True
        r_num.font.name = 'Arial'
        r_num.font.size = Pt(10.5)
        r_num.font.color.rgb = RGBColor(0x1D, 0x35, 0x57)
        set_run_rtl(r_num, font_name='Arial')
        
        r_txt = p_cap.add_run(clean_math_text(caption_text))
        r_txt.font.name = 'Arial'
        r_txt.font.size = Pt(10.5)
        r_txt.italic = True
        r_txt.font.color.rgb = RGBColor(0x44, 0x44, 0x44)
        set_run_rtl(r_txt, font_name='Arial')
        p_cap.paragraph_format.space_after = Pt(14)
        r_num = p_cap.add_run(f"شكل ({figure_num}): ")
        r_num.bold = True
        r_num.font.name = 'Arial'
        r_num.font.size = Pt(10.5)
        r_num.font.color.rgb = RGBColor(0x1D, 0x35, 0x57)
        r_txt = p_cap.add_run(clean_math_text(caption_text))
        r_txt.font.name = 'Arial'
        r_txt.font.size = Pt(10.5)
        r_txt.italic = True
        r_txt.font.color.rgb = RGBColor(0x44, 0x44, 0x44)
