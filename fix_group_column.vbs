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
            ' First, find which columns to remove from header
            headerParts = Split(allLines(0), ",")
            
            ' Find indices of duplicate "group" columns (keep first one only)
            Dim removeIndices()
            removeCount = 0
            groupFound = False
            
            For j = 0 To UBound(headerParts)
                If LCase(Trim(headerParts(j))) = "group" Then
                    If groupFound Then
                        ' This is a duplicate - mark for removal
                        ReDim Preserve removeIndices(removeCount)
                        removeIndices(removeCount) = j
                        removeCount = removeCount + 1
                    Else
                        groupFound = True
                    End If
                End If
            Next
            
            If removeCount > 0 Then
                ' Process each line and remove columns at removeIndices
                For i = 0 To UBound(allLines)
                    If Len(Trim(allLines(i))) > 0 Then
                        parts = Split(allLines(i), ",")
                        newLine = ""
                        
                        For j = 0 To UBound(parts)
                            ' Check if this index should be removed
                            shouldRemove = False
                            For k = 0 To UBound(removeIndices)
                                If j = removeIndices(k) Then
                                    shouldRemove = True
                                    Exit For
                                End If
                            Next
                            
                            If Not shouldRemove Then
                                If Len(newLine) > 0 Then
                                    newLine = newLine & ","
                                End If
                                newLine = newLine & parts(j)
                            End If
                        Next
                        
                        allLines(i) = newLine
                    End If
                Next
                
                WScript.Echo file.Name & ": Removed " & removeCount & " duplicate group column(s)"
            Else
                WScript.Echo file.Name & ": No duplicate group columns found"
            End If
            
            ' Write back to file
            Set outputFile = fso.CreateTextFile(file.Path, True)
            outputFile.Write Join(allLines, vbCrLf)
            outputFile.Close
        End If
    End If
Next

WScript.Echo ""
WScript.Echo "Done! Processed " & fileCount & " files."
