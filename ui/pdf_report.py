"""
ui/pdf_report.py
=================
Offline PDF export of a single analysis result (fpdf2 — pure Python, no
network access, no paid API).

v6 update: the key-fact block (Prediction/Confidence/Threat Score/...) is
now rendered as a genuine bordered table via fpdf2's `Table` API instead of
manual key/value text rows, and the header/footer colours were updated to
match the dashboard's v6 dark-blue palette.

v7 phase 1 update: added a threat-score bar (drawn with fpdf2's own
rectangle primitives — no matplotlib/plotly dependency added just for one
static bar), an Extracted Entities table, and a Threat Intelligence section
mirroring the dashboard's Analyst Report. All three read fields already
present on the `result` dict passed in from app.py's run_analysis() — no
new computation happens in this file.

KNOWN LIMITATION (documented here and in ENGINEERING_REVIEW.md): fpdf2's
built-in core fonts (Helvetica/Times/Courier) only cover Latin-1. This
sandbox/environment has no Devanagari-capable TTF font available to embed,
so the ORIGINAL MESSAGE field degrades gracefully for Nepali Unicode input:
any character outside Latin-1 is replaced with '?' and a note is appended
explaining why. English and Roman Nepali messages (both plain ASCII) are
unaffected and render normally. Every other field in the PDF (labels,
prediction, scores, recommendation) is always plain ASCII/English, so the
report is always fully readable regardless of the input language.

Future work (noted in the thesis limitations section): bundle a Unicode
TTF such as Noto Sans Devanagari with the project and register it via
FPDF.add_font() to remove this limitation entirely.
"""

from datetime import datetime
from fpdf import FPDF
from fpdf.fonts import FontFace

from ui.constants import APP_VERSION as MODEL_VERSION

# RGB triples matching ui/styles.py's light-theme palette (dark blue / red /
# green / orange). The PDF is always rendered in the light/print palette
# regardless of the dashboard's active theme — a printed report in "dark
# mode" colours would waste ink and hurt legibility, so this intentionally
# does not follow ui/theme.py's dark palette.
COLOR_PRIMARY = (18, 58, 102)
COLOR_DANGER = (192, 36, 43)
COLOR_WARNING = (180, 83, 9)
COLOR_SUCCESS = (26, 127, 55)
COLOR_TEXT = (27, 36, 48)
COLOR_MUTED = (139, 148, 158)
COLOR_BORDER = (221, 225, 230)
COLOR_HEADER_BG = (232, 238, 245)
COLOR_TRACK_BG = (225, 228, 232)

_SEVERITY_COLOR_PDF = {
    "Critical": (180, 35, 24),
    "High": COLOR_DANGER,
    "Medium": COLOR_WARNING,
    "Low": COLOR_SUCCESS,
}


def _latin1_safe(text: str) -> str:
    """Best-effort downgrade for fpdf2's core-font Latin-1 limitation."""
    try:
        text.encode("latin-1")
        return text
    except UnicodeEncodeError:
        return text.encode("latin-1", errors="replace").decode("latin-1")


