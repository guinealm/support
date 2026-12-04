"""Genera la pagina local a partir del mismo Markdown usado para el correo.
Uso: python generar.py --informe RUTA --fecha YYYY-MM-DD
No consulta fuentes ni envia correo ni publica.
"""
import argparse, datetime, html, re
from pathlib import Path
from recomendados import add_button, render_catalog

def inline(text):
    text = html.escape(text, quote=True)

    def render_link(match):
        label, url = match.groups()
        attributes = ''
        if url.startswith('https://www.filmaffinity.com/'):
            attributes = ' target="_blank" rel="noopener"'
        return f'<a href="{url}"{attributes}>{label}</a>'

    text = re.sub(r'\[(.*?)\]\((https?://[^)]+)\)', render_link, text)
    return re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)

def render(source, fecha):
    lines = source.splitlines()
    chunks, count, selected, group = [], 0, 0, ""
    sections = []
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        # El registro operativo del correo no forma parte de la pagina publica.
        if line.startswith(("El correo de la semana", "Informe preparado para publicar en este chat.",
                            "Confirmación posterior: enviado")):
            i += 1
            continue
        if line.startswith("|") or (i + 1 < len(lines) and "|" in line and
                re.fullmatch(r"[\s|:\-]+", lines[i + 1])):
            rows = []
            while i < len(lines) and "|" in lines[i] and lines[i].strip():
                cells = [v.strip() for v in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r"[-: ]+", c) for c in cells):
                    rows.append(cells)
                i += 1
            is_titles = rows[0][0] in ("Título", "Película", "Título / tipo", "Título (tipo)")
            caption = (group or "Películas del informe") if is_titles else "Matriz de evaluación"
            chunks.append('<div class="table-scroll" role="region" tabindex="0" aria-label="'+html.escape(caption)+'"><table><caption>'+html.escape(caption)+'</caption><thead><tr>')
            if is_titles:
                chunks.append('<th scope="col">Vista</th>')
            chunks.extend('<th scope="col">'+inline(c)+'</th>' for c in rows[0])
            chunks.append('</tr></thead><tbody>')
            for row in rows[1:]:
                if len(row) != len(rows[0]):
                    raise ValueError("Tabla irregular: "+str(row))
                attrs = ""
                checkbox = ""
                if is_titles:
                    match = re.search(r"/film(\d+)\.html", row[0])
                    if not match and not row[-1].strip().startswith("Pendiente"):
                        raise ValueError("Falta ID FilmAffinity: "+row[0])
                    title = re.sub(r"\[(.*?)\]\(https?://[^)]+\)", r"\1", row[0]).rstrip("*")
                    # La misma pelicula en varias plataformas comparte marca.
                    season = re.search(r"\bT(\d+)\b", title)
                    key = "fa:" + match[1] + (":t"+season[1] if season else "") if match else None
                    is_selected = bool(re.fullmatch(r"Seleccionad[ao](?:[:;].*)?|Cumple(?:;.*)?", row[-1].strip().strip("*")))
                    selected += int(is_selected)
                    count += 1
                    if key:
                        attrs = ' data-title-key="'+key+'" class="'+("selected" if is_selected else "")+'"'
                        checkbox = '<td class="seen-cell"><input type="checkbox" disabled data-seen="'+key+'" aria-label="Marcar como vista: '+html.escape(title, quote=True)+'"></td>'
                    else:
                        checkbox = '<td class="seen-cell"><span title="Marca Vista no disponible hasta verificar la ficha">Ficha pendiente</span></td>'
                chunks.append('<tr'+attrs+'>'+checkbox)
                chunks.extend('<td>'+inline(c)+'</td>' for c in row)
                chunks.append('</tr>')
            chunks.append('</tbody></table></div>')
            continue
        if (line.startswith("**") and line.endswith("**")) or line.startswith("#"):
            title = line[2:-2] if line.startswith("**") else line.lstrip("# ")
            if title.startswith("Seguimiento de estrenos"):
                chunks.append('<p class="report-title">'+html.escape(title)+'</p>')
            else:
                group = title
                anchor = "seccion-"+str(len(sections)+1)
                sections.append((anchor, title))
                chunks.append('<h2 id="'+anchor+'">'+html.escape(title)+'</h2>')
        else:
            chunks.append('<p>'+inline(line)+'</p>')
        i += 1
    if not count:
        raise ValueError("Informe sin registros")
    navigation = ''.join('<a href="#'+a+'">'+html.escape(t)+'</a>' for a,t in sections)
    body = '\n'.join(chunks)
    display_date = datetime.date.fromisoformat(fecha).strftime("%d/%m/%Y")
    return f'''<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Estrenos · Jumalenin · {display_date}</title>
<link rel="icon" href="https://common.jumalenin.com/assets/img/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="https://common.jumalenin.com/assets/css/jumalenin-core.css">
<link rel="stylesheet" href="https://common.jumalenin.com/assets/css/jumalenin-layout.css">
<link rel="stylesheet" href="https://common.jumalenin.com/assets/css/jumalenin-components.css">
<link rel="stylesheet" href="assets/estrenos.css">
<script src="assets/estrenos.js" defer></script>
</head>
<body class="site-shell">
<a class="skip-link" href="#informe">Saltar al informe</a>
<header class="site-header"><div class="header-inner">
<a class="site-brand" href="../../"><img src="https://common.jumalenin.com/assets/img/logo-horizontal.svg" alt="Jumalenin Support"></a>

</div></header>
<main class="site-main">
<section class="hero"><div class="container">
<p class="eyebrow">CINE Y PLATAFORMAS</p><h1>Seguimiento de estrenos</h1>
<p>Películas y series evaluadas con valoraciones del público y críticas profesionales.</p>
<p class="version">Última versión del informe: <time datetime="{fecha}">{display_date}</time></p>
</div></section>
<div class="container report-container">
<aside class="reading-note" aria-label="Tus marcas personales">
<p><strong>Tu lista de vistas.</strong> Marca lo que ya has visto. Los títulos seleccionados permanecen en negrita hasta que los marques; al desmarcarlos vuelven a destacarse.</p>
<p>Las marcas se guardan sólo en este navegador y dispositivo. Se conservan al actualizar el informe, pero se pierden si borras los datos del sitio. Las temporadas identificadas se marcan por separado.</p>
<p id="storage-status" role="status" aria-live="polite"></p>
<noscript><p>Activa JavaScript para usar las casillas. El informe completo se puede leer sin JavaScript.</p></noscript>
</aside>
<nav class="report-nav" aria-label="Secciones del informe">{navigation}</nav>
<article id="informe">{body}</article>
</div></main>
<footer class="site-footer"><div class="container"><p>Jumalenin Support · Estrenos. Disponibilidad orientativa a la fecha del informe.</p><a href="#informe">Volver al informe</a></div></footer>
</body></html>''', count, selected

