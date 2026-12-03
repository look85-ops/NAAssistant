"""Свежие релевантные вакансии L&D за период «пятница — сегодня».

hh.ru: SSR JSON (HH-Lux-InitialState) — надёжнее парсинга карточек, даёт
даты, ЗП, формат и ссылку. rabota.by: тот же движок, рынок Беларуси.
"""

import html
import json
import re
import time
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import quote

import requests

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

QUERIES = [
    "методист образовательных программ",
    "методолог образовательных программ",
    "менеджер по обучению",
    "специалист по обучению",
    "менеджер по развитию персонала",
    "продюсер образовательных программ",
    "L&D",
    "T&D",
    "learning and development",
    "руководитель обучения",
]

INCLUDE = [
    "обучен", "методист", "методолог", "тренер", "развит", "l&d", "t&d",
    "learning", "training", "образовательн", "продюсер образоват", "edtech",
    "корпоративн",
]
EXCLUDE = [
    "преподавател", "репетитор", "учител", "менеджер по продажам", "продаж",
    "фитнес", "тренер по продажам", "куратор", "коуч", "водител", "бухгалтер",
    "маркетинг", "запуск", "инфобизнес", "смм", "smm", "рекрутер", "подбор",
    "по персоналу", "hrd", "директор по персоналу", "детск", "дошкольн",
    "логопед", "косметолог", "футбол", "machine learning", "нейросет",
    "стажировк", "адаптаци", "менеджер по работе с клиент",
]

BASE = Path(__file__).resolve().parent.parent
TODAY = date.today()
FRIDAY = TODAY - timedelta(days=(TODAY.weekday() - 4) % 7)


def extract_vacancies(page_text):
    m = re.search(r'id="HH-Lux-InitialState">(.*?)</template>', page_text, re.S)
    if not m:
        return []
    try:
        data = json.loads(html.unescape(m.group(1)))
    except json.JSONDecodeError:
        return []
    return data.get("vacancySearchResult", {}).get("vacancies", [])


def fmt_salary(comp):
    if not comp:
        return ""
    cur = {"RUR": "₽", "BYR": "Br", "USD": "$", "EUR": "€", "KZT": "₸"}.get(
        comp.get("currencyCode"), comp.get("currencyCode", "")
    )
    frm, to = comp.get("from"), comp.get("to")
    if frm and to:
        return f"{frm}–{to} {cur}"
    if frm:
        return f"от {frm} {cur}"
    if to:
        return f"до {to} {cur}"
    return ""


def norm(v, source):
    name = v.get("name", "").strip()
    company = ""
    c = v.get("company") or v.get("employer") or {}
    if isinstance(c, dict):
        company = c.get("name") or c.get("visibleName") or ""
    comp = v.get("compensation") or {}
    area = (v.get("area") or {}).get("name", "")
    link = (v.get("links") or {}).get("desktop", "")
    src = "rabota.by" if "rabota.by/vacancy" in link else "hh.ru"
    pub = (v.get("publicationTime") or {}).get("$", "")[:10]
    formats = []
    for wf in v.get("workFormats") or []:
        formats.extend(wf.get("workFormatsElement", []))
    return {
        "id": v.get("vacancyId"),
        "source": src,
        "name": name,
        "company": company,
        "salary": fmt_salary(comp),
        "area": area,
        "format": ", ".join(formats),
        "published": pub,
        "responses": v.get("totalResponsesCount") or v.get("responsesCount") or 0,
        "link": link,
    }


def relevant(name, company):
    txt = (name + " " + company).lower()
    if any(x in txt for x in EXCLUDE):
        return False
    return any(x in txt for x in INCLUDE)


def collect(host, page_tpl, remote, source):
    seen = {}
    for q in QUERIES:
        url = page_tpl.format(q=quote(q))
        try:
            r = requests.get(url, headers=HEADERS, timeout=20)
        except requests.RequestException:
            continue
        if r.status_code != 200:
            continue
        for v in extract_vacancies(r.text):
            item = norm(v, source)
            if not item["link"] or not relevant(item["name"], item["company"]):
                continue
            if item["published"] < FRIDAY.isoformat():
                continue
            seen[item["id"] or item["link"]] = item
        time.sleep(0.5)
    return seen


def main():
    hh_tpl = (
        "https://hh.ru/search/vacancy?text={q}&schedule=remote"
        f"&date_from={FRIDAY}&date_to={TODAY}&items_on_page=50&order_by=publication_time"
    )
    by_tpl = (
        "https://rabota.by/search/vacancy?text={q}"
        f"&date_from={FRIDAY}&date_to={TODAY}&items_on_page=50&order_by=publication_time"
    )

    items = {}
    items.update(collect("hh.ru", hh_tpl, True, "hh.ru"))
    items.update(collect("rabota.by", by_tpl, False, "rabota.by"))

    rows = sorted(items.values(), key=lambda x: (x["published"], x["source"]), reverse=True)

    lines = [
        f"# Свежие вакансии L&D: {FRIDAY} — {TODAY}",
        "",
        f"Найдено релевантных: **{len(rows)}** (hh.ru — {sum(1 for r in rows if r['source']=='hh.ru')}, "
        f"rabota.by — {sum(1 for r in rows if r['source']=='rabota.by')}).",
        "",
        "| Дата | Вакансия | Компания | ЗП | Локация | Формат | Откликов | Источник |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['published']} | [{r['name']}]({r['link']}) | {r['company']} | "
            f"{r['salary'] or '—'} | {r['area']} | {r['format'] or '—'} | "
            f"{r['responses'] or '—'} | {r['source']} |"
        )

    out_md = BASE / "career" / "market" / f"fresh_{TODAY}.md"
    out_json = BASE / "career" / "market" / f"fresh_{TODAY}.json"
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    out_json.write_text(
        json.dumps({"from": str(FRIDAY), "to": str(TODAY), "items": rows}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"{len(rows)} vacancies -> {out_md.name}")


if __name__ == "__main__":
    main()