class _ReportPDF(FPDF):
    def header(self):
        self.set_fill_color(*COLOR_PRIMARY)
        self.rect(0, 0, 210, 3, style="F")
        self.ln(6)
        self.set_font("Helvetica", "B", 14)
        self.set_text_color(*COLOR_PRIMARY)
        self.cell(0, 8, "SMS Scam Detection Report", new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "", 9)
        self.set_text_color(*COLOR_MUTED)
        self.cell(0, 5, "AI-Based Multilingual SMS Scam Detection System for Kathmandu",
                  new_x="LMARGIN", new_y="NEXT")
        self.ln(2)
        self.set_draw_color(*COLOR_BORDER)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(5)

    def footer(self):
        self.set_y(-18)
        self.set_draw_color(*COLOR_BORDER)
        self.line(10, self.get_y(), 200, self.get_y())
        self.set_font("Helvetica", "B", 8)
        self.set_text_color(*COLOR_TEXT)
        self.cell(0, 6, "BSc (Hons) Ethical Hacking and Cybersecurity - Final Year Thesis",
                  align="C", new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "", 7.5)
        self.set_text_color(*COLOR_MUTED)
        self.cell(0, 5, f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')} "
                        f"| Model v{MODEL_VERSION} | For academic demonstration only",
                  align="C")

    def section_title(self, text):
        self.set_font("Helvetica", "B", 10.5)
        self.set_text_color(*COLOR_TEXT)
        self.cell(0, 8, text, new_x="LMARGIN", new_y="NEXT")

    def body_text(self, text):
        self.set_font("Helvetica", "", 9.5)
        self.set_text_color(*COLOR_TEXT)
        self.multi_cell(0, 6, _latin1_safe(text), new_x="LMARGIN", new_y="NEXT")

    def threat_score_bar(self, score: int, severity: str):
        """A simple filled/track rectangle pair — the PDF equivalent of the
        dashboard's SVG gauge, without pulling in a charting dependency."""
        score = max(0, min(100, int(score)))
        color = _SEVERITY_COLOR_PDF.get(severity, COLOR_MUTED)
        x, y = self.get_x(), self.get_y()
        bar_width, bar_height = 150, 7

        self.set_fill_color(*COLOR_TRACK_BG)
        self.rect(x, y, bar_width, bar_height, style="F")
        fill_width = bar_width * (score / 100.0)
        if fill_width > 0:
            self.set_fill_color(*color)
            self.rect(x, y, fill_width, bar_height, style="F")
        self.set_draw_color(*COLOR_BORDER)
        self.rect(x, y, bar_width, bar_height, style="D")

        self.set_xy(x + bar_width + 4, y - 1)
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(*color)
        self.cell(30, bar_height + 2, f"{score}/100 {severity.upper()}")
        self.set_xy(x, y + bar_height + 3)


