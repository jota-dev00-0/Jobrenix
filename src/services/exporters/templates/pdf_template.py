from pathlib import Path

from fpdf import FPDF
from fpdf.enums import MethodReturnValue

from .model import ResumeViewModel
from .sections import contacts, sections

MARGIN = 12.7
HEIGHT = 297 - 2 * MARGIN


def render_pdf(vm: ResumeViewModel, path: Path) -> Path:
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(False)
    pdf.set_margins(MARGIN, MARGIN, MARGIN)
    pdf.add_font("Libre", fname=Path(__file__).with_name("LibreFranklin.ttf"))
    fallback = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    if fallback.exists():
        pdf.add_font("DejaVu", fname=fallback)
        pdf.set_fallback_fonts(["DejaVu"])
    pdf.set_page_background((251, 248, 243))  # type: ignore[arg-type]
    pdf.add_page()
    pdf.set_line_width(0.25)
    blocks = sections(vm)
    width = pdf.epw

    def layout(scale: float):
        lines: list[tuple[float, float, float, str]] = []

        def block(x, y, w, value, size=10):
            if not value:
                return y
            size *= scale
            pdf.set_font("Libre", size=size)
            h = size * 0.46
            for line in pdf.multi_cell(w, h, value, dry_run=True, output=MethodReturnValue.LINES):
                y += h
                lines.append((x, y, size, line))
            return y + 2 * scale

        def divider(y):
            y += 4 * scale
            lines.append((0, y, 0, ""))
            return y + 6 * scale

        y = block(0, 5, width * 0.62, vm.full_name, 36)
        y = block(0, y, width * 0.62, vm.target_role, 16)
        if contacts(vm):
            x = width * 0.65
            right = block(x, 0, width - x, "CONTATO", 17)
            for item in contacts(vm):
                right = block(x, right, width - x, item, 9)
            y = max(right, y)
        if vm.summary:
            y = divider(y)
            y = block(0, y, width, "PERFIL", 17)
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
                cursor = block(x, y, w, title, 15)
                for item in items:
                    cursor = block(x, cursor, w, ("•  " if i else "") + item)
                bottom = max(bottom, cursor)
            y = bottom
        for title in ("Experiência", "Projetos"):
            if title not in blocks:
                continue
            y = block(0, divider(y), width, title.upper(), 17)
            ends = [y, y]
            for item in blocks[title]:
                i = ends.index(min(ends))
                ends[i] = block(i * (width + 8) / 2, ends[i], (width - 8) / 2, item)
            y = max(ends)
        return sorted(lines, key=lambda line: line[1])

    # Keep whole lines on a page and repeat the cream background on overflow.
    for scale in (1.0, 0.94, 0.88, 0.82, 0.76, 0.7):
        lines = layout(scale)
        if not lines or lines[-1][1] <= HEIGHT:
            break
        if scale == 0.82 and lines[-1][1] < HEIGHT * 1.9:
            lines = layout(1.0) if layout(1.0)[-1][1] < HEIGHT * 1.9 else lines
            break
    offset = 0.0
    for x, y, size, text in lines:
        if y - offset > HEIGHT:
            pdf.add_page()
            offset = y - max(8, size * 0.46)
        baseline = MARGIN + y - offset
        if size:
            pdf.set_font("Libre", size=size)
            pdf.set_xy(MARGIN + x, baseline - size * 0.46)
            pdf.cell(w=0, h=size * 0.46, text=text)
        else:
            pdf.line(MARGIN, baseline, MARGIN + width, baseline)
    pdf.output(str(path))
    return path
