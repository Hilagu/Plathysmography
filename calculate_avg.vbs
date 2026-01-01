Set fso = CreateObject("Scripting.FileSystemObject")
Set excel = CreateObject("Excel.Application")

excel.Visible = False
excel.DisplayAlerts = False

folderPath = fso.GetParentFolderName(WScript.ScriptFullName)

' Create output file
outputPath = folderPath & "\last_10min_averages.csv"
Set outputFile = fso.CreateTextFile(outputPath, True)

' Write header
outputFile.WriteLine "File,Sheet,f,TVb,MVb,Penh,PAU,Rpef,Comp,PIFb,PEFb,Ti,Te,EF50,Tr,TB,TP,Rinx"

filesToProcess = Array("1d", "2d", "4d_evening", "5d", "6d", "7d", "11d_evening", "14d", "21d")

For Each fileName In filesToProcess
    filePath = folderPath & "\" & fileName & ".xlsx"
    
    If fso.FileExists(filePath) Then
        WScript.Echo "Processing: " & fileName & ".xlsx"
        
        On Error Resume Next
        Set workbook = excel.Workbooks.Open(filePath)
        If Err.Number <> 0 Then
            WScript.Echo "  Error opening file: " & Err.Description
            Err.Clear
        Else
            On Error GoTo 0
            
            For Each worksheet In workbook.Worksheets
                Set usedRange = worksheet.UsedRange
                rowCount = usedRange.Rows.Count
                colCount = usedRange.Columns.Count
                
                ' Find the last valid data row (with time value)
                lastDataRow = 0
                For row = rowCount To 2 Step -1
                    timeVal = worksheet.Cells(row, 1).Text
                    If Len(Trim(timeVal)) > 0 And InStr(timeVal, ":") > 0 Then
                        lastDataRow = row
                        Exit For
                    End If
                Next
                
                If lastDataRow > 0 Then
                    ' Parse the last time to get total duration
                    lastTimeStr = worksheet.Cells(lastDataRow, 1).Text
                    lastTimeSeconds = ParseTimeToSeconds(lastTimeStr)
                    
                    ' Calculate start time for last 10 minutes (600 seconds)
                    startTimeSeconds = lastTimeSeconds - 600
                    If startTimeSeconds < 0 Then startTimeSeconds = 0
                    
                    ' Find the first row that is within last 10 minutes
                    firstRow10Min = 0
                    For row = 2 To lastDataRow
                        timeStr = worksheet.Cells(row, 1).Text
                        If Len(Trim(timeStr)) > 0 And InStr(timeStr, ":") > 0 Then
                            timeSeconds = ParseTimeToSeconds(timeStr)
                            If timeSeconds >= startTimeSeconds Then
                                firstRow10Min = row
                                Exit For
                            End If
                        End If
                    Next
                    
                    If firstRow10Min > 0 Then
                        WScript.Echo "  Sheet: " & worksheet.Name & " - Rows " & firstRow10Min & " to " & lastDataRow
                        
                        ' Calculate averages for each column (skip Time column)
                        avgLine = fileName & "," & worksheet.Name
                        For col = 2 To 17 ' Columns f through Rinx
                            sum = 0
                            count = 0
                            For row = firstRow10Min To lastDataRow
                                On Error Resume Next
                                cellVal = worksheet.Cells(row, col).Value
                                If Err.Number = 0 Then
                                    If IsNumeric(cellVal) And Not IsEmpty(cellVal) Then
                                        sum = sum + CDbl(cellVal)
                                        count = count + 1
                                    End If
                                End If
                                Err.Clear
                                On Error GoTo 0
                            Next
                            
                            If count > 0 Then
                                avg = sum / count
                                avgLine = avgLine & "," & avg
                            Else
                                avgLine = avgLine & ","
                            End If
                        Next
                        
                        outputFile.WriteLine avgLine
                    End If
                End If
            Next
            
            workbook.Close False
        End If
    Else
        WScript.Echo "File not found: " & fileName & ".xlsx"
    End If
Next

outputFile.Close

excel.Quit
Set excel = Nothing
Set fso = Nothing

WScript.Echo ""
WScript.Echo "Done! Results saved to: last_10min_averages.csv"

Function ParseTimeToSeconds(timeStr)
    On Error Resume Next
    timeStr = Trim(timeStr)
    timeStr = Replace(timeStr, ".", ":")
    
    parts = Split(timeStr, ":")
    
    If UBound(parts) >= 2 Then
        hours = 0
        minutes = 0
        seconds = 0
        
        If CInt(parts(0)) < 24 And CInt(parts(1)) < 60 Then
            hours = CInt(parts(0))
            minutes = CInt(parts(1))
            seconds = CInt(parts(2))
        End If
        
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
