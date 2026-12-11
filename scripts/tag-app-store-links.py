#!/usr/bin/env python3
"""Tag SageBills and SageMeet App Store links, add smart banners, and apply the WP1 copy edits.

One-shot migration. A second run finds nothing to change and writes no files.
Does not touch SageDocs (id 6762064711) or any sagedocs path.

    python3 scripts/tag-app-store-links.py          # apply
    python3 scripts/tag-app-store-links.py --dry-run
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCALES = {"ro", "de", "pl", "fr", "es", "it", "nl", "pt", "cz", "hu", "sv"}
SAGEBILLS = "6762021142"
SAGEMEET = "6761443109"
OLD_URL = {
    SAGEBILLS: "https://apps.apple.com/app/sagebills/id6762021142",
    SAGEMEET: "https://apps.apple.com/app/sagemeet/id6761443109",
}
PT = "128727832"
BLOG_SHORT = {
    "apps-european-renter-iphone": "apps-renter",
    "building-maintenance-fees-romania": "maintenance-fees",
    "romanian-electricity-bill-guide": "electricity-bill",
    "sagebills-utility-bills-scanning": "sagebills-scan",
    "sagebills-v1-launch": "sagebills-launch",
    "sagemeet-transcription-openai": "sagemeet-openai",
    "save-utility-bills-europe": "save-utility-bills",
    "winter-heating-cee-2025-2026": "winter-heating",
    "cheie-openai-proprie-byok-notite-sedinta": "cheie-openai",
    "factura-anormal-de-mare-luna-de-luna": "factura-mare",
    "factura-curent-explicata": "factura-curent",
    "incalzire-iarna-2025-2026": "incalzire-iarna",
    "intretinere-bloc-costuri": "intretinere",
    "scanare-arhivare-facturi-utilitati-iphone": "scanare-facturi",
    "transcriere-sedinte-iphone-openai": "transcriere",
}
SAGEBILLS_LANGS = "English, Čeština, Magyar, Polski, Română"
SAGEMEET_LANGS = "English, Deutsch, Español, Français, Italiano, Nederlands, Polski, Português, Română, Svenska"

# Pages whose UI language is not in the App Store language list.
LANG_ROWS = {
    "de/sagebills.html": ("App-Sprachen", SAGEBILLS_LANGS),
    "fr/sagebills.html": ("Langues de l\u2019app", SAGEBILLS_LANGS),
    "es/sagebills.html": ("Idiomas", SAGEBILLS_LANGS),
    "it/sagebills.html": ("Lingue dell\u2019app", SAGEBILLS_LANGS),
    "nl/sagebills.html": ("App-talen", SAGEBILLS_LANGS),
    "pt/sagebills.html": ("Idiomas da app", SAGEBILLS_LANGS),
    "sv/sagebills.html": ("Appspråk", SAGEBILLS_LANGS),
    "cz/sagemeet.html": ("Jazyky aplikace", SAGEMEET_LANGS),
    "hu/sagemeet.html": ("Az app nyelvei", SAGEMEET_LANGS),
}

TITLES = {
    "blog/sagebills-utility-bills-scanning.html": "Scan and archive utility bills on iPhone, no account",
    "blog/sagemeet-transcription-openai.html": "Meeting transcription on iPhone: what goes to OpenAI",
    "blog/romanian-electricity-bill-guide.html": "Romanian electricity bill: every line, explained",
    "cz/blog/sagebills-utility-bills-scanning.html": "Skenování a archivace faktur za služby na iPhonu, bez účtu",
    "cz/blog/sagemeet-transcription-openai.html": "Přepis schůzek na iPhonu: co jde do OpenAI",
    "de/blog/sagebills-utility-bills-scanning.html": "Versorgerrechnungen auf dem iPhone scannen und archivieren",
    "de/blog/sagemeet-transcription-openai.html": "Transkription auf dem iPhone: was zu OpenAI geht",
    "es/blog/sagebills-utility-bills-scanning.html": "Escanear facturas de suministros en el iPhone, sin cuenta",
    "es/blog/sagemeet-transcription-openai.html": "Transcribir reuniones en el iPhone: qué va a OpenAI",
    "fr/blog/sagebills-utility-bills-scanning.html": "Factures de services : scanner et archiver sur iPhone",
    "fr/blog/sagemeet-transcription-openai.html": "Transcrire une réunion sur iPhone : ce qui part chez OpenAI",
    "hu/blog/sagebills-utility-bills-scanning.html": "Közüzemi számlák szkennelése és archiválása iPhone-on",
    "hu/blog/sagemeet-transcription-openai.html": "Értekezletek átírása iPhone-on: mi jut az OpenAI-hoz",
    "it/blog/sagebills-utility-bills-scanning.html": "Scansione e archivio delle bollette su iPhone, senza account",
    "it/blog/sagemeet-transcription-openai.html": "Trascrivere le riunioni su iPhone: cosa arriva a OpenAI",
    "nl/blog/sagebills-utility-bills-scanning.html": "Nutsrekeningen scannen en archiveren op de iPhone",
    "nl/blog/sagemeet-transcription-openai.html": "Vergaderingen transcriberen op iPhone: wat naar OpenAI gaat",
    "pl/blog/sagebills-utility-bills-scanning.html": "Skanowanie rachunków za media na iPhonie, bez konta",
    "pl/blog/sagemeet-transcription-openai.html": "Transkrypcja spotkań na iPhonie: co trafia do OpenAI",
    "pt/blog/sagebills-utility-bills-scanning.html": "Digitalizar faturas de serviços no iPhone, sem conta",
    "pt/blog/sagemeet-transcription-openai.html": "Transcrever reuniões no iPhone: o que vai para a OpenAI",
    "sv/blog/sagebills-utility-bills-scanning.html": "Skanna och arkivera hushållsräkningar på iPhone, utan konto",
    "sv/blog/sagemeet-transcription-openai.html": "Transkribera möten på iPhone: vad som går till OpenAI",
    "ro/blog/cheie-openai-proprie-byok-notite-sedinta.html": "Cheie OpenAI proprie (BYOK) pentru notițe de ședință",
    "ro/blog/factura-anormal-de-mare-luna-de-luna.html": "Factură anormal de mare: cum o vezi lună de lună",
    "ro/blog/scanare-arhivare-facturi-utilitati-iphone.html": "Cum scanezi facturile de utilități pe iPhone, fără cont",
    "ro/blog/transcriere-sedinte-iphone-openai.html": "Transcrierea ședințelor pe iPhone: ce ajunge la OpenAI",
}

DESCS = {
    "de/blog/sagebills-utility-bills-scanning.html": "Du fotografierst die Rechnung für Strom, Gas, Wasser oder Internet, prüfst, was die App gelesen hat, und behältst sie auf dem iPhone. Ohne Konto, mit SageBills.",
    "es/blog/sagebills-utility-bills-scanning.html": "Fotografías la factura de la luz, el gas, el agua o internet, compruebas lo que leyó la aplicación y la guardas en el iPhone. Sin cuenta, con SageBills.",
    "fr/blog/sagebills-utility-bills-scanning.html": "Vous photographiez la facture d\u2019électricité, de gaz, d\u2019eau ou d\u2019internet, vérifiez la lecture et gardez-la sur l\u2019iPhone. Sans compte, avec SageBills.",
    "nl/blog/sagebills-utility-bills-scanning.html": "Je fotografeert de rekening voor stroom, gas, water of internet, controleert wat de app heeft gelezen en houdt die op je iPhone. Zonder account, met SageBills.",
    "fr/blog/sagemeet-transcription-openai.html": "Avec SageMeet, l\u2019enregistrement reste sur l\u2019iPhone. L\u2019audio et le texte vont chez OpenAI, avec votre clé, seulement pour l\u2019IA. Le Mode privé arrête tout.",
    "de/sagemeet.html": "Besprechungen auf dem iPhone aufnehmen und transkribieren. Whisper und GPT-4o mit deinem OpenAI-Schlüssel. Privatmodus schickt nichts vom Telefon. Kostenlos.",
}

SAGEBILLS_BANNER_BLOGS = [
    "blog/building-maintenance-fees-romania.html",
    "blog/romanian-electricity-bill-guide.html",
    "blog/sagebills-utility-bills-scanning.html",
    "blog/sagebills-v1-launch.html",
    "blog/save-utility-bills-europe.html",
    "blog/winter-heating-cee-2025-2026.html",
    "ro/blog/factura-anormal-de-mare-luna-de-luna.html",
    "ro/blog/factura-curent-explicata.html",
    "ro/blog/incalzire-iarna-2025-2026.html",
    "ro/blog/intretinere-bloc-costuri.html",
    "ro/blog/scanare-arhivare-facturi-utilitati-iphone.html",
] + [f"{loc}/blog/sagebills-utility-bills-scanning.html" for loc in ("cz", "de", "es", "fr", "hu", "it", "nl", "pl", "pt", "sv")]

SAGEMEET_BANNER_BLOGS = [
    "blog/sagemeet-transcription-openai.html",
    "ro/blog/transcriere-sedinte-iphone-openai.html",
    "ro/blog/cheie-openai-proprie-byok-notite-sedinta.html",
] + [f"{loc}/blog/sagemeet-transcription-openai.html" for loc in ("cz", "de", "es", "fr", "hu", "it", "nl", "pl", "pt", "sv")]


def rel_of(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def locale_of(rel: str) -> str:
    first = rel.split("/", 1)[0]
    return first if first in LOCALES else "en"


def token_for(rel: str, app: str) -> str:
    loc = locale_of(rel)
    app_name = "sagebills" if app == SAGEBILLS else "sagemeet"
    stem = Path(rel).stem
    if stem == "index":
        token = f"{loc}-home-{app_name}"
    elif stem == "press-kit":
        token = f"{loc}-press-kit-{app_name}"
    elif stem in ("sagebills", "sagemeet"):
        token = f"{loc}-{app_name}"
    elif stem in BLOG_SHORT:
        token = f"{loc}-blog-{BLOG_SHORT[stem]}"
    else:
        raise SystemExit(f"no token rule for {rel}")
    if not re.fullmatch(r"[a-z0-9-]{1,40}", token):
        raise SystemExit(f"bad token {token} for {rel}")
    return token


def tagged(app: str, token: str, html_attr: bool) -> str:
    amp = "&amp;" if html_attr else "&"
    return f"https://apps.apple.com/app/apple-store/id{app}?pt={PT}{amp}ct={token}{amp}mt=8"


def banner_meta(app: str, token: str) -> str:
    return f'<meta name="apple-itunes-app" content="app-id={app}, affiliate-data=pt={PT}&amp;ct={token}&amp;mt=8">'


def html_files() -> list[Path]:
    files = []
    for path in ROOT.rglob("*.html"):
        rel = rel_of(path)
        if rel.startswith(".") or "/." in rel:
            continue
        files.append(path)
    return files


def decode_len(value: str) -> int:
    return len(html.unescape(value))


def read_title(text: str) -> str:
    match = re.search(r"<title>([^<]*)</title>", text)
    if not match:
        raise SystemExit("missing title")
    return match.group(1).strip()


def read_desc(text: str) -> str:
    match = re.search(r'<meta name="description" content="([^"]*)"', text)
    if not match:
        raise SystemExit("missing description")
    return match.group(1).strip()


def replace_urls(text: str, rel: str) -> tuple[str, int]:
    count = 0
    lines = text.splitlines(keepends=True)
    out = []
    for line in lines:
        for app, old in OLD_URL.items():
            if old not in line:
                continue
            start = 0
            while True:
                index = line.find(old, start)
                if index < 0:
                    break
                after = line[index + len(old):index + len(old) + 1]
                if after != '"':
                    raise SystemExit(f"{rel}: untagged URL not at end of a quoted value: {line.strip()}")
                start = index + len(old)
                count += 1
            html_attr = "href=" in line
            json_url = '"url"' in line or '"downloadUrl"' in line
            if html_attr == json_url:
                raise SystemExit(f"{rel}: ambiguous URL context: {line.strip()}")
            line = line.replace(old, tagged(app, token_for(rel, app), html_attr))
        out.append(line)
    return "".join(out), count


def banner_app(rel: str) -> str | None:
    if rel.endswith("/sagebills.html") or rel == "sagebills.html":
        return SAGEBILLS
    if rel.endswith("/sagemeet.html") or rel == "sagemeet.html":
        return SAGEMEET
    if rel in SAGEBILLS_BANNER_BLOGS:
        return SAGEBILLS
    if rel in SAGEMEET_BANNER_BLOGS:
        return SAGEMEET
    return None


def upsert_banner(text: str, rel: str) -> str:
    app = banner_app(rel)
    if app is None:
        if 'name="apple-itunes-app"' in text and re.search(r"app-id=(?:6762021142|6761443109)", text):
            raise SystemExit(f"{rel}: unexpected SageBills/SageMeet banner")
        return text
    token = token_for(rel, app)
    desired = banner_meta(app, token)
    existing = re.findall(r'<meta name="apple-itunes-app" content="[^"]*">', text)
    if len(existing) > 1:
        raise SystemExit(f"{rel}: more than one apple-itunes-app meta")
    if existing:
        current = existing[0]
        if f"app-id={app}" not in current:
            raise SystemExit(f"{rel}: banner is for a different app: {current}")
        if current == desired:
            return text
        bare = f'<meta name="apple-itunes-app" content="app-id={app}">'
        if current != bare:
            raise SystemExit(f"{rel}: banner is neither bare nor the campaign form: {current}")
        return text.replace(current, desired, 1)
    image_lines = [i for i, line in enumerate(text.splitlines()) if '<meta name="twitter:image"' in line]
    if len(image_lines) != 1:
        raise SystemExit(f"{rel}: expected one twitter:image meta, found {len(image_lines)}")
    lines = text.splitlines(keepends=True)
    indent = re.match(r"\s*", lines[image_lines[0]]).group(0)
    lines.insert(image_lines[0] + 1, f"{indent}{desired}\n")
    return "".join(lines)


def replace_ios(text: str, rel: str) -> str:
    if Path(rel).name != "sagemeet.html":
        return text
    found = text.count("iOS 17+")
    if found == 0:
        if text.count("iOS 16+") < 2:
            raise SystemExit(f"{rel}: expected iOS 16+ after a previous run")
        return text
    if found != 2:
        raise SystemExit(f"{rel}: expected exactly two iOS 17+ strings, found {found}")
    return text.replace("iOS 17+", "iOS 16+")


def insert_languages(text: str, rel: str) -> str:
    row = LANG_ROWS.get(rel)
    if row is None:
        return text
    label, names = row
    snippet = f"<dt>{label}</dt><dd>{names}</dd>"
    if snippet in text:
        return text
    lines = text.splitlines(keepends=True)
    hits = [i for i, line in enumerate(lines) if "<dt>" in line and re.search(r"iOS 1[67]\+", line)]
    if len(hits) != 1:
        raise SystemExit(f"{rel}: expected one spec platform row, found {len(hits)}")
    indent = re.match(r"\s*", lines[hits[0]]).group(0)
    lines.insert(hits[0] + 1, f"{indent}<div>{snippet}</div>\n")
    return "".join(lines)


def replace_exact(text: str, old: str, new: str, rel: str, what: str) -> str:
    if old not in text:
        raise SystemExit(f"{rel}: {what} not found: {old}")
    return text.replace(old, new, 1)


def apply_titles(text: str, rel: str) -> tuple[str, str | None]:
    new = TITLES.get(rel)
    if new is None:
        return text, None
    old = read_title(text)
    if old == new:
        return text, None
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", text, re.S)
    h1_text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", h1.group(1))).strip() if h1 else ""
    text = replace_exact(text, f"<title>{old}</title>", f"<title>{new}</title>", rel, "title")
    text = replace_exact(text, f'property="og:title" content="{old}"', f'property="og:title" content="{new}"', rel, "og:title")
    tw = re.search(r'<meta name="twitter:title" content="([^"]*)"', text)
    if not tw:
        raise SystemExit(f"{rel}: missing twitter:title")
    text = replace_exact(
        text,
        f'<meta name="twitter:title" content="{tw.group(1)}"',
        f'<meta name="twitter:title" content="{new}"',
        rel,
        "twitter:title",
    )
    headline = f'"headline": "{old}"'
    if headline in text:
        text = text.replace(headline, f'"headline": "{new}"', 1)
    if h1_text == old and old not in text:
        raise SystemExit(f"{rel}: H1 title was removed")
    if f"<title>{new}</title>" not in text:
        raise SystemExit(f"{rel}: title was not updated")
    return text, old


def apply_descs(text: str, rel: str) -> tuple[str, str | None]:
    new = DESCS.get(rel)
    if new is None:
        return text, None
    old = read_desc(text)
    if old == new:
        return text, None
    text = replace_exact(
        text,
        f'<meta name="description" content="{old}"',
        f'<meta name="description" content="{new}"',
        rel,
        "description",
    )
    for attr in ('property="og:description"', 'name="twitter:description"'):
        needle = f'<meta {attr} content="{old}"'
        if needle in text:
            text = text.replace(needle, f'<meta {attr} content="{new}"', 1)
    ld = f'"description": "{old}"'
    if ld in text:
        text = text.replace(ld, f'"description": "{new}"', 1)
    if old in text:
        raise SystemExit(f"{rel}: old description still present outside the replaced tags")
    return text, old


def validate_copy() -> None:
    titles: dict[str, list[str]] = {}
    descs: dict[str, list[str]] = {}
    errors = []
    for path in html_files():
        rel = rel_of(path)
        text = path.read_text(encoding="utf-8")
        if path.name == "404.html" or re.fullmatch(r"google[0-9a-f]+\.html", path.name):
            continue
        title = TITLES.get(rel, read_title(text))
        desc = DESCS.get(rel, read_desc(text))
        titles.setdefault(title, []).append(rel)
        descs.setdefault(desc, []).append(rel)
        if rel in TITLES and decode_len(title) > 60:
            errors.append(f"{rel}: title is {decode_len(title)} chars: {title}")
        if rel in DESCS:
            n = decode_len(desc)
            if n < 120 or n > 160:
                errors.append(f"{rel}: description is {n} chars: {desc}")
        if rel in TITLES and re.search(r"[^a-z0-9 \-]", ""):
            pass
    for label, bucket in (("title", titles), ("description", descs)):
        for value, files in bucket.items():
            if len(files) > 1:
                errors.append(f"duplicate {label}: {files} :: {value[:80]}")
    if errors:
        raise SystemExit("copy validation failed:\n" + "\n".join(errors))


def main() -> None:
    dry = "--dry-run" in sys.argv
    validate_copy()
    counts: list[tuple[str, int]] = []
    title_report = []
    desc_report = []
    tokens_used: dict[str, str] = {}
    changed = 0
    for path in sorted(html_files(), key=lambda p: rel_of(p)):
        rel = rel_of(path)
        if "sagedocs" in rel:
            original = path.read_text(encoding="utf-8")
            if OLD_URL[SAGEBILLS] in original or OLD_URL[SAGEMEET] in original:
                raise SystemExit(f"{rel}: refused to edit a sagedocs file that contains a target link")
            continue
        original = path.read_text(encoding="utf-8")
        text = original
        text, n = replace_urls(text, rel)
        if n:
            counts.append((rel, n))
        text = upsert_banner(text, rel)
        text = replace_ios(text, rel)
        text = insert_languages(text, rel)
        text, old_title = apply_titles(text, rel)
        text, old_desc = apply_descs(text, rel)
        if old_title is not None:
            title_report.append((rel, old_title, TITLES[rel]))
        if old_desc is not None:
            desc_report.append((rel, old_desc, DESCS[rel]))
        for app, old in OLD_URL.items():
            if old in original or f"apple-store/id{app}" in text:
                if old in original or re.search(rf"apple-store/id{app}\?", text):
                    tokens_used[f"{rel} {app}"] = token_for(rel, app)
        if text != original:
            changed += 1
            if not dry:
                path.write_text(text, encoding="utf-8")
        if "6762064711" in text and "6762064711" not in original:
            raise SystemExit(f"{rel}: script introduced a SageDocs id")
    print(f"files changed: {changed}{' (dry-run)' if dry else ''}")
    print("replacements:")
    total = 0
    for rel, n in counts:
        total += n
        print(f"{n:3} {rel}")
    print(f"TOTAL {total}")
    print("tokens:")
    for key in sorted(tokens_used):
        print(f"{tokens_used[key]:28} {key}")
    print("titles:")
    for rel, old, new in title_report:
        print(f"{rel}\t{decode_len(old)}\t{old}\t{decode_len(new)}\t{new}")
    print("descriptions:")
    for rel, old, new in desc_report:
        print(f"{rel}\t{decode_len(old)}\t{old}\t{decode_len(new)}\t{new}")


if __name__ == "__main__":
    main()
