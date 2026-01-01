Dim sums(16), counts(16)

Set fso = CreateObject("Scripting.FileSystemObject")

folderPath = fso.GetParentFolderName(WScript.ScriptFullName)

' Create output file
outputPath = folderPath & "\last_10min_averages.csv"
Set outputFile = fso.CreateTextFile(outputPath, True)

' Write header
outputFile.WriteLine "File,f,TVb,MVb,Penh,PAU,Rpef,Comp,PIFb,PEFb,Ti,Te,EF50,Tr,TB,TP,Rinx"

Set folder = fso.GetFolder(folderPath)
fileCount = 0

For Each file In folder.Files
    If LCase(fso.GetExtensionName(file.Name)) = "csv" Then
        ' Skip output file
        If InStr(file.Name, "last_10min") = 0 Then
            fileCount = fileCount + 1
            
            ' Read entire file content
            Set inputFile = fso.OpenTextFile(file.Path, 1)
            content = inputFile.ReadAll
            inputFile.Close
            
            ' Split into lines
            content = Replace(content, vbCrLf, vbLf)
            allLines = Split(content, vbLf)
            
            lineCount = UBound(allLines) + 1
            
            If lineCount > 1 Then
                ' Find last data row with time
                lastDataRow = -1
                For i = lineCount - 1 To 1 Step -1
                    If Len(Trim(allLines(i))) > 0 Then
                        If InStr(allLines(i), ":") > 0 Then
                            parts = Split(allLines(i), ",")
                            If UBound(parts) >= 0 Then
                                timeVal = Trim(parts(0))
                                If Len(timeVal) > 0 And InStr(timeVal, ":") > 0 Then
                                    lastDataRow = i
                                    Exit For
                                End If
                            End If
                        End If
                    End If
                Next
                
                If lastDataRow > 0 Then
                    ' Get last time
                    parts = Split(allLines(lastDataRow), ",")
                    lastTimeStr = Trim(parts(0))
                    lastTimeSeconds = ParseTimeToSeconds(lastTimeStr)
                    
                    ' Find first row in last 10 minutes
                    startTimeSeconds = lastTimeSeconds - 600
                    If startTimeSeconds < 0 Then startTimeSeconds = 0
                    
                    firstRow10Min = -1
                    For i = 1 To lastDataRow
                        If Len(Trim(allLines(i))) > 0 Then
                            parts = Split(allLines(i), ",")
                            If UBound(parts) >= 0 Then
                                timeStr = Trim(parts(0))
                                If Len(timeStr) > 0 And InStr(timeStr, ":") > 0 Then
                                    timeSeconds = ParseTimeToSeconds(timeStr)
                                    If timeSeconds >= startTimeSeconds Then
                                        firstRow10Min = i
                                        Exit For
                                    End If
                                End If
                            End If
                        End If
                    Next
                    
                    If firstRow10Min >= 0 Then
                        ' Reset sums and counts
                        For j = 0 To 16
                            sums(j) = 0
                            counts(j) = 0
                        Next
                        
                        ' Sum values for last 10 minutes
                        For i = firstRow10Min To lastDataRow
                            If Len(Trim(allLines(i))) > 0 Then
                                parts = Split(allLines(i), ",")
                                For j = 1 To UBound(parts)
                                    If j <= 16 Then
                                        cellVal = Trim(parts(j))
                                        If IsNumeric(cellVal) And Len(cellVal) > 0 Then
                                            sums(j) = sums(j) + CDbl(cellVal)
                                            counts(j) = counts(j) + 1
                                        End If
                                    End If
                                Next
                            End If
                        Next
                        
                        ' Build output line
                        baseName = fso.GetBaseName(file.Name)
                        avgLine = baseName
                        For j = 1 To 16
                            If counts(j) > 0 Then
                                avgLine = avgLine & "," & (sums(j) / counts(j))
                            Else
                                avgLine = avgLine & ","
                            End If
                        Next
                        
                        outputFile.WriteLine avgLine
                        WScript.Echo file.Name & " - rows " & firstRow10Min & " to " & lastDataRow
                    End If
                End If
            End If
        End If
    End If
Next

outputFile.Close

WScript.Echo ""
WScript.Echo "Processed " & fileCount & " CSV files"
WScript.Echo "Results saved to: last_10min_averages.csv"

Function ParseTimeToSeconds(timeStr)
    On Error Resume Next
    timeStr = Trim(timeStr)
    timeStr = Replace(timeStr, ".", ":")
    
    parts = Split(timeStr, ":")
    
    If UBound(parts) >= 2 Then
        hours = CInt(parts(0))
        minutes = CInt(parts(1))
        seconds = CInt(parts(2))
        ParseTimeToSeconds = hours * 3600 + minutes * 60 + seconds
    ElseIf UBound(parts) = 1 Then
        ParseTimeToSeconds = CInt(parts(0)) * 60 + CInt(parts(1))
    Else
        ParseTimeToSeconds = 0
    End If
    
    If Err.Number <> 0 Then
        ParseTimeToSeconds = 0
        Err.Clear
    End If
    On Error GoTo 0
End Function
