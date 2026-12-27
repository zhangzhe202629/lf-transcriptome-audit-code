# -*- coding: utf-8 -*-
"""Step 07 - build the v6 manuscript DOCX from scratch with python-docx (clean OOXML package).

No part of the WPS-generated v4 package is reused: styles, section properties, tables,
figure images and relationships are all created by python-docx, then the file is
re-saved by Microsoft Word (see word_finalize.ps1) and exported to PDF.
"""
import os, sys, json, copy
from docx import Document
from docx.shared import Pt, Cm, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WB = ROOT
import importlib.util
_spec = importlib.util.spec_from_file_location('manuscript_text_v6', os.path.join(HERE, '07b_manuscript_text.py'))
RT = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(RT)

os.makedirs(os.path.join(ROOT, 'dist'), exist_ok=True)
OUT = os.path.join(ROOT, 'dist', 'LF_transcriptome_audit_v6.docx')
numbers = json.load(open(os.path.join(WB, 'work', 'numbers.json'), encoding='utf-8'))
T = RT.build(numbers)

FIGS = [os.path.join(ROOT, 'work', 'figs', f'Figure{i}.png') for i in range(1, 6)]

TITLE = ("Public ligamentum flavum transcriptomes re-examined: a donor-aware reproducibility audit of age, "
         "diagnosis and sensitivity to donor removal in GSE113212")
AUTHORS = "Zhezhe Zhang, MD\u00b9; Shaoni Wu, MD\u00b9; Haiyang Bao, MD\u00b9; Yuanhao Zhang, MD\u00b9; Haonan Niu, MD\u00b9; Songsen Gao, MD\u00b9"
AFFIL = "\u00b9 Department of Spine Surgery, Affiliated Hospital of Chengde Medical University, Chengde, Hebei, China"
CORRESP = ("Corresponding author: Songsen Gao, MD, Department of Spine Surgery, Affiliated Hospital of Chengde Medical "
           "University, 36 Nanyingzi Street, Shuangqiao District, Chengde 067000, Hebei. Email: gao_songsen@outlook.com")
KEYWORDS = "ligamentum flavum; lumbar spinal stenosis; transcriptome; confounding; reproducibility; audit"

REFS = [
    "1. Ritchie ME, Phipson B, Wu D, et al. limma powers differential expression analyses for RNA-sequencing and microarray studies. Nucleic Acids Res. 2015;43(7):e47.",
    "2. Subramanian A, Tamayo P, Mootha VK, et al. Gene set enrichment analysis: a knowledge-based approach for interpreting genome-wide expression profiles. Proc Natl Acad Sci USA. 2005;102(43):15545-15550.",
    "3. Liberzon A, Birger C, Tamayo P, et al. The Molecular Signatures Database Hallmark gene set collection. Cell Syst. 2015;1(6):417-425.",
    "4. Ham CH, Kim Y, Kwon WK, et al. Single-cell analysis reveals fibroblast heterogeneity and myofibroblast conversion in ligamentum flavum hypertrophy. Spine J. 2025;25(6):1263-1275.",
    "5. Tang Y, Zhuo D, Yu Y, et al. Single-cell RNA sequencing reveals the CRTAC1+ population actively contributes to the pathogenesis of spinal ligament degeneration by SPP1+ macrophage. Aging Cell. 2024;23(12):e14320.",
    "6. Chen Y, Zhang J, Feng X, Ma Q, Sun C. Single-cell RNA-seq uncovers lineage-specific regulatory alterations of fibroblasts and endothelial cells in ligamentum flavum hypertrophy. Front Immunol. 2025;16:1569296.",
    "7. Benjamini Y, Hochberg Y. Controlling the false discovery rate: a practical and powerful approach to multiple testing. J R Stat Soc B. 1995;57(1):289-300.",
    "8. Smyth GK. Linear models and empirical Bayes methods for assessing differential expression in microarray experiments. Stat Appl Genet Mol Biol. 2004;3:Article3.",
    "9. Chen S, Bai Q, Hua Y, Chen D, Jiang X. Genetic anchoring of stromal cellular programs relevant to ligamentum flavum remodeling in lumbar spinal stenosis. Genes (Basel). 2026;17(10):1281. doi:10.3390/genes17101281.",
    "10. Hu L, Sun J, Morse KW, et al. Identification of the tendon/ligament stem cell in mice and humans. Cell. 2026;189(22):7058-7074.e5. doi:10.1016/j.cell.2026.08.018.",
    "11. NCBI Gene Expression Omnibus. Series GSE113212, GSE271018, GSE267819, GSE294458, GSE274589, GSE205215, GSE204798, GSE206560, GSE289693 and GSE289694. Series matrices retrieved 26 December 2026; search repeated 27 December 2026.",
    "12. Yabu A, Suzuki A, Hayashi K, et al. Periostin increased by mechanical stress upregulates interleukin-6 expression in the ligamentum flavum. FASEB J. 2023;37(2):e22726. doi:10.1096/fj.202200917RR.",
    "13. Hayashi K, Suzuki A, Terai H, et al. Fibroblast growth factor 9 is upregulated upon intervertebral mechanical stress-induced ligamentum flavum hypertrophy in a rabbit model. Spine. 2019;44(20):E1172-E1180. doi:10.1097/BRS.0000000000003089.",
    "14. Korotkevich G, Sukhov V, Budin N, Shpak A, Artyomov MN, Sergushichev A. Fast gene set enrichment analysis. bioRxiv. 2021. doi:10.1101/060012.",
    "15. Smedley D, Haider S, Durinck S, et al. The BioMart community portal: an innovative alternative to large, centralized data repositories. Nucleic Acids Res. 2015;43(W1):W589-W598.",
    "16. Dolgalev I. msigdbr: MSigDB gene sets for multiple organisms in a tidy data format. R package version 7.5.1. 2022.",
    "17. Durinck S, Spellman PT, Birney E, Huber W. Mapping identifiers for the integration of genomic datasets with the R/Bioconductor package biomaRt. Nat Protoc. 2009;4(8):1184-1191.",
]

