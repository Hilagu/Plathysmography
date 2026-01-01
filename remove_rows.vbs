Set fso = CreateObject("Scripting.FileSystemObject")
Set excel = CreateObject("Excel.Application")

excel.Visible = False
excel.DisplayAlerts = False

folderPath = fso.GetParentFolderName(WScript.ScriptFullName)

Set folder = fso.GetFolder(folderPath)
For Each file In folder.Files
    If LCase(fso.GetExtensionName(file.Name)) = "xlsx" Then
        WScript.Echo "Processing: " & file.Name
        
        Set workbook = excel.Workbooks.Open(file.Path)
        
        For Each worksheet In workbook.Worksheets
            Set usedRange = worksheet.UsedRange
            rowCount = usedRange.Rows.Count
            
            ' Delete the last 3 rows
            If rowCount >= 3 Then
                worksheet.Rows(rowCount).Delete
                worksheet.Rows(rowCount - 1).Delete
                worksheet.Rows(rowCount - 2).Delete
                WScript.Echo "  Deleted rows " & (rowCount - 2) & ", " & (rowCount - 1) & ", " & rowCount
            ElseIf rowCount > 0 Then
                For i = rowCount To 1 Step -1
                    worksheet.Rows(i).Delete
                Next
                WScript.Echo "  Deleted all " & rowCount & " rows (less than 3 rows existed)"
            End If
        Next
        
        workbook.Save
        workbook.Close
        WScript.Echo "  Saved: " & file.Name
    End If
Next

excel.Quit
Set excel = Nothing
Set fso = Nothing

WScript.Echo "Done! All files processed."
