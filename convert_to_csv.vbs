Set fso = CreateObject("Scripting.FileSystemObject")
Set excel = CreateObject("Excel.Application")

excel.Visible = False
excel.DisplayAlerts = False

folderPath = fso.GetParentFolderName(WScript.ScriptFullName)

filesToConvert = Array("2d", "4d_evening", "5d", "6d", "7d", "11d_evening", "14d", "21d")

For Each fileName In filesToConvert
    filePath = folderPath & "\" & fileName & ".xlsx"
    
    If fso.FileExists(filePath) Then
        WScript.Echo "Converting: " & fileName & ".xlsx"
        
        Set workbook = excel.Workbooks.Open(filePath)
        
        For Each worksheet In workbook.Worksheets
            csvPath = folderPath & "\" & fileName & "_" & worksheet.Name & ".csv"
            worksheet.Copy
            excel.ActiveWorkbook.SaveAs csvPath, 6 ' 6 = xlCSV
            excel.ActiveWorkbook.Close False
            WScript.Echo "  Saved: " & fileName & "_" & worksheet.Name & ".csv"
        Next
        
        workbook.Close False
    Else
        WScript.Echo "File not found: " & fileName & ".xlsx"
    End If
Next

excel.Quit
Set excel = Nothing
Set fso = Nothing

WScript.Echo ""
WScript.Echo "Done! All files converted."

