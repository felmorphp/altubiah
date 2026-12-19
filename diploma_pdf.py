# -*- coding: utf-8 -*-
"""
Generador de diplomas PDF personalizados para Altubiah Escuela de Formacion.
Usa ReportLab para emitir un certificado imprimible en A4 horizontal.
"""
import io
import os
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_PATH = os.path.join(BASE_DIR, "static", "images", "altubiah-logo-real.png")

SAGE_DEEP = colors.HexColor("#1e2d27")
SAGE_MID = colors.HexColor("#2c4138")
GOLD = colors.HexColor("#c29b57")
IVORY = colors.HexColor("#faf6ee")
TEXT_DARK = colors.HexColor("#1d2420")
TEXT_MUTED = colors.HexColor("#5a635d")


def generate_diploma_pdf(
    student_name: str,
    course_title: str,
    duration_label: str = "",
    completed_date: str = "",
    certificate_code: str = "",
    founder_name: str = "Manuela López Parra",
    city: str = "Linares, Jaén",
    apenb_badge: bool = True,
) -> io.BytesIO:
    buf = io.BytesIO()
    width, height = landscape(A4)
    c = canvas.Canvas(buf, pagesize=(width, height))

    # Fondo marfil suave
    c.setFillColor(IVORY)
    c.rect(0, 0, width, height, fill=1, stroke=0)

    # Doble marco elegante verde salvia + dorado
    margin_outer = 12 * mm
    c.setStrokeColor(SAGE_DEEP)
    c.setLineWidth(2.6)
    c.rect(margin_outer, margin_outer, width - 2 * margin_outer, height - 2 * margin_outer)

    margin_inner = 16.5 * mm
    c.setStrokeColor(GOLD)
    c.setLineWidth(1.2)
    c.rect(margin_inner, margin_inner, width - 2 * margin_inner, height - 2 * margin_inner)

    # Detalles dorados en las 4 esquinas
    cs = 6 * mm
    c.setStrokeColor(GOLD)
    c.setLineWidth(2)
    for x, dx in [(margin_inner, cs), (width - margin_inner, -cs)]:
        for y, dy in [(margin_inner, cs), (height - margin_inner, -cs)]:
            c.line(x, y, x + dx, y)
            c.line(x, y, x, y + dy)

    # Logo real de Altubiah centrado en la parte superior
    logo_y = height - 49 * mm
    if os.path.exists(LOGO_PATH):
        logo_size = 28 * mm
        c.drawImage(
            LOGO_PATH,
            (width - logo_size) / 2,
            logo_y,
            width=logo_size,
            height=logo_size,
            preserveAspectRatio=True,
            mask="auto",
        )

    # Encabezado institucional
    c.setFillColor(SAGE_MID)
    c.setFont("Helvetica-Bold", 10)
    c.drawCentredString(width / 2, height - 56 * mm, "ALTUBIAH · ESCUELA DE FORMACIÓN")
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica", 8)
    c.drawCentredString(width / 2, height - 61 * mm, "FÍSICO  ·  EMOCIONAL  ·  ENERGÉTICO ESPIRITUAL  ·  LINARES, JAÉN")

    # Titulo principal
    c.setFillColor(GOLD)
    c.setFont("Times-Bold", 34)
    c.drawCentredString(width / 2, height - 78 * mm, "DIPLOMA DE FORMACIÓN")

    # Linea separadora
    c.setStrokeColor(GOLD)
    c.setLineWidth(0.9)
    c.line(width / 2 - 42 * mm, height - 82.5 * mm, width / 2 + 42 * mm, height - 82.5 * mm)

    c.setFillColor(TEXT_MUTED)
    c.setFont("Times-Italic", 13)
    c.drawCentredString(width / 2, height - 92 * mm, "Se certifica que")

    # Nombre del alumno
    c.setFillColor(SAGE_DEEP)
    c.setFont("Times-Bold", 28)
    c.drawCentredString(width / 2, height - 106 * mm, student_name.strip() or "Alumno/a")

    c.setStrokeColor(colors.HexColor("#d6c29b"))
    c.setLineWidth(0.8)
    c.line(width / 2 - 75 * mm, height - 110 * mm, width / 2 + 75 * mm, height - 110 * mm)

    # Texto de finalizacion
    c.setFillColor(TEXT_DARK)
    c.setFont("Helvetica", 11.5)
    c.drawCentredString(width / 2, height - 120 * mm, "ha completado satisfactoriamente la formación privada:")

    c.setFillColor(SAGE_DEEP)
    c.setFont("Times-Bold", 20)
    title_text = course_title.strip()
    if len(title_text) > 58:
        c.setFont("Times-Bold", 16.5)
    c.drawCentredString(width / 2, height - 131 * mm, title_text)

    if duration_label:
        c.setFillColor(TEXT_MUTED)
        c.setFont("Helvetica", 10)
        c.drawCentredString(width / 2, height - 139 * mm, f"Duración y modalidad: {duration_label}")

    # Bloque de firmas y codigo
    sig_y = 43 * mm

    # Izquierda: Sello APENB / marco formativo
    left_x = 58 * mm
    if apenb_badge:
        c.setStrokeColor(GOLD)
        c.setLineWidth(1.3)
        c.circle(left_x, sig_y + 12 * mm, 14 * mm, fill=0, stroke=1)
        c.setFillColor(SAGE_DEEP)
        c.setFont("Times-Bold", 12)
        c.drawCentredString(left_x, sig_y + 13 * mm, "APENB")
        c.setFillColor(TEXT_MUTED)
        c.setFont("Helvetica", 6.2)
        c.drawCentredString(left_x, sig_y + 8 * mm, "MARCO PRIVADO")
        c.setFont("Helvetica", 7.2)
        c.drawCentredString(left_x, sig_y - 6 * mm, "Asociación Profesional Española")
        c.drawCentredString(left_x, sig_y - 10 * mm, "de Naturopatía y Bioterapia")

    # Centro: Fecha y codigo
    center_x = width / 2
    date_display = completed_date or datetime.now().strftime("%d/%m/%Y")
    c.setFillColor(TEXT_DARK)
    c.setFont("Helvetica", 9.5)
    c.drawCentredString(center_x, sig_y + 6 * mm, f"En {city}, a {date_display}")
    if certificate_code:
        c.setFillColor(TEXT_MUTED)
        c.setFont("Helvetica", 8)
        c.drawCentredString(center_x, sig_y - 1 * mm, f"Código de verificación: {certificate_code}")

    # Derecha: Firma de la Directora
    right_x = width - 66 * mm
    c.setStrokeColor(SAGE_DEEP)
    c.setLineWidth(0.9)
    c.line(right_x - 32 * mm, sig_y + 6 * mm, right_x + 32 * mm, sig_y + 6 * mm)
    c.setFillColor(SAGE_DEEP)
    c.setFont("Times-Bold", 12.5)
    c.drawCentredString(right_x, sig_y + 10 * mm, founder_name)
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica", 8)
    c.drawCentredString(right_x, sig_y + 1 * mm, "Directora · Escuela de Formación Altubiah")
    c.drawCentredString(right_x, sig_y - 3.5 * mm, "C/ Río Guadalimar nº1 · Linares, Jaén")

    # Nota legal inferior (RD 1907/1996)
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica", 6.8)
    c.drawCentredString(
        width / 2,
        21.5 * mm,
        "Diploma privado de carácter no sanitario orientado al bienestar, el aprendizaje y el desarrollo personal. "
        "No constituye título oficial reglado ni habilita para el ejercicio de profesiones sanitarias.",
    )

    c.showPage()
    c.save()
    buf.seek(0)
    return buf
