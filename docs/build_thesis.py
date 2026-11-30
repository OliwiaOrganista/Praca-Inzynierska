from __future__ import annotations

import html
import math
import os
import tempfile
import textwrap
from pathlib import Path

import pymupdf as fitz
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image as PdfImage,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
SCREENSHOTS = DOCS / "screenshots"
SOURCE_PDF = ROOT / "Praca Inzynierska.pdf"
TEXT_OUTPUT = ROOT / "extracted_pdf.txt"
BODY_WIDTH = A4[0] - 2 * 54
NAVY = colors.HexColor("#14213d")
TEAL = colors.HexColor("#0f766e")
PALE = colors.HexColor("#f1f5f9")
INK = colors.HexColor("#1f2937")
MUTED = colors.HexColor("#64748b")


def font_path(name: str) -> str:
    return str(Path(r"C:\Windows\Fonts") / name)


def load_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(font_path(name), size)


def register_pdf_fonts():
    pdfmetrics.registerFont(TTFont("Arial", font_path("arial.ttf")))
    pdfmetrics.registerFont(TTFont("Arial-Bold", font_path("arialbd.ttf")))
    pdfmetrics.registerFont(TTFont("Arial-Italic", font_path("ariali.ttf")))
    pdfmetrics.registerFont(TTFont("Arial-BoldItalic", font_path("arialbi.ttf")))
    pdfmetrics.registerFontFamily(
        "Arial",
        normal="Arial",
        bold="Arial-Bold",
        italic="Arial-Italic",
        boldItalic="Arial-BoldItalic",
    )


def extract_code(path: str, start: str, end: str) -> tuple[str, int]:
    source_path = ROOT / path
    content = source_path.read_text(encoding="utf-8")
    start_index = content.index(start)
    end_index = content.index(end, start_index)
    first_line = content[:start_index].count("\n") + 1
    return content[start_index:end_index].strip("\n"), first_line


def draw_code_card(
    temporary_directory: Path,
    title: str,
    source_path: str,
    code: str,
    first_line: int,
) -> Path:
    monospace = load_font("consola.ttf", 22)
    title_font = load_font("arialbd.ttf", 24)
    small_font = load_font("arial.ttf", 16)
    wrapped: list[tuple[int, str]] = []
    for offset, line in enumerate(code.splitlines()):
        pieces = textwrap.wrap(
            line,
            width=118,
            subsequent_indent="    ",
            replace_whitespace=False,
            drop_whitespace=False,
        ) or [""]
        wrapped.extend((first_line + offset, piece) for piece in pieces)

    line_height = 32
    width = 1600
    height = 96 + len(wrapped) * line_height + 30
    image = Image.new("RGB", (width, height), "#0b1220")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((24, 20, width - 24, height - 20), radius=20, fill="#111c30")
    draw.text((50, 37), title, font=title_font, fill="#e2e8f0")
    draw.text((50, 68), source_path, font=small_font, fill="#94a3b8")

    y = 118
    keywords = {
        "async", "await", "const", "return", "if", "throw", "new", "function",
        "model", "enum", "String", "DateTime", "Role", "true", "false",
    }
    for number, line in wrapped:
        draw.text((52, y), f"{number:>4}", font=monospace, fill="#64748b")
        x = 112
        if line.lstrip().startswith("//"):
            draw.text((x, y), line, font=monospace, fill="#86a98b")
        else:
            draw.text((x, y), line, font=monospace, fill="#dbeafe")
            for keyword in keywords:
                token = keyword + " "
                if token in line:
                    prefix = line[:line.index(keyword)]
                    draw.text(
                        (x + draw.textlength(prefix, font=monospace), y),
                        keyword,
                        font=monospace,
                        fill="#7dd3fc",
                    )
        y += line_height

    output = temporary_directory / f"code-{len(list(temporary_directory.glob('code-*.png'))):02d}.png"
    image.save(output, optimize=True)
    return output


def create_diagram(
    temporary_directory: Path,
    filename: str,
    title: str,
    boxes: list[dict[str, object]],
    arrows: list[tuple[tuple[int, int], tuple[int, int], str]],
    size: tuple[int, int] = (1500, 720),
) -> Path:
    image = Image.new("RGB", size, "#f8fafc")
    draw = ImageDraw.Draw(image)
    title_font = load_font("arialbd.ttf", 31)
    heading_font = load_font("arialbd.ttf", 24)
    body_font = load_font("arial.ttf", 19)
    small_font = load_font("arial.ttf", 15)
    draw.text((48, 30), title, font=title_font, fill="#14213d")

    for start, end, label in arrows:
        draw.line((start, end), fill="#64748b", width=5)
        angle = math.atan2(end[1] - start[1], end[0] - start[0])
        arrow_length = 17
        left = (
            end[0] - arrow_length * math.cos(angle - math.pi / 6),
            end[1] - arrow_length * math.sin(angle - math.pi / 6),
        )
        right = (
            end[0] - arrow_length * math.cos(angle + math.pi / 6),
            end[1] - arrow_length * math.sin(angle + math.pi / 6),
        )
        draw.polygon([end, left, right], fill="#64748b")
        if label:
            midpoint = ((start[0] + end[0]) // 2, (start[1] + end[1]) // 2 - 30)
            draw.rounded_rectangle(
                (midpoint[0] - 100, midpoint[1] - 5, midpoint[0] + 100, midpoint[1] + 25),
                radius=8,
                fill="#f8fafc",
            )
            draw.text((midpoint[0] - 88, midpoint[1]), label, font=small_font, fill="#334155")

    for box in boxes:
        x, y, width, height = box["rect"]
        draw.rounded_rectangle(
            (x, y, x + width, y + height),
            radius=22,
            fill=box.get("fill", "#ffffff"),
            outline="#cbd5e1",
            width=3,
        )
        draw.text((x + 24, y + 20), str(box["heading"]), font=heading_font, fill="#14213d")
        lines = box["lines"]
        for index, line in enumerate(lines):
            draw.text((x + 24, y + 68 + index * 31), str(line), font=body_font, fill="#334155")

    output = temporary_directory / filename
    image.save(output, optimize=True)
    return output


def prepare_screenshot(temporary_directory: Path, name: str, crop: tuple[int, int, int, int] | None = None) -> Path:
    source = SCREENSHOTS / name
    if not source.exists():
        raise FileNotFoundError(f"Brak zrzutu ekranu: {source}")
    image = Image.open(source).convert("RGB")
    if crop:
        image = image.crop(crop)
    output = temporary_directory / f"screen-{source.stem}.jpg"
    image.save(output, quality=91, optimize=True)
    return output


def make_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="BodyPL",
        parent=styles["BodyText"],
        fontName="Arial",
        fontSize=9.6,
        leading=14.2,
        textColor=INK,
        alignment=TA_JUSTIFY,
        spaceAfter=7,
        allowWidows=0,
        allowOrphans=0,
    ))
    styles.add(ParagraphStyle(
        name="Heading1PL",
        parent=styles["Heading1"],
        fontName="Arial-Bold",
        fontSize=17,
        leading=21,
        textColor=NAVY,
        spaceBefore=9,
        spaceAfter=10,
        keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="Heading2PL",
        parent=styles["Heading2"],
        fontName="Arial-Bold",
        fontSize=12.5,
        leading=16,
        textColor=TEAL,
        spaceBefore=9,
        spaceAfter=5,
        keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="Heading3PL",
        parent=styles["Heading3"],
        fontName="Arial-Bold",
        fontSize=10.5,
        leading=13,
        textColor=NAVY,
        spaceBefore=7,
        spaceAfter=4,
        keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="CaptionPL",
        parent=styles["BodyText"],
        fontName="Arial",
        fontSize=8,
        leading=10,
        textColor=MUTED,
        alignment=TA_CENTER,
        spaceBefore=4,
        spaceAfter=11,
    ))
    styles.add(ParagraphStyle(
        name="TablePL",
        parent=styles["BodyText"],
        fontName="Arial",
        fontSize=8,
        leading=10.5,
        textColor=INK,
        alignment=TA_LEFT,
    ))
    styles.add(ParagraphStyle(
        name="TableHeaderPL",
        parent=styles["TablePL"],
        fontName="Arial-Bold",
        textColor=colors.white,
    ))
    styles.add(ParagraphStyle(
        name="TOCHeadingPL",
        parent=styles["Heading1"],
        fontName="Arial-Bold",
        fontSize=19,
        leading=23,
        textColor=NAVY,
        spaceAfter=18,
    ))
    styles.add(ParagraphStyle(
        name="FrontMatterHeadingPL",
        parent=styles["Heading1"],
        fontName="Arial-Bold",
        fontSize=18,
        leading=22,
        textColor=NAVY,
        alignment=TA_CENTER,
        spaceAfter=20,
    ))
    styles.add(ParagraphStyle(
        name="KeywordsPL",
        parent=styles["BodyText"],
        fontName="Arial",
        fontSize=9.4,
        leading=13,
        textColor=INK,
        alignment=TA_LEFT,
        spaceBefore=10,
    ))
    return styles


