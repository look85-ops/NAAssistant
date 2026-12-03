"""Считает воронку поиска работы из career/market/applications-log.md.

Читает таблицу в разделе «## Отклики», считает этапы, конверсии, отказы
(явные и пассивные после 14 дней тишины) и разбивку по резюме/каналу.
С флагом --write вставляет готовый срез между маркерами FUNNEL в журнал.
"""

import argparse
import re
import sys
from collections import OrderedDict
from datetime import date

LOG = "career/market/applications-log.md"
PASSIVE_DAYS = 14
STAGES = ["0", "1", "2", "3", "4", "5", "6"]
STAGE_NAMES = {
    "0": "0 · отклик",
    "1": "1 · просмотрено",
    "2": "2 · ответ/скрининг",
    "3": "3 · интервью",
    "4": "4 · тест/техсекция",
    "5": "5 · финал",
    "6": "6 · оффер",
}

DATE_RE = re.compile(r"^\d{2}\.\d{2}$")
LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")


def parse_date(raw, today):
    day, month = (int(x) for x in raw.split("."))
    year = today.year
    if (month, day) > (today.month, today.day):
        year -= 1
    return date(year, month, day)


def norm_resume(value):
    s = value.lower()
    if "150" in s:
        return "150k (скрытое)"
    if "180" in s:
        return "180k (видимое)"
    if s.strip() == "by" or "br" in s:
        return "BY (rabota.by)"
    return "— (не указано)"


def norm_channel(value):
    s = value.lower()
    if "hh" in s:
        return "hh.ru"
    if "rabota" in s:
        return "rabota.by"
    return "— (не указано)"


def load_rows(text, today):
    section = text.split("## Отклики", 1)[1].split("\n## ", 1)[0]
    rows = []
    for line in section.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) != 9 or not DATE_RE.match(cells[0]):
            continue
        try:
            stage = int(cells[5])
        except ValueError:
            continue
        rows.append(
            {
                "applied": parse_date(cells[0], today),
                "company": LINK_RE.sub(r"\1", cells[1]),
                "channel": norm_channel(cells[3]),
                "resume": norm_resume(cells[4]),
                "stage": stage,
                "movement": parse_date(cells[6], today),
                "outcome": cells[7].lower(),
                "reason": cells[8],
            }
        )
    return rows


def pct(num, den):
    return "—" if den == 0 else f"{num / den * 100:.0f}%"


def build_block(rows, today):
    total = len(rows)
    reached = {s: sum(1 for r in rows if r["stage"] >= s) for s in range(0, 7)}

    explicit = [r for r in rows if "отказ" in r["outcome"]]
    passive = [
        r
        for r in rows
        if r["stage"] == 1
        and "отказ" not in r["outcome"]
        and (today - r["movement"]).days >= PASSIVE_DAYS
    ]
    passive_set = {id(r) for r in passive}
    silence = [r for r in rows if r["stage"] == 0]
    active = [
        r
        for r in rows
        if "отказ" not in r["outcome"] and id(r) not in passive_set and r["stage"] != 0
    ]

    lines = []
    lines.append(f"_Обновлено: {today.isoformat()} · всего **{total}** отклика_")
    lines.append("")

    bottleneck = None
    for s in range(1, 7):
        den, num = reached[s - 1], reached[s]
        if den > 0 and num == 0:
            bottleneck = s
            break
    if bottleneck:
        lines.append(
            f"**Узкое место: {STAGE_NAMES[str(bottleneck - 1)].split(' · ')[1]} → "
            f"{STAGE_NAMES[str(bottleneck)].split(' · ')[1]} (0 из {reached[bottleneck - 1]}).**"
        )
    else:
        weakest = min(
            ((s, reached[s - 1], reached[s]) for s in range(1, 7) if reached[s - 1] > 0),
            key=lambda x: x[2] / x[1],
            default=None,
        )
        if weakest:
            s, den, num = weakest
            lines.append(
                f"**Слабейший стык: {STAGE_NAMES[str(s - 1)].split(' · ')[1]} → "
                f"{STAGE_NAMES[str(s)].split(' · ')[1]} ({num} из {den}, {pct(num, den)}).**"
            )
    lines.append("")

    lines.append("| Этап | Дошло | Доля от откликов |")
    lines.append("|---|---|---|")
    for s in STAGES:
        n = reached[int(s)]
        lines.append(f"| {STAGE_NAMES[s]} | {n} | {pct(n, total)} |")
    lines.append("")

    lines.append("| Стык | Конверсия |")
    lines.append("|---|---|")
    lows = ["отклик", "просмотр", "ответ", "интервью", "тест", "финал"]
    for s in range(1, 7):
        den, num = reached[s - 1], reached[s]
        lines.append(
            f"| {lows[s - 1]} → {STAGE_NAMES[str(s)].split(' · ')[1]} | {num}/{den} = {pct(num, den)} |"
        )
    lines.append("")

    lines.append("| Исход | Кол-во |")
    lines.append("|---|---|")
    lines.append(f"| явный отказ | {len(explicit)} |")
    lines.append(f"| пассивный отказ ({PASSIVE_DAYS}+ дней тишины) | {len(passive)} |")
    lines.append(f"| тишина (не просмотрено) | {len(silence)} |")
    lines.append(f"| активные в игре | {len(active)} |")
    lines.append("")

    if passive:
        names = ", ".join(r["company"] for r in passive)
        lines.append(f"_Пассивные отказы (пора закрыть): {names}._")
        lines.append("")

    for title, key, order in [
        ("По резюме", "resume", ["150k (скрытое)", "180k (видимое)", "BY (rabota.by)", "— (не указано)"]),
        ("По каналу", "channel", ["hh.ru", "rabota.by", "— (не указано)"]),
    ]:
        groups = OrderedDict((k, []) for k in order)
        for r in rows:
            groups.setdefault(r[key], []).append(r)
        lines.append(f"### {title}")
        lines.append("")
        lines.append("| Группа | Откликов | Просмотрено | Ответ+ | Явный отказ | Пассив |")
        lines.append("|---|---|---|---|---|---|")
        for k, items in groups.items():
            if not items:
                continue
            viewed = sum(1 for r in items if r["stage"] >= 1)
            answered = sum(1 for r in items if r["stage"] >= 2)
            ex = sum(1 for r in items if "отказ" in r["outcome"])
            ps = sum(1 for r in items if id(r) in passive_set)
            lines.append(
                f"| {k} | {len(items)} | {viewed} | {answered} | {ex} | {ps} |"
            )
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="вставить срез в журнал")
    ap.add_argument("--today", help="дата среза YYYY-MM-DD (по умолчанию сегодня)")
    args = ap.parse_args()

    today = date.fromisoformat(args.today) if args.today else date.today()

    with open(LOG, encoding="utf-8") as f:
        text = f.read()

    rows = load_rows(text, today)
    if not rows:
        raise SystemExit("Не нашёл строк откликов в разделе ## Отклики")

    block = build_block(rows, today)
    print(block)

    if args.write:
        pattern = re.compile(r"(<!-- FUNNEL:BEGIN -->\n)(.*?)(<!-- FUNNEL:END -->)", re.S)
        if not pattern.search(text):
            raise SystemExit("Не нашёл маркеры FUNNEL:BEGIN / FUNNEL:END")
        text = pattern.sub(lambda m: m.group(1) + block + m.group(3), text, count=1)
        with open(LOG, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print(f"Срез записан в {LOG}", flush=True)


if __name__ == "__main__":
    main()
