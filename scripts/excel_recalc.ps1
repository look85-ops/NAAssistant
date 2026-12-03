$ErrorActionPreference = "Stop"
$path = "C:\Users\marcenuk\Desktop\" + [char]0x0410 + [char]0x043a + [char]0x0430 + [char]0x0434 + [char]0x0435 + [char]0x043c + [char]0x0438 + [char]0x044f + " " + [char]0x043f + [char]0x0443 + [char]0x0442 + [char]0x0438 + "\" + [char]0x0410 + [char]0x041e + [char]0x0421 + "_" + [char]0x041c + "1\" + [char]0x0412 + [char]0x044b + [char]0x0431 + [char]0x043e + [char]0x0440 + " " + [char]0x0433 + [char]0x0440 + [char]0x0443 + [char]0x043f + [char]0x043f + [char]0x044b + " (" + [char]0x0432 + [char]0x043a + [char]0x043b + [char]0x0430 + [char]0x0434 + " " + [char]0x0432 + " " + [char]0x043f + [char]0x043e + [char]0x0442 + [char]0x043e + [char]0x043a + ").xlsx"
$out = "C:\Users\marcenuk\AppData\Local\Temp\opencode\excel_recalc.tsv"

$excel = New-Object -ComObject Excel.Application
$excel.Visible = $false
$excel.DisplayAlerts = $false
try {
    $wb = $excel.Workbooks.Open($path)
    $excel.CalculateFullRebuild()
    $ws = $wb.Worksheets.Item(2)

    $lines = New-Object System.Collections.Generic.List[string]
    $lines.Add(("SHEETS`t" + $wb.Worksheets.Count))
    $lines.Add(("NAME`t" + $ws.Name))
    $lines.Add(("B26`t" + $ws.Range("B26").Value2))

    for ($c = 4; $c -le 27; $c++) {
        $addr = $ws.Cells.Item(26, $c).Address($false, $false)
        $lines.Add(("TOT`t" + $addr + "`t" + $ws.Cells.Item(26, $c).Value2))
    }
    for ($r = 30; $r -le 53; $r++) {
        $d = $ws.Cells.Item($r, 4).Value2
        $e = $ws.Cells.Item($r, 5).Value2
        $lines.Add(("RANK`t" + $r + "`t" + $d + "`t" + $e))
    }
    $lines | Set-Content -LiteralPath $out -Encoding UTF8

    $wb.Save()
    $wb.Close($false)
    Write-Output "RECALC_OK"
}
finally {
    $excel.Quit()
    [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($excel)
}
