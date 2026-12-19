"""Downloadable PDF report generator for DermaSense AI skin scans."""

from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape
from PIL import Image, ImageDraw

from .model_loader import format_class_label
from .recommendations import get_recommendation_for_class


def _build_pdf_with_reportlab(scan) -> bytes:
    """Build a structured multi-section clinical-style educational PDF via ReportLab."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    from reportlab.platypus import Image as RLImage, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, title=f"DermaSense AI Scan #{scan.id}")
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("DermaSense AI — Skin Health Analysis Report", styles["Title"]))
    story.append(
        Paragraph(
            "Educational &amp; Research Prototype Report — Not a Medical Diagnosis or Prescription.",
            styles["Italic"],
        )
    )
    story.append(Spacer(1, 0.18 * inch))

    pred = getattr(scan, "prediction", None)
    pred_title = format_class_label(pred.predicted_class) if pred else "Unavailable"
    conf_str = (
        f"{pred.confidence_pct}% ({'Uncertain / Review Warning' if pred.is_uncertain else 'Above 60% Threshold'})"
        if pred
        else "-"
    )

    summary_rows = [
        ["Scan ID", f"#{scan.id}"],
        ["Patient", escape(f"{scan.user.full_name} ({scan.user.email})")],
        ["Captured On", scan.uploaded_at.strftime("%Y-%m-%d %H:%M")],
        ["Source / Body Site", escape(f"{scan.get_source_display()} / {scan.body_site or 'Not specified'}")],
        ["OpenCV Quality", f"Sharpness: {scan.blur_score} | Brightness: {scan.brightness_score}"],
        ["Model Version", escape(pred.model_version if pred else "DermaSense_DenseNet121")],
        ["Top CNN Match", escape(pred_title)],
        ["Model Score", escape(conf_str)],
    ]
    tbl = Table(summary_rows, colWidths=[2.0 * inch, 4.4 * inch])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f0fdfa")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(tbl)
    story.append(Spacer(1, 0.18 * inch))

    # Embed Original + Grad-CAM Heatmap + Grad-CAM Overlay side by side if valid on disk
    image_cells = []
    for label, field in [
        ("Original Scan", scan.image),
        ("Grad-CAM Heatmap", pred.gradcam_heatmap if pred else None),
        ("Combined Overlay", pred.gradcam_overlay if pred else None),
    ]:
        if field and field.name and Path(field.path).exists():
            try:
                image_cells.append(
                    [
                        Paragraph(f"<b>{label}</b>", styles["Normal"]),
                        RLImage(field.path, width=1.95 * inch, height=1.95 * inch),
                    ]
                )
            except Exception:
                continue

    if image_cells:
        img_row = [[cell[0] for cell in image_cells], [cell[1] for cell in image_cells]]
        col_w = round(6.3 / len(image_cells), 2) * inch
        img_table = Table(img_row, colWidths=[col_w] * len(image_cells))
        story.append(img_table)
        story.append(Spacer(1, 0.18 * inch))

    if pred and pred.gradcam_explanation:
        story.append(Paragraph("Explainable AI (Grad-CAM) Summary", styles["Heading3"]))
        story.append(Paragraph(escape(pred.gradcam_explanation), styles["Normal"]))
        story.append(Spacer(1, 0.12 * inch))

    if pred and pred.all_probabilities:
        story.append(Paragraph("Top 5 Class Probabilities", styles["Heading3"]))
        prob_rows = [["Supported Skin Class", "Relative Score"]]
        for cls_name, prob in list(pred.all_probabilities.items())[:5]:
            prob_rows.append([escape(format_class_label(cls_name)), f"{round(float(prob) * 100.0, 2)}%"])
        prob_tbl = Table(prob_rows, colWidths=[4.2 * inch, 2.2 * inch])
        prob_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e0f2fe")),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(prob_tbl)
        story.append(Spacer(1, 0.14 * inch))

    rec = get_recommendation_for_class(pred.predicted_class) if pred else None
    if rec:
        story.append(Paragraph(f"Educational Guide: {escape(rec['title'])}", styles["Heading3"]))
        story.append(Paragraph(escape(rec["overview"]), styles["Normal"]))
        story.append(Spacer(1, 0.06 * inch))
        if rec.get("common_symptoms"):
            symptoms_str = "; ".join(rec["common_symptoms"])
            story.append(Paragraph(f"<b>Common Symptoms:</b> {escape(symptoms_str)}", styles["Normal"]))
            story.append(Spacer(1, 0.05 * inch))
        if rec.get("basic_precautions"):
            precautions_str = "; ".join(rec["basic_precautions"])
            story.append(Paragraph(f"<b>General Precautions:</b> {escape(precautions_str)}", styles["Normal"]))
            story.append(Spacer(1, 0.05 * inch))
        story.append(
            Paragraph(
                f"<b>When to Consult a Dermatologist:</b> {escape(rec['when_to_consult_dermatologist'])}",
                styles["Normal"],
            )
        )
        story.append(Spacer(1, 0.15 * inch))

    story.append(
        Paragraph(
            "<b>Disclaimer:</b> This report is generated by an educational AI model trained on 10 skin-condition classes. "
            "Confidence scores do not equal clinical certainty. Please consult a verified dermatologist for diagnosis and treatment.",
            styles["Normal"],
        )
    )
    doc.build(story)
    return buffer.getvalue()


def _build_pdf_with_pillow_fallback(scan) -> bytes:
    """Fallback single-page PDF renderer using Pillow if ReportLab is not installed."""
    page = Image.new("RGB", (1240, 1754), "white")
    draw = ImageDraw.Draw(page)
    pred = getattr(scan, "prediction", None)
    pred_title = format_class_label(pred.predicted_class) if pred else "Unavailable"

    lines = [
        "DermaSense AI - Skin Health Analysis Report (Educational Only)",
        f"Scan ID: #{scan.id} | Patient: {scan.user.full_name} ({scan.user.email})",
        f"Captured: {scan.uploaded_at.strftime('%Y-%m-%d %H:%M')} | Body Site: {scan.body_site or 'N/A'}",
        f"Quality: Sharpness={scan.blur_score}, Brightness={scan.brightness_score}",
        f"Top Prediction: {pred_title} ({pred.confidence_pct if pred else 0}%)",
        "Disclaimer: Not a medical diagnosis or prescription. Consult a verified dermatologist.",
    ]
    y = 60
    for line in lines:
        draw.text((60, y), line, fill="black")
        y += 40

    if scan.image and scan.image.name and Path(scan.image.path).exists():
        try:
            orig = Image.open(scan.image.path).convert("RGB").resize((420, 420))
            page.paste(orig, (60, 340))
        except Exception:
            pass
    if pred and pred.gradcam_overlay and pred.gradcam_overlay.name and Path(pred.gradcam_overlay.path).exists():
        try:
            over = Image.open(pred.gradcam_overlay.path).convert("RGB").resize((420, 420))
            page.paste(over, (540, 340))
        except Exception:
            pass

    buffer = BytesIO()
    page.save(buffer, format="PDF")
    return buffer.getvalue()


def generate_scan_pdf_bytes(scan) -> bytes:
    """Generate a PDF report for the given SkinScan record."""
    try:
        return _build_pdf_with_reportlab(scan)
    except ImportError:
        return _build_pdf_with_pillow_fallback(scan)