def add_selection_note(page):
    page = page.replace(
        "Películas y series evaluadas con las notas del público y las críticas profesionales de FilmAffinity.",
        "Películas y series evaluadas con valoraciones del público y críticas profesionales.")
    page = re.sub(r'<details class="selection-criteria">.*?</details>\s*', '', page, flags=re.S)
    note = (
        '<details class="selection-criteria"><summary>Cómo se seleccionan los títulos</summary>'
        '<div class="selection-criteria-body">'
        '<p>Se selecciona un título cuando supera ambos umbrales de valoración y se confirma '
        'su estreno o incorporación dentro del periodo del informe.</p>'
        '<ul><li><strong>Nota pública superior a 6 sobre 10.</strong></li>'
        '<li><strong>Más del 70 % de críticas profesionales positivas.</strong> '
        'El porcentaje se calcula dividiendo las positivas entre el total de positivas, neutras y negativas.</li>'
        '<li><strong>Acceso incluido en el abono de la plataforma.</strong> Se comprueba que el título '
        'se pueda ver sin alquiler, compra ni canales adicionales. En Movistar se verifica el plan independiente.</li></ul>'
        '<p>Menos de <strong>100 votos</strong> o de <strong>5 críticas profesionales</strong> '
        'se señala como muestra pequeña y permite igualmente seleccionar el título.</p>'
        '<p>Las comprobaciones incompletas quedan pendientes. En las series, la nota y las críticas '
        'pueden corresponder a la serie completa; el informe identifica la temporada cuando está acreditada.</p>'
        '<p class="criteria-source">Las notas, votos y clasificación de las críticas por colores proceden '
        'de FilmAffinity. V/A/R indica positivas (verdes), neutras (amarillas) y negativas (rojas). '
        'Por ejemplo, 40 positivas de un total de 49 críticas equivalen al 81,63 %.</p>'
        '<p class="criteria-source">Estos son los criterios vigentes. Los informes históricos conservan '
        'los criterios y resultados correspondientes a su fecha.</p>'
        '</div></details>')
    return page.replace('<aside class="reading-note"', note + '\n<aside class="reading-note"', 1)