def paragraph(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(html.escape(text), style)


class ThesisDocTemplate(BaseDocTemplate):
    def __init__(self, filename: str, styles: dict[str, ParagraphStyle]):
        super().__init__(
            filename,
            pagesize=A4,
            leftMargin=54,
            rightMargin=54,
            topMargin=55,
            bottomMargin=49,
            title="Aplikacja do zarządzania harmonogramem pracy i grafikiem zmian",
            author="Oliwia Organista-Michalak",
            subject="Opis projektu, implementacji i weryfikacji aplikacji Grafik Pracy",
        )
        self.styles = styles
        self.heading_counter = 0
        frame = Frame(54, 49, BODY_WIDTH, A4[1] - 104, id="body", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        self.addPageTemplates(PageTemplate(id="normal", frames=frame, onPage=self.draw_page))

    def beforeDocument(self):
        self.heading_counter = 0

    def draw_page(self, canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#dbe3ee"))
        canvas.setLineWidth(0.6)
        canvas.line(54, 36, A4[0] - 54, 36)
        canvas.setFont("Arial", 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawString(54, 24, "Aplikacja Grafik Pracy")
        canvas.drawRightString(A4[0] - 54, 24, f"{document.page + 1}")
        canvas.restoreState()

    def afterFlowable(self, flowable):
        if not isinstance(flowable, Paragraph):
            return
        style_name = flowable.style.name
        level_by_style = {"Heading1PL": 0, "Heading2PL": 1}
        if style_name not in level_by_style:
            return
        level = level_by_style[style_name]
        text = flowable.getPlainText()
        self.heading_counter += 1
        key = f"section-{self.heading_counter}"
        self.canv.bookmarkPage(key)
        self.canv.addOutlineEntry(text, key, level=level, closed=level > 0)
        self.notify("TOCEntry", (level, text, self.page + 1, key))


def make_table(rows: list[list[str]], widths: list[float], styles, header: bool = True) -> Table:
    data = []
    for row_index, row in enumerate(rows):
        cell_style = styles["TableHeaderPL"] if header and row_index == 0 else styles["TablePL"]
        data.append([Paragraph(html.escape(value), cell_style) for value in row])
    table = Table(data, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    commands = [
        ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#cbd5e1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    if header:
        commands.extend([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE]),
        ])
    else:
        commands.append(("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, PALE]))
    table.setStyle(TableStyle(commands))
    return table


def add_figure(story, path: Path, caption: str, width: float = BODY_WIDTH, max_height: float = 430):
    with Image.open(path) as image:
        image_width, image_height = image.size
    scale = min(width / image_width, max_height / image_height)
    flowable = PdfImage(str(path), width=image_width * scale, height=image_height * scale)
    story.append(KeepTogether([flowable, paragraph(caption, styles_global["CaptionPL"])]))


styles_global: dict[str, ParagraphStyle] = {}


def add_paragraphs(story, paragraphs: list[str]):
    for text in paragraphs:
        story.append(paragraph(text, styles_global["BodyPL"]))


def add_heading(story, text: str, level: int = 1):
    style = styles_global["Heading1PL"] if level == 1 else styles_global["Heading2PL"]
    story.append(Paragraph(html.escape(text), style))


def create_content(temporary_directory: Path):
    global styles_global
    styles_global = make_styles()
    story = []
    toc = TableOfContents()
    toc.dotsMinLevel = 2
    toc.levelStyles = [
        ParagraphStyle(
            name="TOC0PL",
            fontName="Arial-Bold",
            fontSize=9.2,
            leading=12.8,
            leftIndent=0,
            firstLineIndent=0,
            textColor=NAVY,
            spaceBefore=1,
        ),
        ParagraphStyle(
            name="TOC1PL",
            fontName="Arial",
            fontSize=8.1,
            leading=10.4,
            leftIndent=18,
            firstLineIndent=0,
            textColor=INK,
        ),
    ]
    story.append(Paragraph("Streszczenie", styles_global["FrontMatterHeadingPL"]))
    add_paragraphs(story, [
        "Praca dotyczy projektu i implementacji aplikacji webowej Grafik Pracy, która ma ułatwiać planowanie zmian zespołu pracującego w kilku restauracjach. Jej celem jest zgromadzenie w jednym miejscu informacji o grafiku, dostępności pracowników i lokalizacji wykonywania zmian. Rozwiązanie uwzględnia trzy role: pracownika, kierownika oraz administratora, którym przypisano różne zakresy dostępu do danych i funkcji.",
        "Pracownik może przeglądać własny kalendarz oraz tworzyć, edytować i usuwać swoje dyspozycje. Kierownik wybiera pracownika, restaurację, dzień i godziny zmiany, a następnie może ją opublikować lub usunąć; dyspozycje zespołu są przedstawione w podziale na dni tygodnia. Administrator zarządza listą restauracji. Aplikację uzupełniają m.in. ustawienia konta, tryb ciemny, wyciszanie powiadomień, zgłaszanie problemów oraz eksport opublikowanych zmian do formatu iCalendar.",
        "System zbudowano jako aplikację jednostronicową w React i TypeScript, komunikującą się z REST API w NestJS. Dane są przechowywane w relacyjnej bazie PostgreSQL i obsługiwane przez Prisma, a uwierzytelnianie oraz uprawnienia realizowane są po stronie API z użyciem tokenów JWT i ról. Usługi uruchomiono lokalnie za pomocą Docker Compose; praca nie potwierdza wdrożenia produkcyjnego ani działającej usługi chmurowej.",
        "Zastosowano podejście projektowo-implementacyjne: określono role i wymagania, zaprojektowano architekturę oraz model danych, wykonano wybrane funkcje, a następnie sprawdzono je przez przegląd kodu, uruchomienie systemu i kontrolę opisanych scenariuszy. Wynikiem jest działający prototyp wspierający podstawowe planowanie grafiku. W pracy wskazano także ograniczenia wymagające dalszych prac, w szczególności niepełny interfejs procesu zamiany zmian, potrzebę dokładniejszej walidacji nakładających się przedziałów oraz brak potwierdzonej konfiguracji produkcyjnych powiadomień.",
    ])
    story.append(paragraph(
        "Słowa kluczowe: aplikacja webowa, harmonogram pracy, grafik zmian, REST API, kontrola dostępu, PostgreSQL.",
        styles_global["KeywordsPL"],
    ))
    story.append(PageBreak())
    story.append(Paragraph("Abstract", styles_global["FrontMatterHeadingPL"]))
    add_paragraphs(story, [
        "This thesis presents the design and implementation of Grafik Pracy, a web application intended to support shift planning for teams working across several restaurants. Its aim is to bring staff schedules, employee availability, and work locations together in one system. The application defines three roles—employee, manager, and administrator—with distinct access to data and functions.",
        "Employees can view their own calendars and create, edit, or delete their availability entries. Managers select an employee, restaurant, date, and shift hours, and can publish or delete a shift; team availability is grouped by weekday. Administrators manage the restaurant list. Additional functions include account settings, a dark theme, notification muting, problem reporting, and export of published shifts in the iCalendar format.",
        "The system is implemented as a React and TypeScript single-page application connected to a NestJS REST API. Data is stored in a PostgreSQL relational database and accessed through Prisma. Authentication and authorization are enforced by the API using JWT tokens and role checks. The services were run locally with Docker Compose; this thesis does not verify a production deployment or a live cloud service.",
        "A design-and-implementation approach was followed: roles and requirements were identified, the architecture and data model were designed, selected functions were implemented, and the results were checked through source-code review, running the application, and documented scenarios. The result is a working prototype for basic schedule planning. Further work is needed on the shift-swap interface, validation of overlapping time intervals, and production notification configuration.",
    ])
    story.append(paragraph(
        "Keywords: web application, work schedule, shift planning, REST API, role-based access control, PostgreSQL.",
        styles_global["KeywordsPL"],
    ))
    story.append(PageBreak())
    story.append(Paragraph("Spis treści", styles_global["TOCHeadingPL"]))
    story.append(toc)
    story.append(PageBreak())
    story.append(Paragraph("Wykaz skrótów", styles_global["FrontMatterHeadingPL"]))
    story.append(make_table([
        ["Skrót", "Znaczenie"],
        ["API", "Application Programming Interface — interfejs programistyczny aplikacji."],
        ["DTO", "Data Transfer Object — obiekt danych wejściowych lub wyjściowych."],
        ["HTTP", "Hypertext Transfer Protocol — protokół komunikacji klient–serwer."],
        ["ICS", "iCalendar — format wymiany wydarzeń kalendarzowych."],
        ["JWT", "JSON Web Token — token używany do uwierzytelniania żądań."],
        ["ORM", "Object-Relational Mapping — mapowanie obiektów na relacyjną bazę danych."],
        ["RBAC", "Role-Based Access Control — kontrola dostępu oparta na rolach."],
        ["REST", "Representational State Transfer — styl architektury usług sieciowych."],
        ["SPA", "Single-Page Application — jednostronicowa aplikacja internetowa."],
        ["SQL", "Structured Query Language — język zapytań do relacyjnych baz danych."],
        ["UI", "User Interface — interfejs użytkownika."],
    ], [76, BODY_WIDTH - 76], styles_global))
    story.append(PageBreak())

    # Zrzuty źródłowe są kadrowane wyłącznie w kopiach roboczych; pliki z przeglądarki pozostają bez zmian.
    screenshots = {
        "login": prepare_screenshot(temporary_directory, "login.png", (0, 0, 1005, 615)),
        "employee_calendar": prepare_screenshot(temporary_directory, "employee-calendar.png", (0, 0, 1005, 615)),
        "availability": prepare_screenshot(temporary_directory, "employee-availability.png", (0, 0, 1005, 615)),
        "manager_panel": prepare_screenshot(temporary_directory, "manager-panel.png", (0, 0, 1005, 615)),
        "manager_shift": prepare_screenshot(temporary_directory, "manager-shift-form.png"),
        "manager_calendar": prepare_screenshot(temporary_directory, "manager-calendar.png"),
        "manager_holidays": prepare_screenshot(temporary_directory, "manager-calendar-holidays.png"),
        "admin_panel": prepare_screenshot(temporary_directory, "admin-panel.png", (0, 0, 1005, 615)),
        "settings": prepare_screenshot(temporary_directory, "settings-preferences.png", (0, 0, 1005, 615)),
        "settings_help": prepare_screenshot(temporary_directory, "settings-support.png", (0, 0, 1005, 615)),
        "settings_dark": prepare_screenshot(temporary_directory, "settings-dark.png", (0, 0, 1005, 615)),
    }

    schema_code, schema_line = extract_code(
        "backend/prisma/schema.prisma", "enum Role {", "\nmodel Restaurant",
    )
    schedule_code, schedule_line = extract_code(
        "backend/src/schedules/schedules.service.ts",
        "async createNewShift",
        "\n  async publishSchedule",
    )
    availability_code, availability_line = extract_code(
        "backend/src/availabilities/availabilities.service.ts",
        "async update(userId",
        "\n  private getDate",
    )
    user_code, user_line = extract_code(
        "backend/src/users/users.controller.ts",
        "  @Get('employees')",
        "\n  @Get('me/preferences')",
    )
    ics_code, ics_line = extract_code(
        "backend/src/calendar/calendar.service.ts",
        "function formatLocalDateTime",
        "\n@Injectable()",
    )
    code_cards = {
        "schema": draw_code_card(temporary_directory, "Role i model użytkownika", "backend/prisma/schema.prisma", schema_code, schema_line),
        "schedule": draw_code_card(temporary_directory, "Tworzenie zmiany z lokalem", "backend/src/schedules/schedules.service.ts", schedule_code, schedule_line),
        "availability": draw_code_card(temporary_directory, "Własność i edycja dyspozycji", "backend/src/availabilities/availabilities.service.ts", availability_code, availability_line),
        "users": draw_code_card(temporary_directory, "Kontrola dostępu do operacji", "backend/src/users/users.controller.ts", user_code, user_line),
        "ics": draw_code_card(temporary_directory, "Zakres i formatowanie czasu ICS", "backend/src/calendar/calendar.service.ts", ics_code, ics_line),
    }

    architecture = create_diagram(
        temporary_directory,
        "architecture.png",
        "Architektura uruchomienia lokalnego",
        [
            {"rect": (55, 190, 340, 310), "heading": "Przeglądarka", "lines": ["React SPA", "Kalendarz i dyspozycje", "Panel zespołu", "Ustawienia konta"], "fill": "#e0f2fe"},
            {"rect": (580, 150, 360, 390), "heading": "Backend NestJS", "lines": ["REST API /api", "JWT + role", "Moduły domenowe", "Prisma ORM"], "fill": "#ccfbf1"},
            {"rect": (1090, 190, 350, 310), "heading": "PostgreSQL", "lines": ["Użytkownicy", "Restauracje i grafiki", "Dyspozycje", "Zgłoszenia"], "fill": "#ede9fe"},
        ],
        [
            ((395, 330), (580, 330), "HTTP + JSON"),
            ((940, 330), (1090, 330), "SQL"),
        ],
    )
    data_model = create_diagram(
        temporary_directory,
        "data-model.png",
        "Główne modele danych w Prisma",
        [
            {"rect": (50, 150, 390, 205), "heading": "User", "lines": ["id, email, passwordHash", "firstName, lastName, role", "notificationsMuted, createdAt"], "fill": "#e0f2fe"},
            {"rect": (555, 105, 380, 165), "heading": "Schedule", "lines": ["userId, restaurantId?", "date, startTime, endTime", "status, createdAt"], "fill": "#ccfbf1"},
            {"rect": (1060, 125, 380, 155), "heading": "Restaurant", "lines": ["id, name, createdAt"], "fill": "#ede9fe"},
            {"rect": (55, 485, 390, 165), "heading": "Availability", "lines": ["userId, date, startTime, endTime", "restaurantId? (opcjonalne)", "createdAt"], "fill": "#fee2e2"},
            {"rect": (555, 465, 380, 195), "heading": "SupportIssue", "lines": ["userId, subject, description", "status, createdAt"], "fill": "#fef3c7"},
            {"rect": (1060, 445, 380, 220), "heading": "ShiftSwapRequest", "lines": ["requesterId, scheduleId", "targetUserId, status", "createdAt, updatedAt"], "fill": "#e2e8f0"},
        ],
        [
            ((440, 240), (555, 205), "1 : N"),
            ((1060, 220), (935, 210), "1 : N"),
            ((250, 355), (250, 485), "1 : N"),
            ((440, 320), (555, 500), "1 : N"),
        ],
        size=(1500, 720),
    )

    # 1. Wstęp
    add_heading(story, "1. Wstęp")
    add_paragraphs(story, [
        "Planowanie pracy zespołu w wielu lokalizacjach wymaga jednoczesnego uwzględnienia terminów, dostępności pracowników, miejsca wykonywania zmiany oraz informacji o tym, czy grafik został już udostępniony zespołowi. Gdy dane są rozproszone pomiędzy arkuszami, wiadomościami i ustnymi ustaleniami, łatwo o nieaktualną wersję planu lub pominięcie zgłoszonej dyspozycyjności.",
        "Przedmiotem pracy jest aplikacja webowa „Grafik Pracy”, służąca do zarządzania zmianami pracowników w środowisku obejmującym kilka restauracji. System udostępnia odrębne możliwości dla pracownika, kierownika oraz administratora. Wspólny kalendarz i centralna baza danych stanowią jedno miejsce odczytu informacji o opublikowanych zmianach i zgłoszonych terminach dostępności.",
        "Zakres opisu został zaktualizowany na podstawie aktualnego kodu źródłowego i sprawdzeń aplikacji. W szczególności rozróżniono funkcje ukończone od tych, które mają jedynie częściową obsługę API. Aplikacja jest uruchamiana lokalnie w kontenerach Docker Compose; praca nie przedstawia jej jako wdrożonej usługi produkcyjnej ani platformy chmurowej.",
    ])
    add_heading(story, "1.1. Cel i zakres pracy", 2)
    add_paragraphs(story, [
        "Celem pracy jest zaprojektowanie, implementacja i weryfikacja aplikacji internetowej, która upraszcza tworzenie oraz przeglądanie grafików pracy w wielu restauracjach. Kierownik wybiera pracownika, restaurację, dzień i godziny zmiany, a następnie może opublikować wersję roboczą. Pracownik odczytuje własny kalendarz i zgłasza przedziały czasowe, w których może pracować.",
        "Zakres obejmuje analizę ról i wymagań, projekt relacyjnego modelu danych, implementację interfejsu React, REST API w NestJS, uwierzytelnianie tokenem JWT, zapis PostgreSQL obsługiwany przez Prisma oraz lokalne uruchamianie usług w Docker Compose. Opis zawiera także ustawienia konta, eksport opublikowanych zmian do iCalendar oraz weryfikację najważniejszych ścieżek.",
        "Poza zakresem pozostają: automatyczne układanie grafiku, rozliczanie czasu pracy i płac, integracja z systemem RCP, aplikacje natywne, wdrożenie produkcyjne oraz pełna obsługa procesu zamiany zmian. Interfejs pozostaje aplikacją webową, a nie aplikacją mobilną.",
    ])
    add_heading(story, "1.2. Założenia i stan rozwiązania", 2)
    add_paragraphs(story, [
        "Wszystkie role pracują na wspólnej liście użytkowników. Restauracja jest przypisywana do zmiany przez kierownika lub administratora; pracownik nie wybiera ani nie zmienia restauracji podczas zgłaszania dyspozycji. Administrator może dodawać lokale, a kierownik i administrator mogą zakładać konta pracowników.",
        "Stan funkcji i wyników opisanych w pracy odpowiada przeglądowi kodu oraz sprawdzeniom wykonanym 1 grudnia 2026 r. Zrzuty interfejsu przedstawiają lokalnie uruchomioną aplikację i przykładowe rekordy demonstracyjne.",
    ])
    add_heading(story, "1.3. Problem i metodyka pracy", 2)
    add_paragraphs(story, [
        "Problem projektowy sformułowano następująco: jak zaprojektować aplikację internetową, która pozwala zespołowi restauracyjnemu planować i przeglądać zmiany w wielu lokalizacjach, uwzględniając odrębne uprawnienia oraz zgłaszaną przez pracowników dyspozycyjność? Praca nie zakłada testowania hipotezy statystycznej; jej celem jest rozwiązanie praktycznego problemu projektowo-implementacyjnego.",
        "Zastosowano podejście projektowo-implementacyjne. Obejmowało ono rozpoznanie potrzeb ról, zapis wymagań i ograniczeń, zaprojektowanie podziału klient–API oraz modelu danych, implementację wybranych przepływów, a następnie kontrolę działania poprzez przegląd kodu, uruchomienie systemu i sprawdzenia scenariuszy. Taki cykl analizy, projektowania, implementacji i oceny jest zgodny z ogólnymi procesami inżynierii oprogramowania opisywanymi w literaturze [1, 2]. Nie przeprowadzono badania użyteczności z udziałem reprezentatywnej grupy użytkowników ani pełnego testu wydajnościowego.",
    ])
    add_heading(story, "1.4. Struktura pracy", 2)
    add_paragraphs(story, [
        "Rozdział pierwszy przedstawia problem, cel, zakres, założenia i metodykę. Rozdział drugi omawia podstawy projektowe, technologie i architekturę. Rozdział trzeci opisuje role, wymagania i model danych, a rozdział czwarty — implementację. Rozdział piąty prezentuje interfejs, zaś szósty omawia integracje, ograniczenia i bezpieczeństwo. Rozdziały siódmy i dziesiąty dokumentują weryfikację, rozdział ósmy przedstawia szczegółowe scenariusze, a dziewiąty specyfikację API. Rozdział jedenasty dotyczy uruchamiania i utrzymania, dwunasty — ryzyka i priorytetów rozwoju, a trzynasty zawiera podsumowanie i dalsze kierunki prac. Załączniki uzupełniają opis o słowniki danych i pojęć oraz mapę kodu.",
    ])
    add_figure(story, screenshots["login"], "Rysunek 1. Ekran logowania aplikacji Grafik Pracy.")

    # 2. Technologie i architektura
    story.append(PageBreak())
    add_heading(story, "2. Technologie i architektura systemu")
    add_heading(story, "2.1. Podstawy projektowe i literatura", 2)
    add_paragraphs(story, [
        "Proces wytwarzania aplikacji uporządkowano wokół wymagań, projektu, implementacji i oceny, zamiast traktować kod jako jedyny rezultat. Podręczniki inżynierii oprogramowania omawiają znaczenie jawnych wymagań, iteracyjnego doskonalenia projektu i weryfikacji wyników [1, 2]. W niniejszym projekcie oznaczało to między innymi rozdzielenie funkcji istniejących od planowanych oraz jawne opisanie ograniczeń.",
        "Wybór architektury jest kompromisem pomiędzy wymaganiami jakościowymi, prostotą rozwiązania i możliwościami jego utrzymania [3]. Wzorce warstwowe i separacja odpowiedzialności z literatury dotyczącej aplikacji biznesowych stanowią kontekst dla wydzielenia interfejsu, API, logiki usług i warstwy persystencji [4]. Nie oznacza to pełnej implementacji konkretnego wzorca ani gwarancji gotowości produkcyjnej.",
        "Relacyjny model danych opiera się na encjach, kluczach i powiązaniach, które pozwalają utrzymać spójność rekordów [5]. API opisano jako interfejs zasobów korzystający ze standardowych metod HTTP; REST jest stylem architektonicznym, a nie samym formatem JSON [6]. Kolejne podrozdziały odnoszą te założenia do rzeczywistych technologii i kodu aplikacji.",
    ])
    add_heading(story, "2.2. Podział na klienta i API", 2)
    add_paragraphs(story, [
        "Warstwa prezentacji jest jednostronicową aplikacją (SPA) zbudowaną w React. Zmiana widoku, na przykład przejście z kalendarza do dyspozycji, odbywa się po stronie klienta za pomocą React Router. Interfejs komunikuje się z serwerem poprzez żądania HTTP i dane JSON; nie renderuje stron HTML dla każdej operacji.",
        "Backend utworzono w NestJS. Globalny prefiks API to /api, a aplikacja włącza walidację wejścia poprzez ValidationPipe. Kontrolery obsługują zasoby użytkowników, grafików, dyspozycji, restauracji, zgłoszeń i eksportu kalendarza. Logika zapisu oraz odczytu jest wydzielona do usług, które korzystają z PrismaService.",
        "W konfiguracji lokalnej Docker Compose uruchamia PostgreSQL, serwer backendowy oraz frontend serwowany przez Nginx. Kontenery ułatwiają powtarzalne uruchomienie komponentów, ale sama konteneryzacja nie oznacza wdrożenia do chmury ani gotowości produkcyjnej.",
    ])
    add_figure(story, architecture, "Rysunek 2. Schemat połączeń komponentów. Zestaw Docker Compose uruchamia lokalnie frontend, API i bazę danych.")
    add_heading(story, "2.3. Technologie użyte w projekcie", 2)
    add_paragraphs(story, [
        "Wybór frameworków i narzędzi zweryfikowano względem ich dokumentacji technicznej, która stanowi źródło informacji o użytych mechanizmach i konfiguracji [7–11].",
    ])
    story.append(make_table([
        ["Warstwa", "Technologia", "Zastosowanie"],
        ["Frontend", "React 18, TypeScript, Vite", "Widoki SPA, formularze i routing."],
        ["Style i serwowanie UI", "Tailwind CSS, Nginx", "Układ interfejsu i statyczne pliki aplikacji."],
        ["Backend", "Node.js, NestJS, TypeScript", "Kontrolery REST, usługi i walidacja."],
        ["Baza danych", "PostgreSQL 16", "Trwały zapis kont, restauracji, grafików i zgłoszeń."],
        ["Dostęp do danych", "Prisma ORM", "Modele, zapytania i klient bazy danych."],
        ["Uwierzytelnianie", "JWT, Passport, bcryptjs", "Token dostępu i porównanie skrótu hasła."],
        ["Uruchomienie", "Docker Compose", "Lokalne uruchomienie trzech usług i wolumenu bazy."],
    ], [92, 150, BODY_WIDTH - 242], styles_global))
    add_heading(story, "2.4. REST, JSON i obsługa danych", 2)
    add_paragraphs(story, [
        "API używa standardowych metod HTTP: GET do odczytu, POST do tworzenia, PATCH do aktualizacji wybranych pól oraz DELETE do usuwania. Przykładowo GET /api/schedules zwraca grafik zalogowanego pracownika, natomiast GET /api/schedules/all wymaga roli kierownika lub administratora. Żądania chronione dołączają token w nagłówku Authorization: Bearer. Rozróżnienie zasobów i metod nawiązuje do opisu architektury REST [6].",
        "DTO i globalna walidacja ograniczają akceptowane pola wejściowe. Dodatkowo warstwa serwisowa sprawdza właściciela dyspozycji przy aktualizacji i usuwaniu, aby pracownik modyfikował wyłącznie własne rekordy. Błędy API są zwracane jako odpowiedzi HTTP, a formularze prezentują komunikat zamiast udawać poprawne zapisanie.",
    ])
    add_heading(story, "2.5. Uwierzytelnianie i role", 2)
    add_paragraphs(story, [
        "Logowanie weryfikuje adres e-mail i hasło porównywane z zapisanym skrótem bcrypt. Po poprawnym logowaniu serwer tworzy token JWT zawierający identyfikator użytkownika, adres e-mail i rolę; czas ważności tokenu jest konfigurowalny. Guard uwierzytelniający weryfikuje token, a RolesGuard sprawdza wymagane role dla chronionych operacji. Format JWT jest zdefiniowany w RFC 7519 [12].",
        "Role są zdefiniowane w modelu Prisma jako ADMIN, MANAGER i EMPLOYEE. Ograniczenia występują po stronie API, nie tylko w nawigacji interfejsu: pracownik pobiera własny grafik, tworzenie i publikowanie zmian wymaga roli MANAGER lub ADMIN, a dodawanie restauracji jest dostępne wyłącznie dla ADMIN.",
    ])
    story.append(make_table([
        ["Rola", "Dostępne działania"],
        ["EMPLOYEE", "Podgląd własnego grafiku; tworzenie, edycja i usuwanie własnych dyspozycji; ustawienia konta i zgłoszenie problemu."],
        ["MANAGER", "Podgląd grafiku zespołu i dyspozycji; tworzenie, publikowanie i usuwanie zmian; tworzenie kont pracowników."],
        ["ADMIN", "Funkcje kierownika oraz dodawanie restauracji i przeglądanie zgłoszeń użytkowników."],
    ], [92, BODY_WIDTH - 92], styles_global))

    # 3. Wymagania i projekt danych
    story.append(PageBreak())
    add_heading(story, "3. Analiza wymagań i projekt danych")
    add_heading(story, "3.1. Aktorzy i scenariusze użycia", 2)
    add_paragraphs(story, [
        "Pracownik korzysta z kalendarza, aby sprawdzić opublikowane zmiany. W osobnym widoku podaje datę oraz godziny swojej dostępności; może później poprawić lub usunąć zgłoszenie. Informacja trafia do panelu kierownika i do kalendarza w czerwonym oznaczeniu.",
        "Kierownik przegląda dostępność zespołu, pogrupowaną według dni tygodnia, i może skorzystać z przycisku wypełniającego formularz zmiany danymi pracownika, datą i godzinami. Restaurację wybiera samodzielnie przed zapisem. Nowa zmiana ma status DRAFT, może zostać opublikowana albo usunięta.",
        "Administrator ma dodatkowy formularz tworzenia restauracji oraz listę zgłoszeń problemów użytkowników. Dodawanie pracownika wymaga podania danych i hasła początkowego spełniającego minimalną długość formularza.",
    ])
    add_heading(story, "3.2. Wymagania funkcjonalne", 2)
    story.append(make_table([
        ["ID", "Wymaganie", "Realizacja"],
        ["F-01", "Logowanie z podziałem na role.", "JWT w API; widoki i kontrolery z rolami."],
        ["F-02", "Tworzenie grafiku w wybranej restauracji.", "Formularz kierownika; rekord Schedule łączy pracownika i lokal."],
        ["F-03", "Publikacja lub usunięcie zmiany.", "Status DRAFT/PUBLISHED oraz chronione endpointy."],
        ["F-04", "Zgłaszanie dyspozycji przez pracownika.", "Formularz daty i godzin; pracownik edytuje i usuwa tylko własne wpisy."],
        ["F-05", "Kalendarz pracownika i zespołu.", "Miesięczny widok, filtr lokalu dla kierownika/admina, weekendy i święta."],
        ["F-06", "Eksport kalendarza.", "Endpoint ICS zwraca opublikowane zmiany pracownika."],
        ["F-07", "Ustawienia, pomoc i zgłoszenia.", "Tryb ciemny, wyciszenie, zmiana hasła, FAQ i formularz problemu."],
        ["F-08", "Zarządzanie lokalami.", "Tworzenie restauracji w panelu administratora."],
    ], [37, 183, BODY_WIDTH - 220], styles_global))
    add_heading(story, "3.3. Wymagania niefunkcjonalne", 2)
    add_paragraphs(story, [
        "System rozdziela prezentację, logikę biznesową i trwały zapis danych. Wymaga przeglądarki obsługującej nowoczesny JavaScript oraz środowiska Docker do uruchomienia lokalnego. Żądania chronione korzystają z tokenu JWT, a skróty haseł są liczone po stronie backendu.",
        "Interfejs stosuje układy responsywne, ale praca nie obejmuje testów użyteczności ani pomiarów dostępności WCAG. Aktualny projekt nie gwarantuje synchronizacji czasu rzeczywistego; po zapisaniu widoki odświeżają dane przez kolejne żądania HTTP.",
    ])
    add_heading(story, "3.4. Relacyjny model danych", 2)
    add_paragraphs(story, [
        "Model Prisma obejmuje sześć encji: User, Restaurant, Schedule, Availability, ShiftSwapRequest i SupportIssue. Relacje użytkownika z grafikami, dyspozycjami i zgłoszeniami problemów są zadeklarowane w schemacie. Schedule ma opcjonalne powiązanie z restauracją, aby zachować możliwość obsługi rekordu bez wskazanego lokalu. Przy projektowaniu relacji i kluczy wykorzystano podstawowe pojęcia modelowania relacyjnego opisane przez Elmasriego i Navathe [5].",
        "Model Availability zachowuje opcjonalne pole restaurantId w schemacie, lecz formularz pracownika ani aktualny serwis API nie przypisują restauracji do dyspozycji. Restaurację wybiera się przy planowaniu zmiany. Pola identyfikatorów w ShiftSwapRequest są zapisane jako ciągi; schemat nie deklaruje dla nich relacji Prisma.",
    ])
    add_figure(story, data_model, "Rysunek 3. Główne encje i relacje. Identyfikatory zamiany nie są relacjami zadeklarowanymi w schemacie; opcjonalne powiązanie dyspozycji z restauracją nie jest używane przez aktualne formularze.")
    add_figure(story, code_cards["schema"], "Rysunek 4. Fragment rzeczywistego schematu Prisma: enum ról i model użytkownika.")

    # 4. Implementacja
    story.append(PageBreak())
    add_heading(story, "4. Implementacja aplikacji")
    add_heading(story, "4.1. Organizacja kodu", 2)
    add_paragraphs(story, [
        "Kod klienta znajduje się w katalogu frontend/src. App.tsx definiuje nawigację oraz chronione trasy; komponent ProtectedRoute wymaga zalogowania i może ograniczać dostęp do wskazanych ról. Główne widoki obejmują Dashboard, ScheduleCalendar, EmployeeAvailability, ManagerPanel i SettingsPage.",
        "Backend podzielono na moduły NestJS. Kontrolery definiują ścieżki HTTP, serwisy realizują operacje na danych, a DTO określają wejście dla wybranych operacji. PrismaService udostępnia wygenerowanego klienta PostgreSQL. Konfiguracja uruchomienia jest opisana w docker-compose.yml i plikach Dockerfile.",
    ])
    add_heading(story, "4.2. Użytkownicy i autoryzacja", 2)
    add_paragraphs(story, [
        "Kontrolery stosują JwtAuthGuard i RolesGuard. Lista pracowników i tworzenie kont są dostępne dla kierownika oraz administratora. Ustawienia są przypisane do identyfikatora z tokenu, dzięki czemu użytkownik nie podaje w żądaniu identyfikatora konta, którego preferencje chce zmienić.",
        "Hasło można zmienić po podaniu aktualnego hasła. Backend sprawdza je przez bcrypt, a następnie zapisuje nowy skrót. W API listy grafiku zespołu zwracane są wybrane pola użytkownika, a nie cały rekord z hashem hasła.",
    ])
    add_figure(story, code_cards["users"], "Rysunek 5. Fragment kontrolera pokazujący dostęp do tworzenia użytkowników i ograniczenie listy zgłoszeń do administratora.")
    add_heading(story, "4.3. Tworzenie, publikowanie i usuwanie zmian", 2)
    add_paragraphs(story, [
        "Formularz kierownika wysyła identyfikator pracownika, restauracji, datę oraz przedział godzinowy do POST /api/schedules. Serwis zapisuje zmianę jako DRAFT. Publikacja aktualizuje status do PUBLISHED, a usuwanie wymaga roli MANAGER lub ADMIN i jest potwierdzane w interfejsie.",
        "Obecna kontrola konfliktu wyszukuje istniejący wpis tego samego pracownika dla tej samej restauracji i daty. Nie porównuje przedziałów czasowych i nie jest pełnym algorytmem wykrywania kolizji między dowolnymi restauracjami. Z tego powodu praca nie opisuje systemu jako rozwiązania gwarantującego brak wszystkich nakładających się zmian.",
    ])
    add_figure(story, code_cards["schedule"], "Rysunek 6. Fragment serwisu zapisujący restaurację i czas rozpoczęcia oraz zakończenia zmiany.")
    add_figure(story, screenshots["manager_shift"], "Rysunek 7. Formularz kierownika. Wybór restauracji należy do osoby planującej grafik.")
    add_heading(story, "4.4. Dyspozycje pracownika", 2)
    add_paragraphs(story, [
        "Pracownik zapisuje dyspozycję dla daty dzisiejszej lub przyszłej oraz podaje godziny w formacie 24-godzinnym HH:MM. API identyfikuje autora na podstawie JWT. Edycja i usunięcie ograniczają zapytanie do pary identyfikator dyspozycji–identyfikator użytkownika; brak pasującego wpisu daje odpowiedź 404.",
        "Dyspozycja nie tworzy zmiany automatycznie. Kierownik widzi zgłoszenia w panelu, może przenieść dane do formularza zmiany, sprawdzić restaurację i samodzielnie zatwierdzić utworzenie grafiku.",
    ])
    add_figure(story, code_cards["availability"], "Rysunek 8. Fragment serwisu ograniczający edycję i usuwanie dyspozycji do jej właściciela.")
    add_figure(story, screenshots["availability"], "Rysunek 9. Formularz dyspozycji i lista własnych zgłoszonych terminów.")

    # 5. Funkcje i obrazy
    story.append(PageBreak())
    add_heading(story, "5. Funkcje interfejsu i przykłady działania")
    add_heading(story, "5.1. Kalendarz pracownika i kierownika", 2)
    add_paragraphs(story, [
        "Kalendarz pracownika pobiera jego własne zmiany i dyspozycje. Kalendarz kierownika i administratora prezentuje dane zespołu oraz filtr restauracji. Zmiany mają widoczną nazwę pracownika, restaurację i godziny; dyspozycje są odróżnione czerwonym oznaczeniem.",
        "Soboty i niedziele otrzymują oddzielne obramowanie. Funkcja świąt wyznacza daty stałe oraz ruchome, w tym Wielkanoc i dni zależne od jej daty. Zestaw zawiera również Wigilię, zgodnie z implementacją widoku.",
    ])
    add_figure(story, screenshots["employee_calendar"], "Rysunek 10. Miesięczny kalendarz pracownika z widoczną dyspozycją oznaczoną kolorem czerwonym.")
    add_figure(story, screenshots["manager_calendar"], "Rysunek 11. Kalendarz zespołu: zmiany, filtr restauracji, weekendy oraz święto.")
    add_figure(story, screenshots["manager_holidays"], "Rysunek 12. Widok grudniowy z oznaczeniem Wigilii i świąt Bożego Narodzenia.")
    add_heading(story, "5.2. Panel zespołu i restauracje", 2)
    add_paragraphs(story, [
        "Panel zespołu łączy formularze dodawania pracownika i planowania zmiany z listą zmian, wnioskami o zamianę oraz dyspozycjami pogrupowanymi według dni tygodnia. Przy zmianie roboczej kierownik widzi działania „Opublikuj” i „Usuń”; przy zmianie opublikowanej dostępne jest usuwanie po potwierdzeniu.",
        "Formularz dodawania restauracji jest prezentowany tylko administratorowi. Kierownik wybiera lokal istniejący w systemie, ale nie może tworzyć nowej restauracji. Wspólna lista pracowników może być planowana w różnych lokalach.",
    ])
    add_figure(story, screenshots["manager_panel"], "Rysunek 13. Górna część panelu zespołu z formularzem dodawania pracownika.")
    add_figure(story, screenshots["admin_panel"], "Rysunek 14. Panel administratora z formularzem dodawania restauracji.")
    add_heading(story, "5.3. Preferencje, bezpieczeństwo konta i pomoc", 2)
    add_paragraphs(story, [
        "Tryb ciemny jest zapamiętywany lokalnie na urządzeniu dla danego konta. Wyciszenie powiadomień jest przechowywane w bazie i sprawdzane przed wysłaniem powiadomienia z procesu zamiany. Formularz zmiany hasła wymaga hasła aktualnego i zgodności nowego hasła z powtórzeniem.",
        "Formularz problemu zapisuje temat i opis w bazie. Administrator może przeglądać listę zgłoszeń. Widok pomocy zawiera odpowiedzi na pytania o grafik, dyspozycję i zgłaszanie problemu. Nie ma w nim kompletnego procesu obsługi i zamykania zgłoszenia.",
    ])
    add_figure(story, screenshots["settings"], "Rysunek 15. Preferencje konta: tryb ciemny i wyciszenie powiadomień.")
    add_figure(story, screenshots["settings_dark"], "Rysunek 16. Ten sam obszar ustawień w trybie ciemnym.")
    add_figure(story, screenshots["settings_help"], "Rysunek 17. Formularz zgłoszenia problemu i sekcja pomocy.")

    # 6. Integracja i ograniczenia
    story.append(PageBreak())
    add_heading(story, "6. Integracje, ograniczenia i bezpieczeństwo")
    add_heading(story, "6.1. Eksport iCalendar", 2)
    add_paragraphs(story, [
        "Endpoint /api/calendar/ics generuje plik iCalendar dla użytkownika. Do eksportu trafiają tylko zmiany o statusie PUBLISHED. Wydarzenia zawierają datę i godziny zmiany, identyfikator UID oraz strefę Europe/Warsaw; jeżeli godzina zakończenia nie jest późniejsza niż rozpoczęcia, koniec wydarzenia przypada kolejnego dnia. Format eksportu odnosi się do specyfikacji iCalendar RFC 5545 [13].",
        "Format iCalendar ułatwia import wpisów do zewnętrznych aplikacji kalendarzowych. Weryfikacja potwierdziła, że eksport zawiera godziny, a nie wyłącznie całodniowy wpis. Sam endpoint nie synchronizuje zmian zwrotnie z zewnętrznym kalendarzem.",
    ])
    add_figure(story, code_cards["ics"], "Rysunek 18. Fragment obsługi strefy czasowej i formatowania dat w eksporcie iCalendar.")
    add_heading(story, "6.2. Elementy nieukończone i świadomie niewskazywane jako gotowe", 2)
    story.append(make_table([
        ["Obszar", "Stan faktyczny"],
        ["Wdrożenie", "Lokalny Docker Compose; brak potwierdzonego wdrożenia produkcyjnego w chmurze."],
        ["Poczta", "Kod obsługuje opcjonalne SMTP, ale adres odbiorcy powiadomienia jest placeholderem; nie potwierdzono produkcyjnej wysyłki."],
        ["Zamiany zmian", "Istnieją modele i API utworzenia oraz akceptacji. Interfejs nie zapewnia pełnego przepływu akceptacji/odrzucenia dla wszystkich ról."],
        ["Kolizje grafików", "Sprawdzenie ogranicza się do pracownika, lokalu i daty; nie stanowi kompletnej kontroli nakładających się przedziałów."],
        ["Migracje", "Schemat jest aktualizowany przez Prisma db push w środowisku kontenera; projekt nie utrzymuje historii migracji Prisma."],
        ["Reguły kadrowe", "Aplikacja nie liczy nadgodzin, odpoczynku dobowego, wynagrodzeń ani zgodności grafiku z prawem pracy."],
    ], [116, BODY_WIDTH - 116], styles_global))
    add_heading(story, "6.3. Zasady bezpieczeństwa i przygotowanie do wdrożenia", 2)
    add_paragraphs(story, [
        "Dostęp do API jest kontrolowany przez JWT i role, a modyfikacje dyspozycji dodatkowo sprawdzają właściciela rekordu. Dane uwierzytelniające nie są dołączane do odpowiedzi zespołowego grafiku. Hasła są przechowywane jako skróty bcrypt, nie w postaci jawnej.",
        "Konfiguracja demonstracyjna Docker Compose zawiera wartości przeznaczone do uruchomienia lokalnego. Przed wdrożeniem publicznym należy ustawić unikalne sekrety, zabezpieczyć bazę i transmisję, skonfigurować właściwy serwer SMTP, politykę kopii zapasowych, monitoring oraz proces aktualizacji schematu. W niniejszej pracy nie deklaruje się wykonania tych czynności.",
    ])

    # 7. Weryfikacja
    story.append(PageBreak())
    add_heading(story, "7. Weryfikacja działania")
    add_heading(story, "7.1. Zakres kontroli", 2)
    add_paragraphs(story, [
        "Weryfikacja obejmowała zbudowanie backendu i frontendu przez Docker Compose, ręczne sprawdzenie głównych widoków w przeglądarce oraz kontrolne operacje API. Nie jest to raport z pełnej automatycznej regresji ani testów obciążeniowych. Tabela rozróżnia sprawdzenia wykonane od zakresów, które pozostają poza weryfikacją.",
    ])
    story.append(make_table([
        ["Kontrola", "Metoda", "Wynik"],
        ["Build klienta i serwera", "Docker Compose build dla backendu i frontendu.", "Zakończony pomyślnie."],
        ["Tworzenie i publikacja zmiany", "Kontrolna operacja API z przypisaniem restauracji; publikacja i późniejsze usunięcie wpisu testowego.", "Potwierdzono zapis lokalu, status publikacji i usunięcie danych testowych."],
        ["Odpowiedź grafiku zespołu", "Sprawdzenie kształtu JSON po stronie managera.", "Odpowiedź nie zawierała passwordHash."],
        ["Eksport ICS", "Sprawdzenie daty i godzin wydarzenia w pliku.", "Potwierdzono godziny lokalne i strefę Europe/Warsaw."],
        ["Dostęp do panelu", "Próba otwarcia /manager jako pracownik.", "Użytkownik EMPLOYEE nie uzyskał dostępu do panelu."],
        ["Ustawienia konta", "Ręczne sprawdzenie trybu ciemnego, wyciszenia, zmiany hasła i formularza zgłoszenia; dane testowe odtworzono/usunięto.", "Główne operacje ustawień działały w zakresie sprawdzenia."],
        ["UI kalendarza i dyspozycji", "Odczyt widoków pracownika i kierownika na działającej aplikacji.", "Potwierdzono dyspozycje, weekendy, święta i wybór restauracji przez kierownika."],
    ], [115, 212, BODY_WIDTH - 327], styles_global))
    add_heading(story, "7.2. Ograniczenia testów", 2)
    add_paragraphs(story, [
        "Nie wykonano pełnego audytu bezpieczeństwa, testów wydajnościowych, testów obciążenia ani macierzy przeglądarek i urządzeń. Wynik budowania nie dowodzi poprawności wszystkich scenariuszy biznesowych. Szczególnie proces zamiany zmian i reguły kolizji wymagają dalszych testów i dopracowania.",
        "Podczas kontroli wykonano tymczasowe operacje na danych demonstracyjnych; testową zmianę i zgłoszenie usunięto, a preferencje oraz hasło przywrócono. Zrzuty w pracy dokumentują widoki aplikacji, nie stanowią samodzielnego dowodu działania wszystkich endpointów.",
    ])

    # 8. Szczegółowe scenariusze użytkownika
    story.append(PageBreak())
    add_heading(story, "8. Szczegółowe scenariusze użytkownika")
    add_paragraphs(story, [
        "Poniższe scenariusze opisują kolejność działań z perspektywy trzech ról. Mają charakter instrukcji obsługi aktualnego interfejsu; nie opisują funkcji, których nie ma w aplikacji. Nazwy przycisków mogą się nieznacznie różnić po zmianie warstwy prezentacji, natomiast uprawnienia wynikają z kontrolerów API.",
    ])
    add_heading(story, "8.1. Pracownik: logowanie i sprawdzenie grafiku", 2)
    add_paragraphs(story, [
        "Pracownik otwiera adres lokalny aplikacji w przeglądarce i przechodzi do formularza logowania. Po podaniu adresu e-mail i hasła klient wysyła żądanie POST /api/auth/login. W przypadku powodzenia zapisuje token sesji, rolę i identyfikator użytkownika, a następnie udostępnia widoki dozwolone dla konta EMPLOYEE. Hasła demonstracyjne nie są częścią niniejszej pracy.",
        "Aby sprawdzić grafik, pracownik wybiera pozycję „Kalendarz”. Widok pokazuje miesiąc, umożliwia przechodzenie do sąsiednich miesięcy i powrót do bieżącej daty. Karty zmian zawierają godziny, lokalizację i status zwrócony przez API. Widok jest osobisty: żądanie grafiku jest powiązane z identyfikatorem odczytanym z tokenu, a nie z parametrem podanym w przeglądarce.",
        "Dyspozycję pracownik składa z menu „Dyspozycja”. W formularzu wskazuje dzień bieżący lub przyszły i wpisuje godziny od–do w formacie 24-godzinnym. Restauracja nie jest polem formularza. Zgłoszenie jest sugestią dostępności, nie gotową zmianą i nie powoduje automatycznego wpisania użytkownika do grafiku.",
        "W sekcji zgłoszonych terminów pracownik może otworzyć istniejący wpis do edycji albo wybrać usuwanie. Interfejs pyta o potwierdzenie przed usunięciem. Po poprawnym zapisie lista jest ponownie pobierana lub aktualizowana; w przypadku błędu użytkownik otrzymuje komunikat. Backend dodatkowo ogranicza aktualizację i usuwanie do właściciela rekordu.",
    ])
    story.append(make_table([
        ["Krok", "Działanie", "Oczekiwany rezultat"],
        ["1", "Zalogować się na konto pracownika.", "Wyświetla się rola EMPLOYEE i menu pracownika."],
        ["2", "Otworzyć kalendarz i wybrać miesiąc.", "Widoczne są dane własnego grafiku."],
        ["3", "Przejść do formularza dyspozycji.", "Dostępne są data oraz pola godzin HH:MM; brak wyboru restauracji."],
        ["4", "Zapisać lub poprawić termin.", "Zgłoszenie pojawia się na liście i w widoku kierownika."],
        ["5", "Otworzyć ustawienia.", "Można zmienić preferencje, hasło lub zgłosić problem."],
    ], [42, 188, BODY_WIDTH - 230], styles_global))
    add_heading(story, "8.2. Pracownik: preferencje i zgłoszenie problemu", 2)
    add_paragraphs(story, [
        "W ustawieniach przełącznik trybu ciemnego zmienia prezentację interfejsu; preferencja jest zachowywana lokalnie dla konta na urządzeniu. Wyciszenie powiadomień jest zapisane w bazie użytkowników i odczytywane przez backend przed wykonaniem wysyłki powiadomienia w procesie zamiany zmian.",
        "Zmiana hasła wymaga podania hasła aktualnego, nowego i jego powtórzenia. Klient sprawdza zgodność dwóch pól nowego hasła, natomiast serwer porównuje aktualne hasło ze skrótem zapisanym w bazie i oblicza skrót nowej wartości. Formularz problemu wymaga tematu i opisu; zapisany rekord może następnie odczytać administrator.",
        "Sekcja pomocy ma formę krótkiego FAQ. Odpowiada na pytania o położenie grafiku, zgłaszanie dostępności i wysyłanie problemu. Nie zastępuje instrukcji kadrowej ani centrum kontaktowego z obsługą statusów zgłoszeń.",
    ])
    add_heading(story, "8.3. Kierownik: planowanie zmiany", 2)
    add_paragraphs(story, [
        "Kierownik przechodzi do „Panelu zespołu”. Zestaw widoków pobiera listę pracowników, restauracji, grafików, dyspozycji oraz wniosków. Aby utworzyć zmianę, wybiera pracownika i restaurację, wskazuje datę oraz godziny od–do, po czym wysyła formularz. Pola czasu walidowane są wzorcem 24-godzinnym HH:MM.",
        "Zapisana zmiana otrzymuje status DRAFT. Kierownik może sprawdzić wpis na liście grafików, opublikować go albo usunąć. Publikacja zmienia status na PUBLISHED; usunięcie wymaga potwierdzenia. Opublikowane zmiany nie są niezmienne — panel udostępnia ich usuwanie zgodnie z uprawnieniami.",
        "Panel pokazuje dyspozycje pogrupowane w poniedziałek–niedzielę. Przycisk „Zaplanuj zmianę” kopiuje do formularza pracownika, datę i godziny wskazane w dyspozycji. Kierownik nadal musi sprawdzić termin, wybrać restaurację i wysłać formularz; skrót nie tworzy ani nie publikuje zmiany samodzielnie.",
        "Kalendarz zespołu umożliwia wybór restauracji z listy i porównanie zmian w układzie miesięcznym. Weekend oraz polskie święta otrzymują odrębne oznaczenia. Dyspozycje są widoczne na czerwono, dzięki czemu nie są mylone z potwierdzonymi zmianami.",
    ])
    story.append(make_table([
        ["Pole formularza zmiany", "Źródło lub reguła"],
        ["Pracownik", "Wybór z listy użytkowników o roli EMPLOYEE."],
        ["Restauracja", "Wybór kierownika z listy restauracji dostępnych w API."],
        ["Data", "Dzień wskazany przez kierownika albo skopiowany z dyspozycji."],
        ["Godziny", "Wartości HH:MM; zmiana może przechodzić przez północ."],
        ["Status po zapisie", "DRAFT; publikacja jest osobną czynnością."],
    ], [145, BODY_WIDTH - 145], styles_global))
    add_heading(story, "8.4. Administrator: lokale i zgłoszenia", 2)
    add_paragraphs(story, [
        "Administrator korzysta z tych samych podstawowych funkcji panelu co kierownik. Dodatkowo widzi formularz „Dodaj restaurację”; zapis jest dostępny wyłącznie z rolą ADMIN. Po utworzeniu lokalu kierownik może wybrać go w formularzu zmiany i filtrze kalendarza.",
        "Lista zgłoszeń użytkowników w ustawieniach jest przeznaczona dla administratora. Rekord zawiera temat, opis, datę utworzenia i dane autora. W aktualnej wersji widok umożliwia przegląd, ale nie realizuje pełnego procesu przypisania odpowiedzialnej osoby, odpowiedzi i zamknięcia zgłoszenia.",
    ])

    # 9. Szczegółowa specyfikacja API
    story.append(PageBreak())
    add_heading(story, "9. Szczegółowa specyfikacja API")
    add_heading(story, "9.1. Konwencje komunikacji", 2)
    add_paragraphs(story, [
        "Wszystkie ścieżki backendu mają wspólny prefiks /api. Frontend kieruje ruch /api/ przez Nginx do serwera NestJS; żądania i odpowiedzi dla większości zasobów są kodowane jako JSON. Wyjątkiem jest eksport kalendarza, który zwraca treść text/calendar i nagłówek pobierania pliku.",
        "Kontrolery chronione wykorzystują JwtAuthGuard. Gdy endpoint wymaga roli, RolesGuard porównuje rolę z tokenu z listą dozwoloną przez dekorator @Roles. Samo ukrycie linku w interfejsie nie jest granicą bezpieczeństwa — zabezpieczenie działa również po stronie API.",
        "Identyfikator użytkownika w operacjach osobistych pobierany jest z kontekstu uwierzytelnionego żądania. Dla pracownika lista grafiku i dyspozycji jest zatem ograniczona do jego konta. Kierownik i administrator pobierają odpowiednio szerszy zakres tam, gdzie kontroler na to pozwala.",
    ])
    add_heading(story, "9.2. Uwierzytelnianie, grafiki i dyspozycje", 2)
    story.append(make_table([
        ["Metoda i ścieżka", "Dostęp", "Znaczenie"],
        ["POST /api/auth/login", "Publiczny", "Weryfikuje dane logowania; zwraca token i bezpieczny opis użytkownika."],
        ["GET /api/schedules", "JWT", "Zwraca grafik użytkownika z tokenu."],
        ["GET /api/schedules/all", "MANAGER, ADMIN", "Zwraca grafik zespołu wraz z wybranymi polami użytkownika i restauracją."],
        ["POST /api/schedules", "MANAGER, ADMIN", "Tworzy zmianę; wejście obejmuje userId, restaurantId, date, startTime i endTime."],
        ["PATCH /api/schedules/:id/publish", "MANAGER, ADMIN", "Zmienia status wskazanej zmiany na PUBLISHED."],
        ["DELETE /api/schedules/:id", "MANAGER, ADMIN", "Usuwa wskazaną zmianę."],
        ["GET /api/availabilities", "JWT", "Pracownik otrzymuje własne wpisy, manager/admin — listę zespołu."],
        ["POST /api/availabilities", "EMPLOYEE", "Tworzy dyspozycję z datą i godzinami; autor wynika z JWT."],
        ["PATCH /api/availabilities/:id", "EMPLOYEE", "Aktualizuje tylko wpis o podanym ID należący do autora."],
        ["DELETE /api/availabilities/:id", "EMPLOYEE", "Usuwa tylko wpis o podanym ID należący do autora."],
    ], [190, 86, BODY_WIDTH - 276], styles_global))
    add_heading(story, "9.3. Użytkownicy, restauracje, zgłoszenia i kalendarz", 2)
    story.append(make_table([
        ["Metoda i ścieżka", "Dostęp", "Znaczenie"],
        ["GET /api/users/employees", "MANAGER, ADMIN", "Lista pracowników w minimalnym kształcie potrzebnym do planowania."],
        ["POST /api/users", "MANAGER, ADMIN", "Tworzy konto pracownika z hasłem początkowym."],
        ["GET/PATCH /api/users/me/preferences", "JWT", "Odczyt i aktualizacja wyciszenia powiadomień własnego konta."],
        ["PATCH /api/users/me/password", "JWT", "Weryfikuje hasło aktualne i zapisuje nowy skrót."],
        ["POST /api/users/me/support-issues", "JWT", "Zapisuje temat i opis zgłoszenia użytkownika."],
        ["GET /api/users/support-issues", "ADMIN", "Udostępnia administratorowi listę zgłoszeń."],
        ["GET /api/restaurants", "MANAGER, ADMIN", "Zwraca lokale dostępne przy planowaniu i filtrowaniu."],
        ["POST /api/restaurants", "ADMIN", "Tworzy restaurację."],
        ["GET /api/calendar/ics", "JWT", "Zwraca plik ICS z opublikowanymi zmianami użytkownika."],
    ], [190, 86, BODY_WIDTH - 276], styles_global))
    add_heading(story, "9.4. Endpointy zamian zmian i granice procesu", 2)
    story.append(make_table([
        ["Metoda i ścieżka", "Dostęp", "Znaczenie i ograniczenie"],
        ["POST /api/shift-swaps", "EMPLOYEE, MANAGER, ADMIN", "Zapisuje requesterId z JWT, scheduleId i targetUserId z DTO."],
        ["GET /api/shift-swaps", "MANAGER, ADMIN", "Zwraca wnioski uporządkowane od najnowszych."],
        ["POST /api/shift-swaps/approve", "MANAGER, ADMIN", "Przypisuje zmianę do targetUserId i aktualizuje status na APPROVED."],
    ], [190, 112, BODY_WIDTH - 302], styles_global))
    add_paragraphs(story, [
        "Akceptacja jest wykonywana w transakcji obejmującej zmianę przypisania grafiku i aktualizację wniosku. Zwrócenie odpowiedzi po tej operacji nie jest równoznaczne z kompletnym procesem biznesowym: panel nie zapewnia pełnego odrzucania, prowadzenia korespondencji ani rozstrzygania wszystkich konfliktów. Powiadomienie jest wywoływane po akceptacji, lecz obecna konfiguracja adresata nie stanowi działającej wysyłki produkcyjnej.",
    ])
    add_heading(story, "9.5. Przykładowy przepływ żądania", 2)
    story.append(make_table([
        ["Etap", "Komponent", "Odpowiedzialność"],
        ["1", "Przeglądarka / React", "Pobiera token z sesji i wysyła żądanie z nagłówkiem Authorization."],
        ["2", "Nginx", "Przekazuje ścieżki /api/ do kontenera backendu."],
        ["3", "JwtAuthGuard", "Weryfikuje podpis i ważność tokenu; odrzuca brak poprawnego uwierzytelnienia."],
        ["4", "RolesGuard / kontroler", "Weryfikuje rolę i przekazuje dane do odpowiedniej metody."],
        ["5", "Serwis domenowy", "Stosuje reguły operacji, np. ograniczenie modyfikacji dyspozycji do właściciela."],
        ["6", "Prisma / PostgreSQL", "Odczytuje lub zapisuje trwały rekord i zwraca wynik do API."],
        ["7", "React", "Aktualizuje widok albo pokazuje jawny komunikat błędu."],
    ], [45, 122, BODY_WIDTH - 167], styles_global))

    # 10. Szczegółowy plan weryfikacji
    story.append(PageBreak())
    add_heading(story, "10. Szczegółowy plan weryfikacji")
    add_heading(story, "10.1. Zasady i poziomy testowania", 2)
    add_paragraphs(story, [
        "Weryfikacja łączy sprawdzenie kompilacji, przegląd kodu, kontrolne wywołania API i ręczne przejście przez widoki aplikacji. Dla raportowanych wyników ważne jest rozdzielenie trzech kategorii: test wykonany i zakończony pomyślnie, zachowanie ocenione przez analizę kodu lub widoku oraz scenariusz, którego wykonanie pozostaje do przyszłych prac.",
        "Build potwierdza, że aktualne źródła można skompilować w skonfigurowanym kontenerze. Nie potwierdza samodzielnie poprawności danych, uprawnień, czasu lokalnego ani zachowania po błędzie. Kontrolne operacje API uzupełniają go o weryfikację wybranych rezultatów, ale nie zastępują automatycznych testów jednostkowych i end-to-end.",
    ])
    add_heading(story, "10.2. Rejestr sprawdzeń wykonanych", 2)
    story.append(make_table([
        ["ID", "Scenariusz", "Weryfikacja i wynik"],
        ["V-01", "Kompilacja backendu i frontendu.", "Build przez Docker Compose zakończył się pomyślnie."],
        ["V-02", "Utworzenie zmiany z lokalem.", "Kontrolne żądanie API zapisało restaurantId; rekord testowy został później usunięty."],
        ["V-03", "Ochrona danych w grafiku zespołu.", "Sprawdzona odpowiedź kierownika nie zawierała passwordHash."],
        ["V-04", "Publikacja zmiany.", "Kontrolny wpis zmienił status na PUBLISHED."],
        ["V-05", "Eksport ICS.", "Odpowiedź zawierała datę, godziny i Europe/Warsaw; sprawdzono zmianę kończącą się następnego dnia."],
        ["V-06", "Dostęp EMPLOYEE do /manager.", "Ręczna próba w przeglądarce nie udostępniła panelu kierownika."],
        ["V-07", "Ustawienia konta.", "Sprawdzono zmianę trybu, wyciszenie, zmianę hasła oraz zapis zgłoszenia; stan testowy przywrócono."],
        ["V-08", "Widoki pracownika i kierownika.", "Sprawdzono ekran logowania, kalendarze, dyspozycję, panel zespołu i ustawienia."],
    ], [40, 170, BODY_WIDTH - 210], styles_global))
    add_heading(story, "10.3. Przypadki wymagające dalszego wykonania", 2)
    story.append(make_table([
        ["ID", "Przypadek", "Dlaczego nie oznaczono jako zaliczony"],
        ["N-01", "Pracownik próbuje edytować cudzą dyspozycję przez API.", "Kod ogranicza zapytanie do właściciela; negatywny test integracyjny nie był wykonywany."],
        ["N-02", "Dwie zmiany nachodzą na siebie w godzinach.", "Aktualna reguła nie porównuje przedziałów czasu; wymaga rozszerzenia i testu."],
        ["N-03", "Wysłanie wiadomości przez SMTP do użytkownika.", "Nie skonfigurowano ani nie zweryfikowano produkcyjnego adresata i SMTP."],
        ["N-04", "Odrzucenie wniosku o zamianę.", "W aktualnym API nie ma endpointu odrzucającego; scenariusz nie może być zaliczony."],
        ["N-05", "Dodanie restauracji i zgłoszenia w pełnym scenariuszu e2e.", "Obrazy dokumentują formularze, ale nie wykonano całego automatycznego przepływu."],
        ["N-06", "Test obciążenia i wielu użytkowników jednocześnie.", "Nie przeprowadzono pomiarów wydajności ani testów współbieżności."],
    ], [40, 195, BODY_WIDTH - 235], styles_global))
    add_heading(story, "10.4. Macierz zgodności wymagań z realizacją", 2)
    story.append(make_table([
        ["Wymaganie", "Miejsce realizacji", "Status w pracy"],
        ["Logowanie i role", "AuthModule, JwtAuthGuard, RolesGuard, ProtectedRoute.", "Zaimplementowane; kontrola dostępu sprawdzona dla panelu."],
        ["Grafik wielu restauracji", "Schedule, Restaurant, ManagerPanel, ScheduleCalendar.", "Zaimplementowane; szczegółowa walidacja kolizji ograniczona."],
        ["Dyspozycje", "Availability, EmployeeAvailability, AvailabilitiesService.", "Zaimplementowane; autor pobierany z JWT."],
        ["Publikowanie/usuwanie", "SchedulesController i panel kierownika.", "Zaimplementowane i sprawdzone na danych kontrolnych."],
        ["Kalendarz i święta", "ScheduleCalendar.", "Zaimplementowane; pokazane na zrzutach."],
        ["Eksport ICS", "CalendarController i CalendarService.", "Zaimplementowane i sprawdzone."],
        ["Ustawienia i zgłoszenia", "UsersController, UsersService, SettingsPage.", "Zaimplementowane w zweryfikowanym zakresie."],
        ["Zamiany i e-mail", "ShiftSwapsModule, NotificationsService.", "Częściowe; bez pełnego procesu i produkcyjnego SMTP."],
    ], [110, 210, BODY_WIDTH - 320], styles_global))

    # 11. Uruchomienie, eksploatacja i utrzymanie
    story.append(PageBreak())
    add_heading(story, "11. Uruchomienie, eksploatacja i utrzymanie")
    add_heading(story, "11.1. Lokalny zestaw usług", 2)
    add_paragraphs(story, [
        "Repozytorium zawiera trzy usługi w pliku docker-compose.yml. PostgreSQL udostępnia port 5432 i zapisuje dane w nazwanym wolumenie. Backend NestJS udostępnia port 3000, łączy się z bazą po nazwie usługi w sieci Compose i korzysta z konfiguracji JWT. Frontend jest budowany jako statyczna aplikacja serwowana przez Nginx na porcie 5173.",
        "Nginx obsługuje dwa rodzaje żądań: pliki klienta React oraz prefiks /api/, który przekazuje do backendu. Dzięki temu przeglądarka używa jednego publicznego originu lokalnego, a kod klienta wywołuje API przez względną ścieżkę.",
    ])
    story.append(make_table([
        ["Usługa", "Rola", "Port lokalny", "Trwałość"],
        ["postgres", "Relacyjna baza danych.", "5432", "Nazwany wolumen postgres_data."],
        ["backend", "NestJS REST API i warstwa Prisma.", "3000", "Dane zapisuje w PostgreSQL."],
        ["frontend", "Statyczny React SPA i proxy /api/.", "5173", "Pliki są częścią obrazu kontenera."],
    ], [90, 180, 85, BODY_WIDTH - 355], styles_global))
    add_heading(story, "11.2. Uruchomienie demonstracyjne", 2)
    add_paragraphs(story, [
        "Poniższa procedura opisuje lokalny scenariusz z katalogu głównego projektu. Nie wymaga ręcznego uruchamiania usług w innej kolejności; polecenie Compose buduje brakujące obrazy i uruchamia zależności.",
    ])
    story.append(make_table([
        ["Krok", "Polecenie lub czynność", "Kontrola"],
        ["1", "Otworzyć PowerShell w katalogu repozytorium.", "Plik docker-compose.yml znajduje się w bieżącym katalogu."],
        ["2", "Wykonać: docker compose up --build", "Usługi są budowane i uruchamiane; śledzić komunikaty startowe."],
        ["3", "Sprawdzić: docker compose ps", "Kontenery powinny mieć stan działający."],
        ["4", "Otworzyć http://localhost:5173", "Powinna wyświetlić się strona logowania."],
        ["5", "Zatrzymać: docker compose down", "Kontenery są zatrzymane; nazwany wolumen pozostaje."],
    ], [40, 220, BODY_WIDTH - 260], styles_global))
    add_paragraphs(story, [
        "Pierwsze uruchomienie może trwać dłużej ze względu na budowanie obrazów. Sama deklaracja depends_on nie jest testem gotowości bazy do przyjmowania połączeń; po starcie należy sprawdzić logi usług i odświeżyć stronę dopiero po uruchomieniu backendu. Polecenia usuwające wolumen bazy nie są częścią zwykłego zatrzymywania i mogą skasować utrwalone dane.",
    ])
    add_heading(story, "11.3. Inicjalizacja i utrzymanie bazy", 2)
    add_paragraphs(story, [
        "Prisma generuje klienta na podstawie schematu backend/prisma/schema.prisma. Aktualny projekt synchronizuje schemat przez prisma db push; nie przechowuje historii wersjonowanych migracji. To upraszcza rozwój lokalny, ale utrudnia kontrolowane odtwarzanie kolejnych wersji na wielu środowiskach.",
        "Skrypt seed tworzy lub uzupełnia dane demonstracyjne i zachowuje istniejące rekordy zamiast czyścić bazę przy każdym uruchomieniu. Dla bezpiecznego utrzymania środowiska należy wykonywać kopie zapasowe, rejestrować zmiany schematu, testować odtworzenie kopii i oddzielić konfigurację demonstracyjną od produkcyjnej.",
        "W razie przejściowego błędu po restarcie usług należy sprawdzić status kontenerów, komunikaty backendu i dostępność PostgreSQL. Ponieważ frontend przekazuje /api/ przez Nginx, błąd API może być widoczny jako odpowiedź 502, mimo że pliki statyczne strony są dostępne.",
    ])
    add_heading(story, "11.4. Wymagania przed wdrożeniem publicznym", 2)
    story.append(make_table([
        ["Obszar", "Wymagane działanie przed wdrożeniem"],
        ["Sekrety", "Zastąpić wartości demonstracyjne unikalnymi sekretami zarządzanymi poza repozytorium."],
        ["Transport", "Włączyć HTTPS i ograniczyć dostęp do usług bazy danych."],
        ["Dane", "Opracować migracje, politykę backupu, retencję i test odtworzenia."],
        ["Poczta", "Ustawić realny adres odbiorcy, poświadczenia SMTP i test dostarczenia."],
        ["Monitorowanie", "Dodać health checks, centralne logi i alarmy błędów."],
        ["Testy", "Rozszerzyć testy jednostkowe, integracyjne, e2e, bezpieczeństwa i obciążenia."],
        ["Zgodność", "Zweryfikować politykę prywatności, przechowywanie danych i wymagania kadrowe."],
    ], [100, BODY_WIDTH - 100], styles_global))

    # 12. Analiza ryzyka i dalszy rozwój
    story.append(PageBreak())
    add_heading(story, "12. Analiza ryzyka i priorytety rozwoju")
    add_paragraphs(story, [
        "Ocena ryzyka służy wyznaczeniu kolejności dalszych prac, a nie deklaracji formalnego audytu. Poziom określono jakościowo na podstawie wpływu możliwego błędu na poprawność grafiku, poufność danych i ciągłość działania.",
    ])
    story.append(make_table([
        ["Ryzyko", "Skutek", "Priorytet", "Ograniczenie"],
        ["Niewykryta kolizja godzinowa.", "Pracownik może otrzymać sprzeczne zmiany.", "Wysoki", "Porównywać przedziały czasu, uwzględnić noc i reguły lokalu; testy graniczne."],
        ["Domyślne sekrety lokalne użyte publicznie.", "Nieuprawnione logowanie lub dostęp do danych.", "Wysoki", "Sekrety środowiskowe, rotacja kluczy, oddzielne konfiguracje."],
        ["Brak historii migracji.", "Trudno odtworzyć i przeprowadzić zmianę schematu.", "Wysoki", "Wprowadzić wersjonowane migracje i testy aktualizacji."],
        ["Niepełny proces zamiany.", "Niejednoznaczny stan wniosku i ręczna praca.", "Średni", "Uzupełnić akceptację, odrzucenie, walidacje i powiadomienia."],
        ["Placeholder w e-mailu.", "Powiadomienie może nie dotrzeć do właściwej osoby.", "Wysoki", "Powiązać adres z użytkownikiem, skonfigurować SMTP i potwierdzić dostarczenie."],
        ["Brak testów współbieżności.", "Równoległe operacje mogą dać nieoczekiwany wynik.", "Średni", "Dodać testy transakcji i ograniczenia bazy."],
        ["Brak procedury odtworzenia.", "Awaria może spowodować utratę danych.", "Wysoki", "Automatyczne backupy, kontrola retencji i regularne próby restore."],
    ], [126, 112, 62, BODY_WIDTH - 300], styles_global))
    add_heading(story, "12.1. Priorytety prac", 2)
    story.append(make_table([
        ["Etap", "Zakres", "Kryterium ukończenia"],
        ["P0 — niezawodność grafiku", "Walidacja nakładania zmian, testy dat i przejścia przez północ.", "Scenariusze konfliktu blokowane w API i objęte testami automatycznymi."],
        ["P1 — pełny przepływ zamian", "Odrzucanie, autoryzacja uczestników, walidacja i realne powiadomienia.", "Proces ma określone stany, audyt zmian i testy każdego przejścia."],
        ["P2 — utrzymanie", "Migracje, backup, monitoring, odtwarzanie i konfiguracja bez sekretów w repo.", "Powtarzalne wdrożenie na odrębnym środowisku testowym."],
        ["P3 — jakość interfejsu", "Testy dostępności, responsywności i użyteczności.", "Udokumentowane wyniki i usunięte błędy krytyczne."],
    ], [112, 190, BODY_WIDTH - 302], styles_global))
    add_heading(story, "12.2. Wnioski z analizy", 2)
    add_paragraphs(story, [
        "Największą wartością bieżącego rozwiązania jest spójny przepływ podstawowych danych między formularzem kierownika, kalendarzem zespołu i widokiem pracownika. Podział na role nie jest wyłącznie prezentacyjny, a operacje osobiste identyfikują konto po tokenie. Jednocześnie poprawność biznesowa planu wymaga bardziej zaawansowanej walidacji czasu pracy i procesów administracyjnych.",
        "Lokalny kontenerowy sposób uruchomienia jest użyteczny podczas prezentacji i rozwoju. Nie zastępuje jednak procedur bezpieczeństwa, kopii zapasowych, migracji ani monitoringu. Przed udostępnieniem systemu rzeczywistemu zespołowi należy uzupełnić te elementy i powtórzyć testy na środowisku z danymi testowymi.",
    ])

    # 13. Podsumowanie
    story.append(PageBreak())
    add_heading(story, "13. Podsumowanie i dalszy rozwój")
    add_paragraphs(story, [
        "Celem pracy było zaprojektowanie i przedstawienie aplikacji webowej wspierającej organizację grafiku pracy w kilku restauracjach. Zrealizowane rozwiązanie łączy widoki pracownika, kierownika i administratora z API NestJS oraz relacyjną bazą PostgreSQL.",
        "Kierownik może przygotować zmianę dla wskazanego pracownika i restauracji, opublikować ją lub usunąć. Pracownik sprawdza własny grafik i zgłasza dyspozycyjność bez wyboru restauracji. Miesięczny kalendarz rozróżnia dostępność od zmian oraz uwzględnia weekendy i święta. Dodatkowe elementy obejmują eksport iCalendar, preferencje konta, zmianę hasła, pomoc i rejestrację problemów.",
        "Weryfikacja potwierdziła poprawne budowanie klienta i serwera oraz wybrane operacje API i widoki aplikacji. Wyniki opisują ograniczony zakres sprawdzeń, nie pełny test regresji. Praca rozdziela funkcje dostępne od niedokończonych: proces zamian nie ma pełnego interfejsu, wysyłka poczty nie jest przygotowana produkcyjnie, a walidacja konfliktów nie analizuje wszystkich przedziałów.",
        "Za najważniejsze dalsze zadania uznano walidację kolizji i reguł odpoczynku, kompletny przepływ zamian, rzeczywiste powiadomienia, testy automatyczne, migracje wersjonowane oraz przygotowanie bezpiecznego wdrożenia. Po ich wykonaniu system będzie można ponownie ocenić w testach użytkowych, wydajnościowych i bezpieczeństwa.",
        "Aplikacja stanowi działający prototyp wspierający podstawowe planowanie pracy, a nie kompletny system kadrowo-płacowy. Jej dalszy rozwój powinien być prowadzony iteracyjnie, z ochroną danych i rzetelną weryfikacją każdej dodawanej reguły biznesowej.",
    ])

    # Załączniki
    story.append(PageBreak())
    add_heading(story, "Załącznik A. Słownik danych")
    add_paragraphs(story, [
        "Poniższe zestawienie opisuje pola aktualnego schema.prisma. Nazwy pól zachowano zgodnie z kodem, aby można je było odnaleźć w źródłach. Obecność pola w modelu nie zawsze oznacza, że jest ono używane przez aktualny interfejs.",
    ])
    add_heading(story, "A.1. Użytkownicy i restauracje", 2)
    story.append(make_table([
        ["Model / pole", "Znaczenie", "Uwagi"],
        ["User.id", "Identyfikator konta.", "UUID; klucz główny."],
        ["User.email", "Adres logowania.", "Unikatowy w bazie."],
        ["User.passwordHash", "Skrót hasła.", "Nie powinien być zwracany w listach API."],
        ["User.firstName / lastName", "Dane wyświetlane w grafiku.", "Imię i nazwisko."],
        ["User.role", "Rola systemowa.", "ADMIN, MANAGER albo EMPLOYEE."],
        ["User.notificationsMuted", "Preferencja powiadomień.", "Boolean, domyślnie false."],
        ["User.createdAt", "Data utworzenia konta.", "Wartość domyślna ustawiana przez bazę."],
        ["Restaurant.id", "Identyfikator lokalu.", "UUID; klucz główny."],
        ["Restaurant.name", "Nazwa lokalu.", "Unikatowa; wykorzystywana w listach i filtrach."],
        ["Restaurant.createdAt", "Data utworzenia lokalu.", "Wartość domyślna ustawiana przez bazę."],
    ], [120, 180, BODY_WIDTH - 300], styles_global))
    add_heading(story, "A.2. Zmiany i dyspozycje", 2)
    story.append(make_table([
        ["Model / pole", "Znaczenie", "Uwagi"],
        ["Schedule.id", "Identyfikator zmiany.", "UUID; klucz główny."],
        ["Schedule.userId", "Pracownik przypisany do zmiany.", "Relacja do User z usuwaniem kaskadowym."],
        ["Schedule.restaurantId", "Restauracja.", "Pole opcjonalne; usunięcie lokalu ustawia NULL."],
        ["Schedule.date", "Dzień zmiany.", "DateTime w bazie."],
        ["Schedule.startTime / endTime", "Początek i koniec.", "Wartości HH:MM zapisane jako String."],
        ["Schedule.status", "Stan zmiany.", "String, w aplikacji DRAFT lub PUBLISHED."],
        ["Availability.id / userId", "Identyfikator i autor dyspozycji.", "Relacja do User."],
        ["Availability.date", "Dzień dostępności.", "Serwis blokuje daty wcześniejsze niż dziś."],
        ["Availability.startTime / endTime", "Przedział dostępności.", "Godziny tekstowe HH:MM."],
        ["Availability.restaurantId", "Opcjonalne powiązanie z restauracją.", "Pozostawione w schemacie; UI i aktualny serwis nie zapisują wyboru lokalu."],
        ["Availability.userId + date", "Indeks pomocniczy.", "Indeks złożony przyspiesza wybór wpisów użytkownika po dacie."],
    ], [132, 174, BODY_WIDTH - 306], styles_global))
    add_heading(story, "A.3. Zamiany i zgłoszenia", 2)
    story.append(make_table([
        ["Model / pole", "Znaczenie", "Uwagi"],
        ["ShiftSwapRequest.requesterId", "Autor prośby.", "String; schemat nie deklaruje relacji Prisma."],
        ["ShiftSwapRequest.scheduleId", "Zmiana objęta prośbą.", "String; w akceptacji używany do aktualizacji grafiku."],
        ["ShiftSwapRequest.targetUserId", "Docelowy użytkownik.", "String przekazywany przez DTO."],
        ["ShiftSwapRequest.status", "Stan procesu.", "Domyślnie PENDING; API akceptacji ustawia APPROVED."],
        ["ShiftSwapRequest.createdAt / updatedAt", "Czas utworzenia i modyfikacji.", "updatedAt aktualizowany przez Prisma."],
        ["SupportIssue.userId", "Autor zgłoszenia.", "Relacja do User; usunięcie konta usuwa zgłoszenie."],
        ["SupportIssue.subject / description", "Treść zgłoszenia.", "Temat i opis wprowadzone przez użytkownika."],
        ["SupportIssue.status", "Stan zgłoszenia.", "Domyślnie OPEN; panel administratora pokazuje bieżący stan."],
        ["SupportIssue.createdAt", "Czas zgłoszenia.", "Lista administratora sortowana od najnowszego."],
    ], [150, 170, BODY_WIDTH - 320], styles_global))
    add_paragraphs(story, [
        "Pola godzinowe są przechowywane jako tekst, a nie jako typ SQL TIME. Ułatwia to zachowanie formatu HH:MM w warstwie aplikacji, lecz oznacza konieczność walidacji wejścia i ostrożnego porównywania godzin. Eksport ICS przekształca tekst godzinowy na pola iCalendar z określoną strefą czasową.",
    ])

    story.append(PageBreak())
    add_heading(story, "Załącznik B. Słownik pojęć")
    story.append(make_table([
        ["Pojęcie", "Objaśnienie w kontekście pracy"],
        ["API", "Zestaw ścieżek i reguł, przez które frontend komunikuje się z backendem."],
        ["Autoryzacja", "Decyzja, czy uwierzytelniony użytkownik może wykonać daną operację."],
        ["Availability", "Zgłoszona przez pracownika data i przedział godzin, w którym może pracować."],
        ["Backend", "Serwer NestJS realizujący logikę, kontrolę dostępu i komunikację z bazą."],
        ["Docker Compose", "Narzędzie uruchamiające zestaw powiązanych kontenerów z jednej konfiguracji."],
        ["DTO", "Obiekt danych wejściowych używany do określenia struktury żądania API."],
        ["iCalendar / ICS", "Tekstowy format wymiany wydarzeń kalendarzowych, opisany m.in. w RFC 5545."],
        ["JWT", "Podpisany token przenoszący dane potrzebne do uwierzytelnienia żądania."],
        ["ORM", "Warstwa mapująca modele aplikacji na tabele i operacje relacyjnej bazy danych."],
        ["Prisma", "ORM oraz narzędzie do definiowania schematu i generowania klienta bazy danych."],
        ["RBAC", "Model kontroli dostępu, w którym uprawnienia przypisuje się rolom."],
        ["REST", "Styl projektowania API oparty na zasobach i standardowych metodach HTTP."],
        ["SPA", "Aplikacja webowa, w której główne przejścia między widokami obsługuje klient."],
        ["Status DRAFT", "Robocza zmiana, której kierownik nie opublikował jeszcze w grafiku."],
        ["Status PUBLISHED", "Zmiana opublikowana; może zostać pokazana w kalendarzu i eksporcie."],
        ["Święto ruchome", "Dzień świąteczny, którego data zależy od wyliczenia kalendarzowego, np. Wielkanocy."],
        ["Uwierzytelnianie", "Sprawdzenie tożsamości użytkownika podczas logowania lub walidacji JWT."],
    ], [130, BODY_WIDTH - 130], styles_global))

    story.append(PageBreak())
    add_heading(story, "Załącznik C. Mapa kodu i odpowiedzialności")
    add_paragraphs(story, [
        "Zestawienie wskazuje najważniejsze elementy repozytorium wykorzystane do opisu implementacji; podstawowym źródłem weryfikacji szczegółów kodu jest aktualna wersja projektu [14].",
    ])
    story.append(make_table([
        ["Katalog / plik", "Odpowiedzialność"],
        ["frontend/src/App.tsx", "Routing, nawigacja i kompozycja widoków."],
        ["frontend/src/components/ProtectedRoute.tsx", "Wymaganie zalogowania oraz ograniczenie widoków do ról."],
        ["frontend/src/context/AuthContext.tsx", "Stan logowania, token i lokalna preferencja trybu ciemnego."],
        ["frontend/src/views/ScheduleCalendar.tsx", "Kalendarz osobisty lub zespołowy, weekendy, święta i oznaczenia."],
        ["frontend/src/views/EmployeeAvailability.tsx", "Formularz i lista dyspozycji pracownika."],
        ["frontend/src/views/ManagerPanel.tsx", "Planowanie zmian, pracownicy, restauracje, publikacja i dyspozycje zespołu."],
        ["frontend/src/views/SettingsPage.tsx", "Preferencje, zmiana hasła, pomoc, zgłoszenia i widok administratora."],
        ["backend/src/auth", "Logowanie, token JWT i strategie uwierzytelniania."],
        ["backend/src/schedules", "Odczyt, tworzenie, publikowanie i usuwanie zmian."],
        ["backend/src/availabilities", "Tworzenie i właścicielskie modyfikowanie dostępności."],
        ["backend/src/restaurants", "Lista lokali oraz tworzenie restauracji przez administratora."],
        ["backend/src/users", "Konta, preferencje, hasła i zgłoszenia problemów."],
        ["backend/src/calendar", "Generowanie pliku iCalendar dla użytkownika."],
        ["backend/src/shift-swaps", "Ograniczona obsługa wniosków o zamianę."],
        ["backend/prisma/schema.prisma", "Modele relacyjne i konfiguracja generatora Prisma."],
        ["docker-compose.yml", "Lokalne uruchomienie PostgreSQL, backendu i frontendu."],
        ["frontend/nginx.conf", "Serwowanie plików SPA i proxy prefiksu /api/."],
    ], [210, BODY_WIDTH - 210], styles_global))

    story.append(PageBreak())
    add_heading(story, "Bibliografia", 1)
    references = [
        "Sommerville I., Software Engineering, wyd. 10, Pearson, 2016.",
        "Pressman R. S., Maxim B. R., Software Engineering: A Practitioner's Approach, wyd. 9, McGraw-Hill Education, 2019.",
        "Bass L., Clements P., Kazman R., Software Architecture in Practice, wyd. 4, Addison-Wesley Professional, 2021.",
        "Fowler M., Patterns of Enterprise Application Architecture, Addison-Wesley Professional, 2002.",
        "Elmasri R., Navathe S. B., Fundamentals of Database Systems, wyd. 7, Pearson, 2016.",
        "Fielding R. T., Architectural Styles and the Design of Network-based Software Architectures, rozprawa doktorska, University of California, Irvine, 2000, https://ics.uci.edu/~fielding/pubs/dissertation/top.htm (dostęp: 1.12.2026).",
        "React Documentation, https://react.dev/learn (dostęp: 1.12.2026).",
        "NestJS Documentation, https://docs.nestjs.com/ (dostęp: 1.12.2026).",
        "Prisma Documentation, https://www.prisma.io/docs (dostęp: 1.12.2026).",
        "PostgreSQL Documentation, https://www.postgresql.org/docs/ (dostęp: 1.12.2026).",
        "Docker Compose Documentation, https://docs.docker.com/compose/ (dostęp: 1.12.2026).",
        "RFC 7519: JSON Web Token (JWT), https://www.rfc-editor.org/rfc/rfc7519 (dostęp: 1.12.2026).",
        "RFC 5545: Internet Calendaring and Scheduling Core Object Specification (iCalendar), https://www.rfc-editor.org/rfc/rfc5545 (dostęp: 1.12.2026).",
        "Dokumentacja projektu Grafik Pracy: backend/prisma/schema.prisma oraz frontend/src/views i backend/src (stan kodu: 1.12.2026).",
    ]
    add_paragraphs(story, [f"{index}. {reference}" for index, reference in enumerate(references, 1)])
    return story


def build():
    if not SOURCE_PDF.exists():
        raise FileNotFoundError(f"Nie znaleziono źródłowej pracy: {SOURCE_PDF}")
    register_pdf_fonts()
    with tempfile.TemporaryDirectory(prefix="thesis-build-") as temp_name:
        temporary_directory = Path(temp_name)
        body_pdf = temporary_directory / "body.pdf"
        styles = make_styles()
        story = create_content(temporary_directory)
        document = ThesisDocTemplate(str(body_pdf), styles)
        document.multiBuild(story, maxPasses=5)

        cover = fitz.open(SOURCE_PDF)
        cover_a4 = fitz.open()
        cover_page = cover_a4.new_page(width=A4[0], height=A4[1])
        source_rect = cover[0].rect
        scale = min(A4[0] / source_rect.width, A4[1] / source_rect.height)
        cover_width = source_rect.width * scale
        cover_height = source_rect.height * scale
        cover_rect = fitz.Rect(
            (A4[0] - cover_width) / 2,
            (A4[1] - cover_height) / 2,
            (A4[0] + cover_width) / 2,
            (A4[1] + cover_height) / 2,
        )
        cover_page.show_pdf_page(cover_rect, cover, 0, keep_proportion=True)
        body = fitz.open(body_pdf)
        final = fitz.open()
        final.insert_pdf(cover_a4)
        final.insert_pdf(body)
        metadata = final.metadata
        metadata.update({
            "title": "Aplikacja do zarządzania harmonogramem pracy i grafikiem zmian",
            "author": "Oliwia Organista-Michalak",
            "subject": "Aplikacja Grafik Pracy — praca inżynierska",
            "keywords": "grafik pracy, harmonogram, React, NestJS, PostgreSQL, Prisma",
        })
        final.set_metadata(metadata)
        output_temp = ROOT / "Praca Inzynierska.generated.pdf"
        final.save(output_temp, garbage=4, deflate=True)
        final.close()
        cover_a4.close()
        cover.close()
        body.close()
        os.replace(output_temp, SOURCE_PDF)

    rendered = fitz.open(SOURCE_PDF)
    extracted_pages = []
    for index, page in enumerate(rendered, 1):
        extracted_pages.append(f"--- PAGE {index} ---\n{page.get_text(sort=True).strip()}")
    TEXT_OUTPUT.write_text(
        f"PAGES {len(rendered)}\n\n" + "\n\n".join(extracted_pages) + "\n",
        encoding="utf-8",
    )
    print(f"Utworzono {SOURCE_PDF} ({len(rendered)} stron).")
    print(f"Zaktualizowano {TEXT_OUTPUT}.")


if __name__ == "__main__":
    build()
