import shutil
from copy import deepcopy
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

DESKTOP = Path(r"C:\Users\marcenuk\Desktop")
TEMPLATE = DESKTOP / "Академия пути" / "АОС_М1" / "Выбор группы (вклад в поток).xlsx"
RAW = next(DESKTOP.glob("anketolog-report-*.xlsx"))
BACKUP = Path(r"C:\Users\marcenuk\AppData\Local\Temp\opencode") / "backup_Выбор группы (вклад в поток).xlsx"
SHEET_NAME = "По анкете ОС (М4)"
HIDDEN_MARK = "СКРЫТ"
FIRST_DATA_ROW = 2
LAST_DATA_ROW = 25
TOTALS_ROW = 26
RANK_HEADER_ROW = 29
RANK_FIRST_ROW = 30
HIDDEN_COLONNA = "J"  # столбец Касумова в сырых данных


def norm(value):
    if value is None:
        return ""
    return " ".join(str(value).split()).lower().replace("ё", "е")


def first_two(value):
    parts = str(value).split()
    return " ".join(parts[:2]).lower() if len(parts) >= 2 else str(value).lower()


def main():
    BACKUP.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(TEMPLATE, BACKUP)

    tpl_wb = openpyxl.load_workbook(TEMPLATE)
    tpl = tpl_wb.worksheets[0]
    roster = [tpl.cell(1, c).value for c in range(4, 28)]
    assert all(roster), "Пустой ФИО в шапке образца"

    raw_wb = openpyxl.load_workbook(RAW)
    raw = raw_wb.worksheets[0]
    raw_names = [raw.cell(2, c).value for c in range(2, raw.max_column + 1)]
    assert len(raw_names) == len(roster), (len(raw_names), len(roster))
    for i, (a, b) in enumerate(zip(raw_names, roster), start=1):
        assert norm(a) == norm(b), f"Ростер расходится на позиции {i}: {a!r} vs {b!r}"

    # 1. Определяем скрытые (выбывшие) колонки и голоса
    votes = {name: 0 for name in roster}
    hidden = {name: 0 for name in roster}
    label_mismatch = []
    respondent_rows = []
    for r in range(4, raw.max_row + 1):
        respondent = raw.cell(r, 1).value
        if respondent is None or str(respondent).strip() == "":
            continue
        respondent_rows.append((r, respondent))
        for col, name in enumerate(raw_names, start=2):
            value = raw.cell(r, col).value
            if value is None or (isinstance(value, str) and value.strip() == ""):
                continue
            if isinstance(value, str) and value.strip().upper() == HIDDEN_MARK:
                hidden[name] += 1
                continue
            if norm(value) != norm(name):
                label_mismatch.append((r, name, value))
            votes[name] += 1

    withdrawn = {name for name in roster if hidden[name] > 0 and votes[name] == 0}
    assert withdrawn == {roster[8]}, f"Неожиданный список выбывших: {withdrawn}"

    # 2. Сопоставляем респондентов с ростером (сначала полное ФИО, затем Фамилия+Имя)
    by_full = {norm(n): n for n in roster}
    respondents = []
    for r, respondent in respondent_rows:
        key = norm(respondent)
        if key in by_full:
            respondents.append(by_full[key])
            continue
        matches = [n for n in roster if first_two(n) == first_two(respondent)]
        assert len(matches) == 1, f"Не сопоставлен респондент {respondent!r}: {matches}"
        respondents.append(matches[0])
    assert len(set(respondents)) == len(respondents), "Дубли респондентов"

    # 3. Матрица голосов: строка = голосующий, колонка = оцениваемый
    matrix = {name: {other: 0 for other in roster} for name in roster}
    for (r, _respondent), voter in zip(respondent_rows, respondents):
        for col, name in enumerate(raw_names, start=2):
            value = raw.cell(r, col).value
            if value is None or (isinstance(value, str) and value.strip() == ""):
                continue
            if isinstance(value, str) and value.strip().upper() == HIDDEN_MARK:
                continue
            matrix[voter][name] = 1

    # 4. Новый лист с полной копией оформления
    if SHEET_NAME in tpl_wb.sheetnames:
        del tpl_wb[SHEET_NAME]
    ws = tpl_wb.create_sheet(SHEET_NAME, 1)

    for letter, dim in tpl.column_dimensions.items():
        ws.column_dimensions[letter].width = dim.width
        ws.column_dimensions[letter].hidden = dim.hidden
    for idx, dim in tpl.row_dimensions.items():
        ws.row_dimensions[idx].height = dim.height

    for row in tpl.iter_rows(min_row=1, max_row=53, min_col=1, max_col=27):
        for cell in row:
            target = ws.cell(cell.row, cell.column)
            if cell.has_style:
                target._style = deepcopy(cell._style)

    # 5. Значения
    ws["A1"] = tpl["A1"].value
    ws["B1"] = tpl["B1"].value
    ws["C1"] = tpl["C1"].value
    for col, name in enumerate(roster, start=4):
        ws.cell(1, col).value = name

    for idx, name in enumerate(roster):
        r = FIRST_DATA_ROW + idx
        ws.cell(r, 1).value = idx + 1
        ws.cell(r, 2).value = None if name in respondents else "н"
        ws.cell(r, 3).value = name
        for col, other in enumerate(roster, start=4):
            ws.cell(r, col).value = matrix[name][other]

    ws.cell(TOTALS_ROW, 2).value = '=COUNTIF(B2:B25, "н")'
    for col in range(4, 4 + len(roster)):
        letter = get_column_letter(col)
        ws.cell(TOTALS_ROW, col).value = f"=SUM({letter}{FIRST_DATA_ROW}:{letter}{LAST_DATA_ROW})"

    ws.cell(RANK_HEADER_ROW, 3).value = "ФИО"
    ws.cell(RANK_HEADER_ROW, 4).value = "Голоса"
    ws.cell(RANK_HEADER_ROW, 5).value = "Балл"

    last_rank_row = RANK_FIRST_ROW + len(roster) - 1
    vote_range = f"$D${RANK_FIRST_ROW}:$D${last_rank_row}"
    for idx, name in enumerate(roster):
        r = RANK_FIRST_ROW + idx
        col = 4 + roster.index(name)
        ws.cell(r, 3).value = name
        ws.cell(r, 4).value = f"={get_column_letter(col)}{TOTALS_ROW}"
        place = f"SUMPRODUCT(({vote_range}>D{r})/COUNTIF({vote_range},{vote_range}))+1"
        ws.cell(r, 5).value = (
            f'=IF(D{r}=0,0,'
            f'IF({place}<1.5,2,IF({place}<2.5,1.5,IF({place}<3.5,1,0.5))))'
        )

    # 6. Условное форматирование и вид листа
    for cf in tpl.conditional_formatting:
        for rule in cf.rules:
            ws.conditional_formatting.add(str(cf.sqref), deepcopy(rule))
    ws.freeze_panes = tpl.freeze_panes
    ws.auto_filter.ref = tpl.auto_filter.ref
    ws.sheet_view.zoomScale = tpl.sheet_view.zoomScale
    ws.sheet_view.showGridLines = tpl.sheet_view.showGridLines

    # 7. Пометка выбывшего
    withdrawn_name = next(iter(withdrawn))
    mark_row = RANK_FIRST_ROW + roster.index(withdrawn_name)
    ws.cell(mark_row, 5).value = 0
    name_cell = ws.cell(mark_row, 3)
    name_cell.font = Font(name=name_cell.font.name, size=name_cell.font.size, bold=True, strike=True, color="FF808080")
    note_row = last_rank_row + 2
    note = ws.cell(note_row, 3)
    note.value = f"{withdrawn_name} выбыл из программы — баллы не начисляются."
    note.font = Font(name="Times New Roman", size=10, italic=True, color="FF808080")
    ws.row_dimensions[mark_row].height = tpl.row_dimensions[mark_row].height

    tpl_wb.save(TEMPLATE)

    print("saved", TEMPLATE)
    print("backup", BACKUP)
    print("respondents", len(respondents), "withdrawn", sorted(withdrawn))
    print("total_votes", sum(votes.values()))
    if label_mismatch:
        print("LABEL MISMATCH", label_mismatch)
    print("votes:", {n: votes[n] for n in roster})


if __name__ == "__main__":
    main()
