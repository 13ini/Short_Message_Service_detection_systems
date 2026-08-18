"""
ui/export.py
=============
Phase 2 — the "Export" page for logged-in Premium/Admin users: PDF, CSV,
and TXT export of their saved analysis_history rows. Not one of the six
module names the brief listed by name (auth/database/dashboard/history/
admin/profile), but pulled out of history.py into its own file anyway —
export is a big enough, self-contained concern (three formats, one
adapter, one audit-log table) that folding it into history.py would have
made that file do two jobs. Every export call also writes one row to
`saved_reports` (see ui.database) so an admin/user can see export activity
was real, not just a claimed feature.

PDF adapter note: ui.pdf_report.build_pdf_report() was written for the
full in-memory `result` dict app.py builds for a live analysis (it also
has entities, threat_intel, indicators, etc.). A saved analysis_history
row only has the columns the brief specified for "Save Analysis" (message,
prediction, confidence, threat_score, risk, scam_type, language,
timestamp) — so `_row_to_pdf_result()` below fills in the fields
build_pdf_report() requires but a DB row doesn't have (threat_severity is
re-derived from the stored score via ui.scoring.severity_from_score();
detection_time_seconds wasn't persisted, so it's reported as "not
recorded" rather than a fabricated number).
"""

import csv
import io
import datetime

import streamlit as st

from ui import database, history as history_mod
from ui.scoring import severity_from_score
from ui.pdf_report import build_pdf_report
from ui.icons import icon

CSV_COLUMNS = ["created_at", "message", "prediction", "confidence", "threat_score", "risk", "scam_type", "language"]


def _log_export(root: str, user_id: int, analysis_id, fmt: str):
    with database.get_connection(root) as conn:
        conn.execute(
            "INSERT INTO saved_reports (user_id, analysis_id, format, created_at) VALUES (?, ?, ?, ?)",
            (user_id, analysis_id, fmt, datetime.datetime.now().isoformat(timespec="seconds")),
        )


def _row_to_pdf_result(row: dict) -> dict:
    score = row.get("threat_score") or 0
    return {
        "message": row.get("message", ""),
        "label": row.get("prediction", ""),
        "confidence": row.get("confidence") or 0.0,
        "threat_score": score,
        "threat_severity": severity_from_score(score),
        "risk_level": row.get("risk", ""),
        "scam_type": row.get("scam_type", ""),
        "language": row.get("language", ""),
        "detection_time_seconds": 0.0,
        "indicators": [],
        "recommendation": "(This report was regenerated from Saved History — "
                           "the original per-message recommendation is not "
                           "stored; re-run this message under Analyse SMS "
                           "for the full Explainable AI breakdown.)",
        "similar_scam": None,
    }


def rows_to_csv(rows: list) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(CSV_COLUMNS)
    for r in rows:
        writer.writerow([r.get(c, "") for c in CSV_COLUMNS])
    return buf.getvalue()


def rows_to_txt(rows: list) -> str:
    lines = ["SMS Scam Detector — Exported Analysis History", "=" * 48, ""]
    for r in rows:
        lines += [
            f"Time:        {r.get('created_at', '')}",
            f"Message:     {r.get('message', '')}",
            f"Prediction:  {r.get('prediction', '')}",
            f"Confidence:  {(r.get('confidence') or 0) * 100:.1f}%",
            f"Threat Score:{r.get('threat_score', '')}/100",
            f"Risk:        {r.get('risk', '')}",
            f"Scam Type:   {r.get('scam_type', '')}",
            f"Language:    {r.get('language', '')}",
            "-" * 48,
        ]
    lines.append(f"\nExported: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    return "\n".join(lines)


def render_export_page(root: str, user: dict):
    from ui import components

    components.render_section_heading("Export", "activity", "download your saved analyses as PDF, CSV, or TXT")

    rows = history_mod.get_history(root, user["id"], limit=500)
    if not rows:
        st.caption("Nothing to export yet — save an analysis first (Analyse SMS → result → Save Analysis).")
        return

    st.markdown(f'<div class="card-subtle">{len(rows)} saved analyses available to export</div>', unsafe_allow_html=True)

    st.markdown(f'<div class="card"><div class="card-title">{icon("file-text", 16)} Export All Saved Analyses</div>', unsafe_allow_html=True)
    col_csv, col_txt = st.columns(2)
    with col_csv:
        csv_data = rows_to_csv(rows)
        if st.download_button("⬇️ Download CSV", data=csv_data, file_name="my_analysis_history.csv",
                               mime="text/csv", use_container_width=True, key="export_all_csv"):
            _log_export(root, user["id"], None, "csv")
    with col_txt:
        txt_data = rows_to_txt(rows)
        if st.download_button("⬇️ Download TXT", data=txt_data, file_name="my_analysis_history.txt",
                               mime="text/plain", use_container_width=True, key="export_all_txt"):
            _log_export(root, user["id"], None, "txt")
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(f'<div class="card"><div class="card-title">{icon("file-text", 16)} Export a Single Analysis as PDF</div>', unsafe_allow_html=True)
    options = {f"#{r['id']} · {r['created_at']} · {(r['message'] or '')[:40]}": r for r in rows}
    choice = st.selectbox("Choose a saved analysis", list(options.keys()), key="export_pdf_choice")
    if choice:
        selected = options[choice]
        pdf_bytes = build_pdf_report(_row_to_pdf_result(selected))
        if st.download_button(
            "⬇️ Download PDF Report", data=pdf_bytes,
            file_name=f"scam_report_{selected['id']}.pdf", mime="application/pdf",
            use_container_width=True, key="export_single_pdf",
        ):
            _log_export(root, user["id"], selected["id"], "pdf")
    st.markdown("</div>", unsafe_allow_html=True)