# ---------------- main-text tables: read from the CSVs built by 06b, never hard-coded ----------------
import csv


def _read_table(name):
    p = os.path.join(WB, 'work', 'supp', name)
    if not os.path.exists(p):
        sys.exit(f'missing {p}; run scripts/06b_build_main_tables.py before 07')
    with open(p, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    head, data = rows[0], rows[1:]
    assert data and all(len(r) == len(head) for r in data), f'{name}: ragged table'
    return head, data


def _read_dicts(name):
    p = os.path.join(WB, 'work', 'supp', name)
    with open(p, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def load_main_tables():
    """Load Table 1-3 from work/supp/*.csv and assert them against the archived source records."""
    head1, t1 = _read_table('Table1_main.csv')
    head2, t2 = _read_table('Table2_main.csv')
    head3, t3 = _read_table('Table3_main.csv')

    s1 = {r['GEO_series']: r for r in _read_dicts('S1_search_log.csv')}
    included = [g for g in s1 if s1[g]['Included'] == 'Included']
    assert len(s1) == 10 and len(included) == 9
    assert [r[0] for r in t1] == included, 'Table 1 series list differs from S1 Included'
    assert [r[0] for r in t2] == included, 'Table 2 series list differs from S1 Included'

    s2a = _read_dicts('S2a_GSE113212_samples.csv')
    s2b = _read_dicts('S2b_other_series_samples.csv')
    n2b = {}
    for r in s2b:
        n2b[r['GEO_series']] = n2b.get(r['GEO_series'], 0) + 1
    assert len(s2a) == 8 == int(s1['GSE113212']['GEO_entries'])
    n_ldh = sum('disc herniation' in r['source_name'].lower() for r in s2a)
    n_lss = sum('stenosis' in r['source_name'].lower() for r in s2a)
    assert (n_ldh, n_lss) == (4, 4)
    for r in t1:
        g = r[0]
        if g == 'GSE113212':
            n = len(s2a)
            assert int(s1[g]['GEO_entries']) == n, f'S1 GEO_entries mismatch for {g}'
        elif g in n2b:
            n = n2b[g]
            assert int(s1[g]['GEO_entries']) == n, f'S1 GEO_entries mismatch for {g}'
        else:
            # GSE204798 has no per-sample rows in S2b (metadata archived only as series-level record);
            # its entry count is asserted against S1 only.
            n = int(s1[g]['GEO_entries'])
        assert r[2].startswith(f"{n:,} "), f'Table 1 entry count mismatch for {g}: {r[2]} vs {n}'
    # Table 2 counts quoted in the first two columns must equal the sample records
    t2_by = {r[0]: r for r in t2}
    assert '8 donors: 4 LDH' in t2_by['GSE113212'][1]
    assert '3 ossified and 3 non-ossified' in t2_by['GSE206560'][1]
    assert t2_by['GSE289694'][2].startswith('57 RNA-seq libraries: 24 human LF')
    # Table 3 numbers must equal the frozen numbers.json / probe universe
    t3_txt = '\n'.join(' | '.join(r) for r in t3)
    assert numbers["N_UNIV"] in t3_txt and numbers["N_DEG"] in t3_txt
    n_probe = len(open(os.path.join(WB, 'data', 'GSE113212_probe_ids.txt')).read().split())
    assert f"{n_probe:,} probes" in t3_txt
    assert '35 unordered 4-vs-4 partitions' in t3_txt
    return (head1, t1), (head2, t2), (head3, t3)


(T1_HEAD, T1_DATA), (T2_HEAD, T2_DATA), (T3_HEAD, T3_DATA) = load_main_tables()
T3_CAP = T['t3_caption']; T3_FOOT = T['t3_foot']
T1_CAP = T['t1_caption']; T1_FOOT = T['t1_foot']
T2_CAP = T['t2_caption']; T2_FOOT = T['t2_foot']
FONT = 'Times New Roman'


def set_run_font(run, size=None, bold=None, italic=None, color=None):
    run.font.name = FONT
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn('w:rFonts'))
    if rfonts is None:
        rfonts = OxmlElement('w:rFonts'); rpr.append(rfonts)
    for a in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'):
        rfonts.set(qn(a), FONT)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = RGBColor(*color)


def style_font(style, size, bold=False, italic=False):
    style.font.name = FONT
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.italic = italic
    style.font.color.rgb = RGBColor(0, 0, 0)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn('w:rFonts'))
    if rfonts is None:
        rfonts = OxmlElement('w:rFonts'); rpr.append(rfonts)
    for a in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'):
        rfonts.set(qn(a), FONT)
    # drop theme font attributes that would override explicit fonts
    for a in ('w:asciiTheme', 'w:hAnsiTheme', 'w:eastAsiaTheme', 'w:cstheme'):
        if rfonts.get(qn(a)) is not None:
            del rfonts.attrib[qn(a)]


