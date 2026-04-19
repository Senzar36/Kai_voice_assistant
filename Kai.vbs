' Kai Silent Launcher for Windows
' Launches Kai with NO terminal window — just like a real app.
' Double-click this file to start Kai.

Set objShell = CreateObject("WScript.Shell")
Set objFSO   = CreateObject("Scripting.FileSystemObject")

' Get the folder this script lives in
strDir = objFSO.GetParentFolderName(WScript.ScriptFullName)

' Find Python
Dim python
python = ""
Dim pyPaths(5)
pyPaths(0) = "python"
pyPaths(1) = "python3"
pyPaths(2) = "py"
pyPaths(3) = objShell.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python\Python312\python.exe"
pyPaths(4) = objShell.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python\Python311\python.exe"
pyPaths(5) = objShell.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python\Python310\python.exe"

Dim i
For i = 0 To 5
    On Error Resume Next
    Dim result
    result = objShell.Run("cmd /c " & pyPaths(i) & " --version >nul 2>&1", 0, True)
    If result = 0 Then
        python = pyPaths(i)
        Exit For
    End If
    On Error GoTo 0
Next

If python = "" Then
    MsgBox "Python 3.9+ not found." & vbCrLf & vbCrLf & _
           "Please install Python from python.org" & vbCrLf & _
           "Make sure to tick 'Add Python to PATH' during install.", _
           vbCritical, "Kai — Python Not Found"
    WScript.Quit
End If

' Launch Python backend silently (no window)
Dim cmd
cmd = python & " """ & strDir & "\launch_kai.py"""
objShell.Run cmd, 0, False   ' 0 = hidden window, False = don't wait

' Give backend 3 seconds to start
WScript.Sleep 3000

' Launch Electron UI
Dim electronPath
electronPath = strDir & "\app\node_modules\.bin\electron.cmd"

If objFSO.FileExists(electronPath) Then
    objShell.Run """" & electronPath & """ """ & strDir & "\app""", 1, False
Else
    ' npm not run yet — do it now
    MsgBox "First launch setup required." & vbCrLf & vbCrLf & _
           "Please run setup.py and install.py first:" & vbCrLf & _
           "  python setup.py" & vbCrLf & _
           "  python install.py", _
           vbInformation, "Kai — Setup Required"
End If
