Set fso = CreateObject("Scripting.FileSystemObject")

folderPath = fso.GetParentFolderName(WScript.ScriptFullName)
inputPath = folderPath & "\last_10min_averages.csv"

' Read input file
Set inputFile = fso.OpenTextFile(inputPath, 1)
header = inputFile.ReadLine()

' Dictionary to hold output files
Set outputFiles = CreateObject("Scripting.Dictionary")

Do While Not inputFile.AtEndOfStream
    line = inputFile.ReadLine()
    
    If Len(Trim(line)) > 0 Then
        ' Extract day number from file name (e.g., "1d_2" -> "1", "11d_evening_3" -> "11")
        fileName = Split(line, ",")(0)
        
        ' Find where "d" appears to get the day number
        dayNum = ""
        For i = 1 To Len(fileName)
            char = Mid(fileName, i, 1)
            If char = "d" Then
                Exit For
            ElseIf IsNumeric(char) Then
                dayNum = dayNum & char
            Else
                Exit For
            End If
        Next
        
        If Len(dayNum) > 0 Then
            ' Create output file for this day if it doesn't exist
            If Not outputFiles.Exists(dayNum) Then
                outputPath = folderPath & "\day_" & dayNum & ".csv"
                Set outFile = fso.CreateTextFile(outputPath, True)
                outFile.WriteLine header
                outputFiles.Add dayNum, outFile
                WScript.Echo "Created: day_" & dayNum & ".csv"
            End If
            
            ' Write line to appropriate file
            outputFiles(dayNum).WriteLine line
        End If
    End If
Loop

inputFile.Close

' Close all output files
For Each key In outputFiles.Keys
    outputFiles(key).Close
Next

WScript.Echo ""
WScript.Echo "Done! Created " & outputFiles.Count & " separate files by day."