def para(doc, text='', size=11, bold=False, italic=False, align=None, space_before=0, space_after=6,
         line=1.25, style=None, indent_first=None, keep_with_next=False):
    p = doc.add_paragraph(style=style) if style else doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(space_before); pf.space_after = Pt(space_after)
    pf.line_spacing = line
    if align == 'center':
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == 'justify':
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if indent_first is not None:
        pf.first_line_indent = Cm(indent_first)
    if keep_with_next:
        pf.keep_with_next = True
    if text:
        r = p.add_run(text); set_run_font(r, size, bold, italic)
    return p


def add_field(paragraph, instr, size=9):
    r = paragraph.add_run(); set_run_font(r, size)
    fld = OxmlElement('w:fldChar'); fld.set(qn('w:fldCharType'), 'begin'); r._r.append(fld)
    r2 = paragraph.add_run(); set_run_font(r2, size)
    it = OxmlElement('w:instrText'); it.set(qn('xml:space'), 'preserve'); it.text = instr; r2._r.append(it)
    r3 = paragraph.add_run(); set_run_font(r3, size)
    fld2 = OxmlElement('w:fldChar'); fld2.set(qn('w:fldCharType'), 'separate'); r3._r.append(fld2)
    r4 = paragraph.add_run('1'); set_run_font(r4, size)
    r5 = paragraph.add_run(); set_run_font(r5, size)
    fld3 = OxmlElement('w:fldChar'); fld3.set(qn('w:fldCharType'), 'end'); r5._r.append(fld3)


