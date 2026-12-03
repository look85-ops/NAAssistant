import json
from pathlib import Path

import openpyxl

DESKTOP = Path(r"C:\Users\marcenuk\Desktop")
CURRENT = DESKTOP / "Академия пути" / "АОС_М1" / "Выбор группы (вклад в поток).xlsx"
BACKUP = Path(r"C:\Users\marcenuk\AppData\Local\Temp\opencode") / "backup_Выбор группы (вклад в поток).xlsx"
RAW = next(DESKTOP.glob("anketolog-report-*.xlsx"))
OUT = Path(r"C:\Users\marcenuk\AppData\Local\Temp\opencode\verify_m4.txt")

lines = []


def out(text=""):
    lines.append(str(text))


def norm(v):
    return "" if v is None else " ".join(str(v).split()).lower().replace("ё", "е")


def style_fp(cell):
    f, fill, b, a = cell.font, cell.fill, cell.border, cell.alignment
    color = None
    if f.color is not None:
        color = (str(f.color.type), str(f.color.rgb), str(f.color.theme), round(float(f.color.tint or 0), 6))
    fill_fp = None
    if fill is not None and fill.fill_type:
        sc = fill.start_color
        fill_fp = (str(fill.fill_type), str(sc.type), str(sc.rgb), str(sc.theme), round(float(sc.tint or 0), 6))
    border_fp = tuple(
        (getattr(b, side).style if getattr(b, side) else None) for side in ("left", "right", "top", "bottom")
    )
    return (
        f.name, f.size, bool(f.bold), bool(f.italic), bool(f.strike), color,
        fill_fp, border_fp,
        a.horizontal, a.vertical, bool(a.wrap_text), a.text_rotation,
        cell.number_format,
    )


cur = openpyxl.load_workbook(CURRENT, data_only=False)
cur_v = openpyxl.load_workbook(CURRENT, data_only=True)
old = openpyxl.load_workbook(BACKUP, data_only=False)
raw_wb = openpyxl.load_workbook(RAW)
raw = raw_wb.worksheets[0]

m1 = cur["По анкете ОС (М1)"]
m4 = cur["По анкете ОС (М4)"]
m4v = cur_v["По анкете ОС (М4)"]
m1_old = old["По анкете ОС (М1)"]

out(f"CURRENT: {CURRENT}")
out(f"SHEETS: {json.dumps(cur.sheetnames, ensure_ascii=False)}")

# 1. Original sheet unchanged
diff_values = []
diff_styles = []
for row in range(1, 54):
    for col in range(1, 32):
        a = m1.cell(row, col)
        b = m1_old.cell(row, col)
        if a.value != b.value:
            diff_values.append((a.coordinate, b.value, a.value))
        if style_fp(a) != style_fp(b):
            diff_styles.append(a.coordinate)
out("")
out(f"M1 sheet values diff: {len(diff_values)}")
for d in diff_values[:10]:
    out("  " + json.dumps(d, ensure_ascii=False))
out(f"M1 sheet style diff: {len(diff_styles)} {diff_styles[:10]}")

# 2. Independent recomputation from raw
raw_names = [raw.cell(2, c).value for c in range(2, raw.max_column + 1)]
respondent_rows = []
for r in range(4, raw.max_row + 1):
    if raw.cell(r, 1).value:
        respondent_rows.append(r)

roster = [m4.cell(1, c).value for c in range(4, 28)]
out("")
out(f"roster(len={len(roster)}): {json.dumps(roster, ensure_ascii=False)}")

votes = {n: 0 for n in roster}
for r in respondent_rows:
    for col, name in enumerate(raw_names, start=2):
        v = raw.cell(r, col).value
        if v is None or (isinstance(v, str) and v.strip() == ""):
            continue
        if isinstance(v, str) and v.strip().upper() == "СКРЫТ":
            continue
        assert norm(v) == norm(name), ("label mismatch", r, name, v)
        votes[name] += 1

distinct = sorted(set(votes.values()), reverse=True)
def expected_score(v):
    if v == 0:
        return 0
    place = distinct.index(v) + 1
    return (2, 1.5, 1)[place - 1] if place <= 3 else 0.5

problems = []
for idx, name in enumerate(roster):
    r = 30 + idx
    cell_name = m4.cell(r, 3).value
    got_votes = m4v.cell(r, 4).value
    got_score = m4v.cell(r, 5).value
    exp_votes = votes[name]
    exp_score = expected_score(exp_votes)
    if norm(cell_name) != norm(name):
        problems.append(("name", r, name, cell_name))
    if got_votes != exp_votes:
        problems.append(("votes", r, name, exp_votes, got_votes))
    if abs((got_score or 0) - exp_score) > 1e-9:
        problems.append(("score", r, name, exp_score, got_score))

out("")
out(f"RANKING problems: {len(problems)}")
for p in problems:
    out("  " + json.dumps(p, ensure_ascii=False))