def build_pdf_report(result: dict) -> bytes:
    """
    `result` expected keys:
        message, language, label, scam_type, risk_level, confidence (0-1),
        threat_score (0-100), threat_severity, detection_time_seconds,
        indicators (list[str]), recommendation (str), similar_scam (str|None),
        entities (list[ui.entities.Entity], optional),
        threat_intel (dict from ui.threat_intel.build_threat_intelligence(), optional)
    The last two are optional so this function still works for any older
    caller/result shape that predates the v7 phase 1 Analyst Report fields.
    """
    pdf = _ReportPDF()
    pdf.set_auto_page_break(auto=True, margin=22)
    pdf.add_page()

    is_scam = result["label"] == "Scam"
    verdict_color = COLOR_DANGER if is_scam else COLOR_SUCCESS

    pdf.section_title("Original Message")
    message = result.get("message", "")
    contains_non_latin1 = False
    try:
        message.encode("latin-1")
    except UnicodeEncodeError:
        contains_non_latin1 = True
    pdf.body_text(message)
    if contains_non_latin1:
        pdf.set_font("Helvetica", "I", 8)
        pdf.set_text_color(*COLOR_MUTED)
        pdf.multi_cell(
            0, 5,
            "Note: this message contains Nepali Unicode (Devanagari) "
            "characters that this offline PDF exporter cannot render with "
            "its built-in font, so unsupported characters were replaced "
            "with '?'. The full original text is available in the app and "
            "via the 'Copy Result' button.",
            new_x="LMARGIN", new_y="NEXT",
        )
    pdf.ln(3)

    # ── Verdict — a real bordered table, not manual key/value text rows ─────
    pdf.section_title("Verdict")
    field_rows = [
        ["Field", "Value"],
        ["Prediction", result["label"]],
        ["Confidence", f"{result['confidence']*100:.1f}%"],
        ["Threat Score", f"{result['threat_score']} / 100 ({result['threat_severity']})"],
        ["Risk Level", result["risk_level"]],
        ["Scam Type", result["scam_type"]],
        ["Language", result["language"]],
        ["Detection Time", f"{result['detection_time_seconds']:.2f} seconds"],
    ]
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(*COLOR_TEXT)
    # fpdf2's Table only explicitly sets the fill colour for the shaded
    # alternate rows; the "unshaded" rows in between are drawn with
    # whatever fill colour was last set on the pdf object. Without this
    # explicit reset, the red/orange fill left behind by threat_score_bar()
    # (drawn just above, for Critical/High severity) leaks into this
    # table's alternating row shading. Reset immediately before every
    # table so this can never depend on what was drawn earlier on the page.
    pdf.set_fill_color(*COLOR_HEADER_BG)
    with pdf.table(
        col_widths=(45, 100),
        text_align=("LEFT", "LEFT"),
        borders_layout="ALL",
        cell_fill_color=COLOR_HEADER_BG,
        cell_fill_mode="ROWS",
        headings_style=FontFace(emphasis="BOLD", color=COLOR_TEXT, fill_color=COLOR_HEADER_BG),
    ) as table:
        for r_idx, row_data in enumerate(field_rows):
            row = table.row()
            for c_idx, datum in enumerate(row_data):
                text = _latin1_safe(str(datum))
                row.cell(text)
    pdf.ln(3)

    pdf.section_title("Threat Score")
    pdf.threat_score_bar(result["threat_score"], result["threat_severity"])
    pdf.ln(4)

    if result.get("indicators"):
        pdf.section_title("Detected Indicators")
        pdf.body_text(", ".join(result["indicators"]))
        pdf.ln(2)

    threat_intel = result.get("threat_intel")
    if threat_intel:
        pdf.section_title("Threat Intelligence")
        pdf.set_font("Helvetica", "", 9)
        for pattern in threat_intel.get("tactics", []):
            status_color = COLOR_DANGER if pattern.matched else COLOR_MUTED
            status_text = "[MATCHED]" if pattern.matched else "[clear]"
            pdf.set_text_color(*status_color)
            pdf.set_font("Helvetica", "B", 9)
            pdf.cell(0, 5.5, f"{status_text} {_latin1_safe(pattern.name)}", new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 8.5)
            pdf.set_text_color(*COLOR_MUTED)
            pdf.multi_cell(0, 4.5, _latin1_safe(pattern.rationale), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

    entities = result.get("entities")
    if entities:
        pdf.section_title("Extracted Entities")
        pdf.set_font("Helvetica", "", 9.5)
        pdf.set_text_color(*COLOR_TEXT)
        pdf.set_fill_color(*COLOR_HEADER_BG)  # see the reset note above threat_score_bar's other callers
        with pdf.table(
            col_widths=(45, 100),
            text_align=("LEFT", "LEFT"),
            borders_layout="ALL",
            cell_fill_color=COLOR_HEADER_BG,
            cell_fill_mode="ROWS",
            headings_style=FontFace(emphasis="BOLD", color=COLOR_TEXT, fill_color=COLOR_HEADER_BG),
        ) as table:
            header_row = table.row()
            header_row.cell("Type")
            header_row.cell("Value")
            for e in entities:
                row = table.row()
                row.cell(_latin1_safe(e.type))
                row.cell(_latin1_safe(str(e.value)))
        pdf.ln(3)

    if result.get("similar_scam"):
        pdf.section_title("Kathmandu Scam Knowledge Base")
        pdf.body_text(result["similar_scam"])
        pdf.ln(2)

    pdf.section_title("Recommendation")
    pdf.body_text(result.get("recommendation", ""))
    pdf.ln(2)

    pdf.section_title("Report Metadata")
    meta_rows = [
        ["Field", "Value"],
        ["Generated", datetime.now().strftime("%Y-%m-%d %H:%M:%S")],
        ["Model Version", MODEL_VERSION],
    ]
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(*COLOR_TEXT)
    # fpdf2's Table only explicitly sets the fill colour for the shaded
    # alternate rows; the "unshaded" rows in between are drawn with
    # whatever fill colour was last set on the pdf object. Without this
    # explicit reset, the red/orange fill left behind by threat_score_bar()
    # (drawn just above, for Critical/High severity) leaks into this
    # table's alternating row shading. Reset immediately before every
    # table so this can never depend on what was drawn earlier on the page.
    pdf.set_fill_color(*COLOR_HEADER_BG)
    with pdf.table(
        col_widths=(45, 100),
        text_align=("LEFT", "LEFT"),
        borders_layout="ALL",
        cell_fill_color=COLOR_HEADER_BG,
        cell_fill_mode="ROWS",
        headings_style=FontFace(emphasis="BOLD", color=COLOR_TEXT, fill_color=COLOR_HEADER_BG),
    ) as table:
        for row_data in meta_rows:
            row = table.row()
            for datum in row_data:
                row.cell(_latin1_safe(str(datum)))

    output = pdf.output()
    # fpdf2 returns a bytearray; Streamlit's download_button wants bytes.
    return bytes(output)
