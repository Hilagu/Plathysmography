Set fso = CreateObject("Scripting.FileSystemObject")
Set excel = CreateObject("Excel.Application")

excel.Visible = False
excel.DisplayAlerts = False

folderPath = fso.GetParentFolderName(WScript.ScriptFullName)
filePath = folderPath & "\11d_evening.xlsx"

WScript.Echo "Processing: 11d_evening.xlsx"

Set workbook = excel.Workbooks.Open(filePath)

For Each worksheet In workbook.Worksheets
    Set usedRange = worksheet.UsedRange
    rowCount = usedRange.Rows.Count
    
    If rowCount >= 3 Then
        worksheet.Rows(rowCount).Delete
        worksheet.Rows(rowCount - 1).Delete
        worksheet.Rows(rowCount - 2).Delete
        WScript.Echo "  Sheet: " & worksheet.Name & " - Deleted rows " & (rowCount - 2) & ", " & (rowCount - 1) & ", " & rowCount
    End If
Next

workbook.Save
workbook.Close

excel.Quit
Set excel = Nothing
Set fso = Nothing

WScript.Echo "Done!"

