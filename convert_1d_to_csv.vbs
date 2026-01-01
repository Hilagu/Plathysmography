Set fso = CreateObject("Scripting.FileSystemObject")
Set excel = CreateObject("Excel.Application")

excel.Visible = False
excel.DisplayAlerts = False

folderPath = fso.GetParentFolderName(WScript.ScriptFullName)
filePath = folderPath & "\1d.xlsx"

WScript.Echo "Converting: 1d.xlsx to CSV"

Set workbook = excel.Workbooks.Open(filePath)

For Each worksheet In workbook.Worksheets
    csvPath = folderPath & "\1d_" & worksheet.Name & ".csv"
    worksheet.Copy
    excel.ActiveWorkbook.SaveAs csvPath, 6 ' 6 = xlCSV
    excel.ActiveWorkbook.Close False
    WScript.Echo "  Saved: 1d_" & worksheet.Name & ".csv"
Next

workbook.Close False

excel.Quit
Set excel = Nothing
Set fso = Nothing

WScript.Echo "Done!"