out(f"total votes expected={sum(votes.values())} n_table={m4v['B26'].value}")
out(f"total score={sum(expected_score(votes[n]) for n in roster)}")

# 3. Matrix check: row of each respondent must match raw selections
resp_by_norm = {norm(n): n for n in roster}
matrix_problems = []
for r in respondent_rows:
    respondent = raw.cell(r, 1).value
    key = norm(respondent)
    matched = resp_by_norm.get(key)
    if matched is None:
        cands = [n for n in roster if " ".join(str(n).split()[:2]).lower() == " ".join(str(respondent).split()[:2]).lower()]
        if len(cands) == 1:
            matched = cands[0]
    if matched is None:
        matrix_problems.append(("respondent_unmatched", r, respondent))
        continue
    sheet_row = 2 + roster.index(matched)
    selected = set()
    for col, name in enumerate(raw_names, start=2):
        v = raw.cell(r, col).value
        if v is None or (isinstance(v, str) and v.strip() == ""):
            continue
        if isinstance(v, str) and v.strip().upper() == "СКРЫТ":
            continue
        selected.add(name)
    for col, name in enumerate(roster, start=4):
        got = m4.cell(sheet_row, col).value
        exp = 1 if name in selected else 0
        if got != exp:
            matrix_problems.append(("cell", sheet_row, name, exp, got))
out("")
out(f"MATRIX problems: {len(matrix_problems)}")
for p in matrix_problems[:15]:
    out("  " + json.dumps(p, ensure_ascii=False))

# 4. 'н' marks
marked = [roster[i] for i in range(len(roster)) if m4.cell(2 + i, 2).value == "н"]
respondents = set()
for r in respondent_rows:
    respondent = raw.cell(r, 1).value
    for n in roster:
        if norm(n) == norm(respondent) or " ".join(n.split()[:2]).lower() == " ".join(str(respondent).split()[:2]).lower():
            respondents.add(n)
for n in roster:
    if norm(n) in {norm(x) for x in respondents}:
        continue
    if n not in marked:
        out(f"  missing 'н' for {n}")
out(f"'н' count={len(marked)} (expected {len(roster) - len(respondents)})")

# 5. Formatting parity
tpl = m1
diff_style = []
for row in range(1, 54):
    for col in range(1, 28):
        a = tpl.cell(row, col)
        b = m4.cell(row, col)
        if style_fp(a) != style_fp(b):
            diff_style.append((b.coordinate, style_fp(a), style_fp(b)))
out("")
out(f"STYLE diffs vs template: {len(diff_style)}")
for d in diff_style[:12]:
    out("  " + json.dumps(d, ensure_ascii=False))

width_diff = []
for letter in set(list(tpl.column_dimensions) + list(m4.column_dimensions)):
    wa = tpl.column_dimensions[letter].width
    wb_ = m4.column_dimensions[letter].width
    if wa != wb_:
        width_diff.append((letter, wa, wb_))
out(f"COLUMN width diffs: {width_diff}")
height_diff = []
for idx in set(list(tpl.row_dimensions) + list(m4.row_dimensions)):
    ha = tpl.row_dimensions[idx].height
    hb = m4.row_dimensions[idx].height
    if ha != hb:
        height_diff.append((idx, ha, hb))
out(f"ROW height diffs: {height_diff}")
out(f"freeze: tpl={tpl.freeze_panes} new={m4.freeze_panes}")
out(f"filter: tpl={tpl.auto_filter.ref} new={m4.auto_filter.ref}")
out(f"zoom: tpl={tpl.sheet_view.zoomScale} new={m4.sheet_view.zoomScale}")
out(f"gridlines: tpl={tpl.sheet_view.showGridLines} new={m4.sheet_view.showGridLines}")
cf_tpl = [(str(cf.sqref), len(cf.rules)) for cf in tpl.conditional_formatting]
cf_new = [(str(cf.sqref), len(cf.rules)) for cf in m4.conditional_formatting]
out(f"CF: tpl={cf_tpl} new={cf_new}")

# 6. Withdrawn marking
kas_row = 2 + roster.index("Касумов Алихан Адилович")
out("")
out(f"Kasumov matrix row={kas_row} values={[m4.cell(kas_row, c).value for c in range(4, 28)]}")
kas_rank_row = 30 + roster.index("Касумов Алихан Адилович")
out(f"Kasumov rank row={kas_rank_row} name={m4.cell(kas_rank_row,3).value!r} strike={m4.cell(kas_rank_row,3).font.strike} votes={m4v.cell(kas_rank_row,4).value} score={m4v.cell(kas_rank_row,5).value}")
out(f"note row 55: {m4.cell(55,3).value!r}")
out(f"E29 comment: {m4['E29'].comment}")
out(f"Kasumov column total L26={m4v['L26'].value}")

OUT.write_text("\n".join(lines), encoding="utf-8")
print("ok", OUT)