def report_selector(fecha, dates):
    display = datetime.date.fromisoformat(fecha).strftime("%d/%m/%Y")
    label = "Última versión del informe" if fecha == max(dates) else "Informe seleccionado"
    links = []
    for date in sorted(dates, reverse=True):
        text = datetime.date.fromisoformat(date).strftime("%d/%m/%Y")
        current = ' aria-current="page"' if date == fecha else ''
        latest = " · Último" if date == max(dates) else ""
        links.append(f'<li><a href="informe-{date}.html"{current}>Viernes {text}{latest}</a></li>')
    return (f'<details class="version report-history"><summary>{label}: '
            f'<time datetime="{fecha}">{display}</time> · Elegir informe</summary>'
            '<nav aria-label="Informes semanales"><p>Informes por viernes de referencia</p><ul>'
            + ''.join(links) + '</ul></nav></details>')


def update_archive(root, fecha, content):
    if datetime.date.fromisoformat(fecha).weekday() != 4:
        raise ValueError("La fecha de referencia del informe debe ser un viernes")
    pages = {p.stem.removeprefix("informe-"): p.read_text(encoding="utf-8")
             for p in root.glob("informe-????-??-??.html")}
    # Conserva también la instantánea inicial al actualizar por primera vez.
    index = root / "index.html"
    if index.exists():
        previous = index.read_text(encoding="utf-8")
        match = re.search(r'<time datetime="(\d{4}-\d{2}-\d{2})">', previous)
        if match:
            pages.setdefault(match[1], previous)
    pages[fecha] = content
    for date in pages:
        if datetime.date.fromisoformat(date).weekday() != 4:
            raise ValueError("Fecha archivada no válida: " + date)
    prepared = {}
    for date, page in pages.items():
        page, matches = re.subn(
            r'<p class="version">.*?</p>|<details class="version report-history">.*?</details>',
            lambda _: report_selector(date, pages), page, count=1, flags=re.S)
        if matches != 1:
            raise ValueError("Falta la fecha del informe: " + date)
        page = re.sub(r'<nav class="site-nav"[^>]*>.*?</nav>', '', page, flags=re.S)
        prepared[root / f"informe-{date}.html"] = add_selection_note(add_button(page))
    prepared[index] = prepared[root / f"informe-{max(pages)}.html"]
    prepared[root / 'recomendados.html'] = render_catalog({
        date: prepared[root / f"informe-{date}.html"] for date in pages})
    for target, page in prepared.items():
        temp = target.with_suffix(".html.tmp")
        temp.write_text(page, encoding="utf-8")
        temp.replace(target)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--informe", required=True, type=Path)
    p.add_argument("--fecha", required=True)
    args = p.parse_args()
    datetime.date.fromisoformat(args.fecha)
    content, count, selected = render(args.informe.read_text(encoding="utf-8-sig"), args.fecha)
    target = Path(__file__).resolve().parents[1] / "index.html"
    update_archive(target.parent, args.fecha, content)
    print(f"Generado: {count} registros, {selected} seleccionados. {target}")

if __name__ == "__main__":
    main()
