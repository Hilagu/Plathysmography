Set fso = CreateObject("Scripting.FileSystemObject")
Set excel = CreateObject("Excel.Application")

excel.Visible = False
excel.DisplayAlerts = False

folderPath = fso.GetParentFolderName(WScript.ScriptFullName)

' Get first xlsx file
Set folder = fso.GetFolder(folderPath)
For Each file In folder.Files
    If LCase(fso.GetExtensionName(file.Name)) = "xlsx" And Left(file.Name, 1) <> "~" Then
        WScript.Echo "File: " & file.Name
        
        Set workbook = excel.Workbooks.Open(file.Path)
        Set worksheet = workbook.Worksheets(1)
        
        Set usedRange = worksheet.UsedRange
        rowCount = usedRange.Rows.Count
        colCount = usedRange.Columns.Count
        
        WScript.Echo "Rows: " & rowCount & ", Columns: " & colCount
        WScript.Echo ""
        WScript.Echo "=== First row (headers) ==="
        
        For col = 1 To colCount
            cellValue = worksheet.Cells(1, col).Text
            WScript.Echo "Col " & col & ": " & cellValue
        Next
        
        WScript.Echo ""
        WScript.Echo "=== Sample data rows (2-5) ==="
        For row = 2 To 5
            rowData = ""
            For col = 1 To colCount
                If col > 1 Then rowData = rowData & " | "
                rowData = rowData & worksheet.Cells(row, col).Text
            Next
            WScript.Echo "Row " & row & ": " & rowData
        Next
        
        WScript.Echo ""
        WScript.Echo "=== Last 5 rows ==="
        For row = rowCount - 4 To rowCount
            rowData = ""
            For col = 1 To colCount
                If col > 1 Then rowData = rowData & " | "
                rowData = rowData & worksheet.Cells(row, col).Text
            Next
            WScript.Echo "Row " & row & ": " & rowData
        Next
        
        workbook.Close False
        Exit For
    End If
Next

excel.Quit
Set excel = Nothing
Set fso = Nothing