def shade(cell, hexfill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd'); shd.set(qn('w:val'), 'clear'); shd.set(qn('w:color'), 'auto'); shd.set(qn('w:fill'), hexfill)
    tcPr.append(shd)


def add_table(doc, head, data, widths_cm, font_size=8.0):
    tbl = doc.add_table(rows=1 + len(data), cols=len(head))
    tbl.style = 'Table Grid'
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tblPr = tbl._tbl.tblPr
    layout = OxmlElement('w:tblLayout'); layout.set(qn('w:type'), 'fixed'); tblPr.append(layout)
    for ri, rowvals in enumerate([head] + data):
        row = tbl.rows[ri]
        trPr = row._tr.get_or_add_trPr()
        cs = OxmlElement('w:cantSplit'); trPr.append(cs)
        if ri == 0:
            th = OxmlElement('w:tblHeader'); trPr.append(th)
        for ci, val in enumerate(rowvals):
            cell = row.cells[ci]
            cell.width = Cm(widths_cm[ci])
            p = cell.paragraphs[0]
            pf = p.paragraph_format
            pf.space_before = Pt(1.5); pf.space_after = Pt(1.5); pf.line_spacing = 1.0
            r = p.add_run(val)
            set_run_font(r, font_size, bold=(ri == 0))
            if ri == 0:
                shade(cell, 'D9E2F3')
    # also set gridCol widths
    grid = tbl._tbl.find(qn('w:tblGrid'))
    for gc, w in zip(grid.findall(qn('w:gridCol')), widths_cm):
        gc.set(qn('w:w'), str(int(w * 567)))
    return tbl


def build():
    doc = Document()
    # page setup A4, 2.0 cm margins
    sec = doc.sections[0]
    sec.page_width = Cm(21.0); sec.page_height = Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.0)
    sec.top_margin = Cm(2.0); sec.bottom_margin = Cm(2.0)
    # continuous line numbering for review
    sectPr = sec._sectPr
    ln = OxmlElement('w:lnNumType'); ln.set(qn('w:countBy'), '1'); ln.set(qn('w:restart'), 'continuous')
    ln.set(qn('w:distance'), '360')
    cols = sectPr.find(qn('w:cols'))
    if cols is not None:
        cols.addprevious(ln)
    else:
        sectPr.append(ln)

    st = doc.styles
    style_font(st['Normal'], 10.5)
    st['Normal'].paragraph_format.line_spacing = 1.25
    st['Normal'].paragraph_format.space_after = Pt(6)
    for nm, sz in (('Heading 1', 13), ('Heading 2', 11.5), ('Heading 3', 10.5)):
        style_font(st[nm], sz, bold=True)

    # footer page numbers
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run('Page '); set_run_font(r, 8.5)
    add_field(fp, 'PAGE', 8.5)
    r = fp.add_run(' of '); set_run_font(r, 8.5)
    add_field(fp, 'NUMPAGES', 8.5)

    # ---- title block ----
    para(doc, TITLE, size=15, bold=True, align='center', space_after=8, line=1.15)
    para(doc, AUTHORS, size=10.5, align='center', space_after=2)
    para(doc, AFFIL, size=9.5, italic=True, align='center', space_after=2)
    para(doc, CORRESP, size=9, align='center', space_after=10)

    # ---- abstract ----
    h = doc.add_paragraph(); h.paragraph_format.space_before = Pt(8); h.paragraph_format.space_after = Pt(3)
    r = h.add_run('Abstract'); set_run_font(r, 12, bold=True)
    for key in ('abstract_bg', 'abstract_methods', 'abstract_results', 'abstract_concl'):
        txt = T[key]
        head, body = txt.split(':', 1)
        p = para(doc, '', size=10.5, align='justify', space_after=4)
        r1 = p.add_run(head + ':'); set_run_font(r1, 10.5, bold=True)
        r2 = p.add_run(body); set_run_font(r2, 10.5)
    p = para(doc, '', size=10.5, space_before=2)
    r1 = p.add_run('Keywords: '); set_run_font(r1, 10.5, bold=True)
    r2 = p.add_run(KEYWORDS); set_run_font(r2, 10.5)

    # ---- key points ----
    h = doc.add_paragraph(); h.paragraph_format.space_before = Pt(8); h.paragraph_format.space_after = Pt(3)
    h.paragraph_format.keep_with_next = True
    r = h.add_run('Key points'); set_run_font(r, 12, bold=True)
    for kp in T['keypoints']:
        p = para(doc, '', size=10.5, align='justify', space_after=3)
        p.paragraph_format.left_indent = Cm(0.6)
        p.paragraph_format.first_line_indent = Cm(-0.4)
        r1 = p.add_run('\u2022  '); set_run_font(r1, 10.5, bold=True)
        r2 = p.add_run(kp); set_run_font(r2, 10.5)

    def h1(text):
        p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(12); p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text); set_run_font(r, 12.5, bold=True)

    def h2(text):
        p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text); set_run_font(r, 11, bold=True)

    def body(text):
        para(doc, text, size=10.5, align='justify', space_after=6)

    def figure(path, caption):
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(); run.add_picture(path, width=Cm(16.2))
        c = para(doc, '', size=9.5, align='justify', space_after=10)
        head, rest = caption.split('.', 1)
        r1 = c.add_run(head + '.'); set_run_font(r1, 9.5, bold=True)
        r2 = c.add_run(rest); set_run_font(r2, 9.5)

    def caption(text, bold_prefix):
        c = para(doc, '', size=9.5, align='justify', space_after=3, keep_with_next=True)
        rest = text[len(bold_prefix):]
        r1 = c.add_run(bold_prefix); set_run_font(r1, 9.5, bold=True)
        r2 = c.add_run(rest); set_run_font(r2, 9.5)
        return c

    # ---- 1. Introduction ----
    h1('1. Introduction')
    for p in T['intro']:
        body(p)

    # ---- 2. Methods ----
    h1('2. Data and methods')
    h2('2.1 Dataset identification and inventory'); body(T['m21'])
    h2('2.2 GSE113212 design'); body(T['m22'])
    h2('2.3 Re-analysis pipeline'); body(T['m231']); body(T['m232']); body(T['m233'])
    h2('2.4 Donor-level sensitivity'); body(T['m24'])
    h2('2.5 Rabbit mechanical-load data'); body(T['m25'])
    h2('2.6 GSE274589 quality audit'); body(T['m26'])
    h2('2.7 Code and data'); body(T['m27'])
    h2('2.8 Six-step audit sequence')
    body(T['m28'])
    caption(T3_CAP, 'Table 3.')
    add_table(doc, T3_HEAD, T3_DATA, [1.9, 3.3, 5.6, 6.2], font_size=7.6)
    para(doc, T3_FOOT, size=8.5, align='justify', space_before=3, space_after=8)

    # ---- 3. Results ----
    h1('3. Results')
    h2('3.1 What the public LF datasets contain'); body(T['r31'])
    caption(T1_CAP, 'Table 1.')
    add_table(doc, T1_HEAD, T1_DATA, [1.75, 3.4, 1.55, 2.6, 2.75, 4.95], font_size=7.6)
    para(doc, T1_FOOT, size=8.5, align='justify', space_before=3, space_after=8)
    caption(T2_CAP, 'Table 2.')
    add_table(doc, T2_HEAD, T2_DATA, [1.75, 3.3, 3.45, 2.65, 2.3, 3.55], font_size=7.6)
    para(doc, T2_FOOT, size=8.5, align='justify', space_before=3, space_after=8)
    figure(FIGS[0], T['fig1_caption'])
    h2('3.2 GSE113212: age and diagnosis are the same contrast'); body(T['r32'])
    figure(FIGS[1], T['fig2_caption'])
    h2('3.3 What the contrast yields'); body(T['r33'])
    figure(FIGS[2], T['fig3_caption'])
    figure(FIGS[3], T['fig4_caption'])
    h2('3.4 The result is sensitive to donor removal and group composition'); body(T['r34a']); body(T['r34b'])
    h2('3.5 Age and diagnosis remain inseparable'); body(T['r35'])
    h2('3.6 The rabbit mechanical-load model'); body(T['r36a']); body(T['r36b'])
    figure(FIGS[4], T['fig5_caption'])
    h2('3.7 GSE274589: a QC-limited in vitro experiment'); body(T['r37'])
    h2('3.8 Relation to current experimental and genetic studies'); body(T['r38'])
    h2('3.9 Documentation conflicts in the public records'); body(T['r39'])

    # ---- 4. Discussion ----
    h1('4. Discussion')
    for k in ('d1', 'd2', 'd3', 'd4', 'd5'):
        body(T[k])

    # ---- 5. Limitations ----
    h1('5. Limitations'); body(T['lim'])
    # ---- 6. Conclusion ----
    h1('6. Conclusion'); body(T['concl'])

    # ---- Declarations ----
    h1('Declarations')
    for d in T['decl']:
        if ':' in d:
            head, rest = d.split(':', 1)
            p = para(doc, '', size=10, align='justify', space_after=4)
            r1 = p.add_run(head + ':'); set_run_font(r1, 10, bold=True)
            r2 = p.add_run(rest); set_run_font(r2, 10)
        else:
            para(doc, d, size=10, align='justify', space_after=4)

    # ---- References ----
    h1('References')
    for ref in REFS:
        p = para(doc, ref, size=9.5, align='justify', space_after=3)
        p.paragraph_format.left_indent = Cm(0.55)
        p.paragraph_format.first_line_indent = Cm(-0.55)

    doc.core_properties.title = TITLE
    doc.core_properties.author = 'Zhezhe Zhang; Shaoni Wu; Haiyang Bao; Yuanhao Zhang; Haonan Niu; Songsen Gao'
    doc.core_properties.subject = 'Ligamentum flavum transcriptome audit'
    doc.core_properties.keywords = KEYWORDS
    doc.core_properties.comments = ''
    doc.save(OUT)
    print('saved', OUT)


if __name__ == '__main__':
    build()