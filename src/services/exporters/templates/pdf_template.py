from pathlib import Path
from typing import cast

from fpdf import FPDF
from fpdf.enums import MethodReturnValue
from fpdf.fonts import TTFFont

from .model import ResumeViewModel
from .sections import contacts, join, sections

MARGIN = 12.7
HEIGHT = 297 - 2 * MARGIN


def render_pdf(vm: ResumeViewModel, path: Path) -> Path:
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(False)
    pdf.set_margins(MARGIN, MARGIN, MARGIN)
    font = Path(__file__).with_name("LibreFranklin.ttf")
    pdf.add_font("Libre", fname=font, variations={"wght": 400.0})
    pdf.add_font("Libre", style="B", fname=font, variations={"wght": 620.0})
    pdf.add_font("Libre", style="I", fname=font, variations={"wght": 400.0})
    blocks = sections(vm)
    content = [*contacts(vm), vm.full_name, vm.target_role, vm.summary]
    content.extend(item for items in blocks.values() for item in items)
    needed = {ord(c) for c in "".join(filter(None, content)) if not c.isspace()}
    needed.difference_update(cast(TTFFont, pdf.fonts["libre"]).cmap)
    fallbacks = []
    fallback = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    if needed and fallback.exists():
        pdf.add_font("DejaVu", fname=fallback)
        fallbacks.append("DejaVu")
        needed.difference_update(cast(TTFFont, pdf.fonts["dejavu"]).cmap)
    cjk = Path("/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf")
    if needed and cjk.exists():
        pdf.add_font("Noto", fname=cjk)
        fallbacks.append("Noto")
        needed.difference_update(cast(TTFFont, pdf.fonts["noto"]).cmap)
    if needed:
        raise ValueError("Instale uma fonte compatível com " + ", ".join(map(chr, sorted(needed))))
    pdf.set_fallback_fonts(fallbacks, exact_match=False)
    pdf.set_page_background((251, 248, 243))  # type: ignore[arg-type]
    pdf.add_page()
    pdf.set_line_width(0.25)
    width = pdf.epw

    def layout(scale: float):
        lines: list[tuple[float, float, float, str, str]] = []

        def block(x, y, w, value, size=10, style=""):
            if not value:
                return y
            size *= scale
            pdf.set_font("Libre", style=style, size=size)
            h = size * 0.46
            for line in pdf.multi_cell(w, h, value, dry_run=True, output=MethodReturnValue.LINES):
                y += h
                lines.append((x, y, size, line, style))
            return y + 2 * scale

        def divider(y):
            y += 4 * scale
            lines.append((0, y, 0, "", ""))
            return y + 6 * scale

        y = block(0, 5, width * 0.62, (vm.full_name or "").upper(), 39, "B")
        y = block(0, y, width * 0.62, (vm.target_role or "").upper(), 15)
        if contacts(vm):
            x = width * 0.65
            right = block(x, 0, width - x, "CONTATO", 17, "B")
            for label, item in (
                ("TELEFONE", vm.phone),
                ("SITE", join(vm.linkedin, vm.github, sep="\n")),
                ("E-MAIL", vm.email),
            ):
                if item:
                    right = block(x, right, width - x, label + "\n" + item, 9)
            y = max(right, y)
        if vm.summary:
            y = divider(y)
            y = block(0, y, width, "PERFIL", 17, "B")
            y = block(0, y, width, vm.summary)
        columns = [
            ("FORMAÇÃO", blocks.get("Formação", []) + vm.courses),
            ("COMPETÊNCIAS", vm.skills + vm.soft_skills),
            ("IDIOMAS", vm.languages),
        ]
        if any(items for _, items in columns):
            y = divider(y)
            bottom = y
            for i, (title, items) in enumerate(columns):
                if not items:
                    continue
                x = i * (width + 6) / 3
                w = (width - 12) / 3
                cursor = block(x, y, w, title, 15, "B")
                if i == 0:
                    for school in vm.education:
                        cursor = block(x, cursor, w, school.institution)
                        dates = join(school.start_date, school.end_date)
                        cursor = block(x, cursor, w, dates, 9, "I")
                        cursor = block(x, cursor, w, school.degree)
                    items = vm.courses
                for item in items:
                    cursor = block(x, cursor, w, ("•  " if i else "") + item)
                bottom = max(bottom, cursor)
            y = bottom
        for title in ("Projetos", "Experiência"):
            if title not in blocks:
                continue
            y = block(0, divider(y), width, title.upper(), 17, "B")
            ends = [y, y]
            for index, item in enumerate(blocks[title]):
                i = ends.index(min(ends))
                x, w = i * (width + 8) / 2, (width - 8) / 2
                if title == "Experiência":
                    exp = vm.experiences[index]
                    ends[i] = block(x, ends[i], w, join(exp.company, exp.role).upper(), 10, "B")
                    ends[i] = block(x, ends[i], w, join(exp.start_date, exp.end_date), 9, "I")
                    item = join(exp.description, *exp.achievements, sep="\n")
                ends[i] = block(x, ends[i], w, item)
            y = max(ends)
        return lines

    # Keep whole lines on a page and repeat the cream background on overflow.
    for scale in (1.0, 0.94, 0.88, 0.82, 0.76, 0.7):
        lines = layout(scale)
        if not lines or max(line[1] for line in lines) <= HEIGHT:
            break
        if scale == 0.82 and max(line[1] for line in lines) < HEIGHT * 1.9:
            lines = layout(1.0) if layout(1.0)[-1][1] < HEIGHT * 1.9 else lines
            break
    if lines and max(line[1] for line in lines) > HEIGHT * 1.9:
        lines = layout(0.7 * HEIGHT * 1.9 / max(line[1] for line in lines))
    page_lines: dict[int, list[tuple[float, float, float, str, str]]] = {}
    for line in lines:
        page_lines.setdefault(int(line[1] // HEIGHT), []).append(line)
    offset = 0.0
    for x, y, size, text, style in [
        line for page in sorted(page_lines) for line in page_lines[page]
    ]:
        if y - offset >= HEIGHT:
            pdf.add_page()
            offset = int(y // HEIGHT) * HEIGHT
        baseline = MARGIN + y - offset
        if size:
            pdf.set_font("Libre", style=style, size=size)
            pdf.set_xy(MARGIN + x, baseline - size * 0.46)
            if style == "I":
                with pdf.skew(ax=12, ay=0, x=MARGIN + x, y=baseline):
                    pdf.cell(w=0, h=size * 0.46, text=text)
            else:
                pdf.cell(w=0, h=size * 0.46, text=text)
        else:
            pdf.line(MARGIN, baseline, MARGIN + width, baseline)
    pdf.output(str(path))
    return path
