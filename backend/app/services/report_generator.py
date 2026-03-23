"""
Professional Report Generator
Auto-generates branded PDF and DOCX audit reports, ESG summaries,
and compliance filings from EcoGuard data.
"""
import io
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from app.config import get_settings

settings = get_settings()

# Color palette (EcoGuard brand)
COLORS = {
    "primary": (0, 107, 60),        # Deep green
    "secondary": (52, 168, 83),     # Accent green
    "accent": (66, 133, 244),       # Blue
    "warning": (251, 188, 4),       # Amber
    "danger": (234, 67, 53),        # Red
    "dark": (32, 33, 36),           # Near black
    "light_gray": (241, 243, 244),  # Light background
    "white": (255, 255, 255),
}


class ReportGenerator:
    """
    Professional Report Generator
    Produces client-ready PDF and DOCX reports with EcoGuard branding.
    """

    def __init__(self):
        self.output_dir = Path(settings.REPORTS_OUTPUT_DIR)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    # ── PDF GENERATION ─────────────────────────────────────────────────────────

    def generate_audit_pdf(
        self,
        audit_data: dict,
        building_data: dict,
        ecm_recommendations: list[dict],
        risk_score_data: Optional[dict] = None,
        company_name: str = "EcoGuard Analytics",
        logo_path: Optional[str] = None,
    ) -> str:
        """
        Generate a professional ASHRAE audit report in PDF format.
        Returns the path to the generated file.
        """
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.lib import colors
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
            HRFlowable, PageBreak
        )
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

        filename = f"audit_{audit_data.get('report_number', 'REPORT')}_{datetime.utcnow().strftime('%Y%m%d')}.pdf"
        filepath = self.output_dir / filename

        doc = SimpleDocTemplate(
            str(filepath),
            pagesize=letter,
            rightMargin=0.75 * inch,
            leftMargin=0.75 * inch,
            topMargin=inch,
            bottomMargin=0.75 * inch,
        )

        # Styles
        styles = getSampleStyleSheet()
        primary_color = colors.Color(*[c / 255 for c in COLORS["primary"]])
        secondary_color = colors.Color(*[c / 255 for c in COLORS["secondary"]])

        styles.add(ParagraphStyle(
            "EGTitle",
            fontSize=26,
            fontName="Helvetica-Bold",
            textColor=primary_color,
            spaceAfter=6,
        ))
        styles.add(ParagraphStyle(
            "EGHeading1",
            fontSize=14,
            fontName="Helvetica-Bold",
            textColor=primary_color,
            spaceBefore=12,
            spaceAfter=6,
        ))
        styles.add(ParagraphStyle(
            "EGHeading2",
            fontSize=12,
            fontName="Helvetica-Bold",
            textColor=colors.Color(*[c / 255 for c in COLORS["dark"]]),
            spaceBefore=8,
            spaceAfter=4,
        ))
        styles.add(ParagraphStyle(
            "EGBody",
            fontSize=10,
            fontName="Helvetica",
            leading=14,
            spaceAfter=6,
        ))
        styles.add(ParagraphStyle(
            "EGSmall",
            fontSize=8,
            fontName="Helvetica",
            textColor=colors.gray,
        ))

        story = []

        # ── COVER PAGE ─────────────────────────────────────────────────────────
        story.append(Spacer(1, 0.5 * inch))
        story.append(Paragraph(
            f"Energy Audit Report",
            styles["EGTitle"]
        ))
        story.append(Paragraph(
            f"{audit_data.get('audit_level', 'ASHRAE Level 2').replace('_', ' ').title()} "
            f"— {building_data.get('name', 'Building')}",
            styles["EGHeading1"]
        ))
        story.append(HRFlowable(
            width="100%", thickness=2,
            color=secondary_color, spaceAfter=16
        ))

        # Report metadata table
        meta_data = [
            ["Report Number:", audit_data.get("report_number", "—")],
            ["Building:", building_data.get("name", "—")],
            ["Address:", f"{building_data.get('address', '')} {building_data.get('city', '')} {building_data.get('state', '')}"],
            ["Building Type:", building_data.get("type", "—").replace("_", " ").title()],
            ["Gross Floor Area:", f"{building_data.get('gfa_sqft', 0):,.0f} sq ft"],
            ["Audit Date:", audit_data.get("audit_date", datetime.utcnow().strftime("%B %d, %Y"))],
            ["Prepared by:", company_name],
        ]
        meta_table = Table(meta_data, colWidths=[2 * inch, 4.5 * inch])
        meta_table.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("TEXTCOLOR", (0, 0), (0, -1), primary_color),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ("BACKGROUND", (0, 0), (-1, -1), colors.Color(*[c / 255 for c in COLORS["light_gray"]])),
            ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, colors.Color(0.95, 0.97, 0.95)]),
        ]))
        story.append(meta_table)
        story.append(PageBreak())

        # ── EXECUTIVE SUMMARY ──────────────────────────────────────────────────
        story.append(Paragraph("Executive Summary", styles["EGHeading1"]))
        story.append(HRFlowable(width="100%", thickness=1, color=secondary_color, spaceAfter=8))
        exec_summary = audit_data.get("executive_summary") or (
            f"This {audit_data.get('audit_level', 'ASHRAE Level 2').replace('_', ' ').title()} "
            f"energy audit of {building_data.get('name')} identified opportunities to reduce "
            f"energy consumption and achieve BEPS compliance. The findings are summarized below."
        )
        story.append(Paragraph(exec_summary, styles["EGBody"]))
        story.append(Spacer(1, 0.25 * inch))

        # ── ENERGY METRICS SCORECARD ───────────────────────────────────────────
        story.append(Paragraph("Energy Performance Scorecard", styles["EGHeading1"]))
        energy_metrics = audit_data.get("energy_metrics", {})
        beps = audit_data.get("beps_assessment", {})

        scorecard_data = [
            ["Metric", "Value", "Benchmark", "Status"],
            [
                "Site EUI (kBtu/sq ft/yr)",
                f"{energy_metrics.get('eui_kbtu_sqft', '—'):.1f}" if energy_metrics.get("eui_kbtu_sqft") else "—",
                f"{energy_metrics.get('benchmark_eui_kbtu_sqft', '—'):.1f}" if energy_metrics.get("benchmark_eui_kbtu_sqft") else "—",
                "✓ Compliant" if beps and beps.get("is_compliant") else "✗ Non-Compliant",
            ],
            [
                "ENERGY STAR Score",
                str(energy_metrics.get("energy_star_score", "—")),
                "≥ 75 for certification",
                "✓ Certified" if (energy_metrics.get("energy_star_score") or 0) >= 75 else "Below Threshold",
            ],
            [
                "BEPS Target EUI",
                f"{beps.get('target_eui', '—'):.1f}" if beps and beps.get("target_eui") else "—",
                "Jurisdiction target",
                f"{beps.get('gap_kbtu_sqft', 0):.1f} kBtu/sqft gap" if beps else "—",
            ],
            [
                "Annual Energy Cost",
                f"${energy_metrics.get('annual_energy_cost_usd', 0):,.0f}" if energy_metrics.get("annual_energy_cost_usd") else "—",
                "—",
                "—",
            ],
        ]

        scorecard_table = Table(scorecard_data, colWidths=[2.2 * inch, 1.5 * inch, 1.8 * inch, 1.5 * inch])
        scorecard_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), primary_color),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.Color(0.95, 0.97, 0.95)]),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ]))
        story.append(scorecard_table)
        story.append(PageBreak())

        # ── ECM RECOMMENDATIONS ────────────────────────────────────────────────
        if ecm_recommendations:
            story.append(Paragraph("ECM Recommendations Summary", styles["EGHeading1"]))
            story.append(HRFlowable(width="100%", thickness=1, color=secondary_color, spaceAfter=8))
            story.append(Paragraph(
                f"The following {len(ecm_recommendations)} Energy Conservation Measures are recommended "
                f"in priority order based on Net Present Value and BEPS compliance impact.",
                styles["EGBody"]
            ))
            story.append(Spacer(1, 0.1 * inch))

            ecm_data = [["#", "ECM", "Payback (yrs)", "Annual Savings", "NPV", "Complexity"]]
            total_savings = 0
            total_npv = 0
            for i, ecm in enumerate(ecm_recommendations[:15], 1):
                savings = ecm.get("annual_cost_savings_usd", 0)
                npv = ecm.get("net_present_value_usd", 0)
                total_savings += savings
                total_npv += npv or 0
                ecm_data.append([
                    str(i),
                    ecm.get("title", "—")[:40],
                    f"{ecm.get('simple_payback_years', 0):.1f}",
                    f"${savings:,.0f}",
                    f"${npv:,.0f}" if npv else "—",
                    ecm.get("complexity", "—").title(),
                ])
            # Totals row
            ecm_data.append(["", "TOTAL", "—", f"${total_savings:,.0f}", f"${total_npv:,.0f}", ""])

            ecm_table = Table(ecm_data, colWidths=[0.3 * inch, 2.5 * inch, 0.9 * inch, 1.0 * inch, 1.0 * inch, 0.9 * inch])
            ecm_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), primary_color),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.Color(0.95, 0.97, 0.95)]),
                ("BACKGROUND", (0, -1), (-1, -1), colors.Color(*[c / 255 for c in COLORS["light_gray"]])),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
            ]))
            story.append(ecm_table)

        # ── FOOTER ─────────────────────────────────────────────────────────────
        story.append(PageBreak())
        story.append(Spacer(1, 4 * inch))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.lightgrey))
        story.append(Paragraph(
            f"Generated by EcoGuard Analytics | {datetime.utcnow().strftime('%B %d, %Y')} | "
            f"EcoGuard Energy Management Platform v1.0",
            styles["EGSmall"]
        ))
        story.append(Paragraph(
            "DISCLAIMER: This report is based on data available at time of generation. "
            "All financial projections are estimates. Engage a licensed energy engineer for investment-grade analysis.",
            styles["EGSmall"]
        ))

        doc.build(story)
        return str(filepath)

    # ── DOCX GENERATION ────────────────────────────────────────────────────────

    def generate_audit_docx(
        self,
        audit_data: dict,
        building_data: dict,
        ecm_recommendations: list[dict],
        company_name: str = "EcoGuard Analytics",
    ) -> str:
        """
        Generate an editable DOCX audit report for client customization.
        """
        from docx import Document
        from docx.shared import Pt, RGBColor, Inches, Cm
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.oxml.ns import qn
        import docx.oxml

        doc = Document()

        # Document styles
        def set_heading_color(paragraph, rgb_tuple):
            for run in paragraph.runs:
                run.font.color.rgb = RGBColor(*rgb_tuple)

        # Title
        title = doc.add_heading("Energy Audit Report", level=0)
        set_heading_color(title, COLORS["primary"])
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        sub = doc.add_paragraph(
            f"{audit_data.get('audit_level', '').replace('_', ' ').title()} — "
            f"{building_data.get('name', 'Building')}"
        )
        sub.alignment = WD_ALIGN_PARAGRAPH.CENTER

        doc.add_paragraph()

        # Metadata
        h1 = doc.add_heading("Report Information", level=1)
        set_heading_color(h1, COLORS["primary"])

        table = doc.add_table(rows=6, cols=2)
        table.style = "Light Grid Accent 6"
        meta_rows = [
            ("Report Number", audit_data.get("report_number", "—")),
            ("Building", building_data.get("name", "—")),
            ("Address", f"{building_data.get('address', '')}"),
            ("Building Type", building_data.get("type", "—").replace("_", " ").title()),
            ("Gross Floor Area", f"{building_data.get('gfa_sqft', 0):,.0f} sq ft"),
            ("Prepared by", company_name),
        ]
        for i, (label, value) in enumerate(meta_rows):
            row = table.rows[i]
            row.cells[0].text = label
            row.cells[1].text = str(value)
            row.cells[0].paragraphs[0].runs[0].bold = True

        doc.add_page_break()

        # Executive Summary
        h1 = doc.add_heading("Executive Summary", level=1)
        set_heading_color(h1, COLORS["primary"])
        doc.add_paragraph(audit_data.get("executive_summary") or
            "This energy audit identified opportunities to reduce energy consumption and achieve compliance.")

        # ECM Table
        if ecm_recommendations:
            doc.add_heading("ECM Recommendations", level=1)
            ecm_table = doc.add_table(rows=len(ecm_recommendations[:20]) + 1, cols=5)
            ecm_table.style = "Medium Shading 1 Accent 6"
            headers = ["Priority", "ECM Title", "Simple Payback (yrs)", "Annual Savings", "NPV"]
            for j, h in enumerate(headers):
                ecm_table.rows[0].cells[j].text = h
            for i, ecm in enumerate(ecm_recommendations[:20], 1):
                row = ecm_table.rows[i]
                row.cells[0].text = str(i)
                row.cells[1].text = ecm.get("title", "—")
                row.cells[2].text = f"{ecm.get('simple_payback_years', 0):.1f}"
                row.cells[3].text = f"${ecm.get('annual_cost_savings_usd', 0):,.0f}"
                row.cells[4].text = f"${ecm.get('net_present_value_usd', 0):,.0f}" if ecm.get("net_present_value_usd") else "—"

        # Disclaimer
        doc.add_page_break()
        footer_para = doc.add_paragraph()
        footer_para.add_run(
            f"Generated by EcoGuard Analytics on {datetime.utcnow().strftime('%B %d, %Y')}. "
            "Financial projections are estimates only."
        ).italic = True

        filename = f"audit_{audit_data.get('report_number', 'REPORT')}_{datetime.utcnow().strftime('%Y%m%d')}.docx"
        filepath = self.output_dir / filename
        doc.save(str(filepath))
        return str(filepath)

    def generate_esg_report_pdf(
        self,
        esg_data: dict,
        building_data: dict,
        company_name: str = "EcoGuard Analytics",
    ) -> str:
        """
        Generate a branded ESG summary PDF (GRI/SASB aligned).
        """
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, PageBreak

        year = esg_data.get("reporting_year", datetime.utcnow().year)
        filename = f"esg_report_{building_data.get('name', 'org').replace(' ', '_')}_{year}.pdf"
        filepath = self.output_dir / filename

        doc = SimpleDocTemplate(str(filepath), pagesize=letter,
                                rightMargin=inch, leftMargin=inch,
                                topMargin=inch, bottomMargin=inch)
        styles = getSampleStyleSheet()
        primary = colors.Color(*[c / 255 for c in COLORS["primary"]])
        secondary = colors.Color(*[c / 255 for c in COLORS["secondary"]])

        styles.add(ParagraphStyle("ESGTitle", fontSize=28, fontName="Helvetica-Bold",
                                  textColor=primary, spaceAfter=10))
        styles.add(ParagraphStyle("ESGSubtitle", fontSize=14, fontName="Helvetica",
                                  textColor=colors.gray, spaceAfter=20))
        styles.add(ParagraphStyle("ESGSection", fontSize=13, fontName="Helvetica-Bold",
                                  textColor=primary, spaceBefore=16, spaceAfter=8))
        styles.add(ParagraphStyle("ESGBody", fontSize=10, fontName="Helvetica", leading=14))

        story = []
        story.append(Spacer(1, 0.5 * inch))
        story.append(Paragraph(f"ESG Performance Report", styles["ESGTitle"]))
        story.append(Paragraph(f"{company_name} | {year}", styles["ESGSubtitle"]))
        story.append(HRFlowable(width="100%", thickness=2, color=secondary, spaceAfter=20))

        # Key metrics
        story.append(Paragraph("Key Environmental Metrics", styles["ESGSection"]))
        scope1 = esg_data.get("total_scope1_mtco2e", 0)
        scope2_loc = esg_data.get("total_scope2_location_mtco2e", 0)
        total_energy = esg_data.get("total_energy_kwh", 0)

        metrics = [
            ["Metric", "Value", "Framework"],
            ["Scope 1 Emissions", f"{scope1:.1f} mtCO2e", "GRI 305-1"],
            ["Scope 2 Emissions (location)", f"{scope2_loc:.1f} mtCO2e", "GRI 305-2"],
            ["Total Energy Consumption", f"{total_energy:,.0f} kWh", "GRI 302-1"],
            ["ENERGY STAR Score", str(esg_data.get("energy_star_score") or "N/A"), "SASB RE-410a.4"],
        ]
        t = Table(metrics, colWidths=[2.5 * inch, 2 * inch, 2 * inch])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), primary),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.Color(0.95, 0.97, 0.95)]),
        ]))
        story.append(t)
        story.append(Spacer(1, 0.25 * inch))

        # Environmental narrative
        if esg_data.get("environmental_narrative"):
            story.append(Paragraph("Environmental Performance", styles["ESGSection"]))
            story.append(Paragraph(esg_data["environmental_narrative"], styles["ESGBody"]))

        story.append(PageBreak())
        story.append(Paragraph("GRI Content Index", styles["ESGSection"]))
        index = esg_data.get("gri_disclosure_index", [])
        if index:
            idx_data = [["Disclosure", "Title", "Status"]]
            for item in index:
                idx_data.append([item["disclosure"], item["title"][:50], item["status"]])
            idx_table = Table(idx_data, colWidths=[1 * inch, 4 * inch, 1.5 * inch])
            idx_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), primary),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ]))
            story.append(idx_table)

        doc.build(story)
        return str(filepath)
