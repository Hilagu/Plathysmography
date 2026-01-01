Set fso = CreateObject("Scripting.FileSystemObject")

folderPath = fso.GetParentFolderName(WScript.ScriptFullName) & "\SumarizedData"

If Not fso.FolderExists(folderPath) Then
    WScript.Echo "Folder not found: SumarizedData"
    WScript.Quit
End If

Set folder = fso.GetFolder(folderPath)
fileCount = 0

For Each file In folder.Files
    If LCase(fso.GetExtensionName(file.Name)) = "csv" Then
        fileCount = fileCount + 1
        
        ' Read file content
        Set inputFile = fso.OpenTextFile(file.Path, 1)
        content = inputFile.ReadAll
        inputFile.Close
        
        ' Split into lines
        content = Replace(content, vbCrLf, vbLf)
        allLines = Split(content, vbLf)
        
        If UBound(allLines) >= 0 Then
            ' Get first line (header)
            header = allLines(0)
            
            ' Split header by comma
            parts = Split(header, ",")
            
            ' Change first column name
            If UBound(parts) >= 0 Then
                oldName = parts(0)
                parts(0) = "subject_ID"
                allLines(0) = Join(parts, ",")
                
                ' Write back to file
                Set outputFile = fso.CreateTextFile(file.Path, True)
                outputFile.Write Join(allLines, vbCrLf)
                outputFile.Close
                
                WScript.Echo file.Name & ": '" & oldName & "' -> 'subject_ID'"
            End If
        End If
    End If
Next

WScript.Echo ""
WScript.Echo "Done! Updated " & fileCount & " files."

