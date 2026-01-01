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
            ' Process each line
            For i = 0 To UBound(allLines)
                If Len(Trim(allLines(i))) > 0 Then
                    parts = Split(allLines(i), ",")
                    
                    If UBound(parts) >= 0 Then
                        If i = 0 Then
                            ' Header row - replace subject_ID with day,subject_ID
                            newLine = "day,subject_ID"
                        Else
                            ' Data row - split the value
                            ' Format is like "1d_2" or "11d_evening_3"
                            ' Day is everything before the last underscore
                            ' Subject ID is the number after the last underscore
                            
                            originalValue = parts(0)
                            lastUnderscorePos = InStrRev(originalValue, "_")
                            
                            If lastUnderscorePos > 0 Then
                                dayPart = Left(originalValue, lastUnderscorePos - 1)
                                subjectPart = Mid(originalValue, lastUnderscorePos + 1)
                            Else
                                dayPart = originalValue
                                subjectPart = ""
                            End If
                            
                            newLine = dayPart & "," & subjectPart
                        End If
                        
                        ' Add remaining columns
                        For j = 1 To UBound(parts)
                            newLine = newLine & "," & parts(j)
                        Next
                        
                        allLines(i) = newLine
                    End If
                End If
            Next
            
            ' Write back to file
            Set outputFile = fso.CreateTextFile(file.Path, True)
            outputFile.Write Join(allLines, vbCrLf)
            outputFile.Close
            
            WScript.Echo file.Name & ": Split subject_ID into day and subject_ID"
        End If
    End If
Next

WScript.Echo ""
WScript.Echo "Done! Updated " & fileCount & " files."

