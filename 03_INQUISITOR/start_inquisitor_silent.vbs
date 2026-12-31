' KOSMODROM LORD_INQUISITOR daemon - silent launcher
' Role & Lock Guard: heavy background daemon is started only on the primary PC
' (C:\WORK\node_role.json -> "allow_background_daemons": true) and only once.
Option Explicit

Function AllowBackgroundDaemons()
    Dim fso, ts, txt, re
    AllowBackgroundDaemons = True
    Set fso = CreateObject("Scripting.FileSystemObject")
    If Not fso.FileExists("C:\WORK\node_role.json") Then Exit Function
    On Error Resume Next
    Set ts = fso.OpenTextFile("C:\WORK\node_role.json", 1, False)
    If Err.Number <> 0 Then
        Err.Clear
        Exit Function
    End If
    txt = ts.ReadAll
    ts.Close
    On Error GoTo 0
    Set re = New RegExp
    re.IgnoreCase = True
    re.Pattern = """allow_background_daemons""\s*:\s*false"
    If re.Test(txt) Then AllowBackgroundDaemons = False
End Function

Function FindPython(exeName)
    Dim fso, shell, candidates, i, exec, line
    Set fso = CreateObject("Scripting.FileSystemObject")
    Set shell = CreateObject("WScript.Shell")
    candidates = Array( _
        "C:\Users\Tema12\AppData\Local\Programs\Python\Python315\" & exeName, _
        shell.ExpandEnvironmentStrings("%LOCALAPPDATA%\Programs\Python\Python315\" & exeName), _
        shell.ExpandEnvironmentStrings("%LOCALAPPDATA%\Programs\Python\Python314\" & exeName), _
        shell.ExpandEnvironmentStrings("%LOCALAPPDATA%\Programs\Python\Python313\" & exeName), _
        shell.ExpandEnvironmentStrings("%LOCALAPPDATA%\Programs\Python\Python312\" & exeName), _
        "C:\Python312\" & exeName, _
        shell.ExpandEnvironmentStrings("%ProgramFiles%\Python312\" & exeName))
    For i = 0 To UBound(candidates)
        If fso.FileExists(candidates(i)) Then
            FindPython = candidates(i)
            Exit Function
        End If
    Next
    On Error Resume Next
    Set exec = shell.Exec("cmd /c where " & exeName)
    Do While Not exec.StdOut.AtEndOfStream
        line = Trim(exec.StdOut.ReadLine)
        If Len(line) > 0 And fso.FileExists(line) Then
            FindPython = line
            Exit Function
        End If
    Loop
    On Error GoTo 0
    FindPython = exeName
End Function

Function IsProcessRunning(needle)
    Dim wmi, procs
    IsProcessRunning = False
    On Error Resume Next
    Set wmi = GetObject("winmgmts:")
    Set procs = wmi.ExecQuery("SELECT * FROM Win32_Process WHERE CommandLine LIKE '%" & needle & "%'")
    If Err.Number = 0 Then
        If Not procs Is Nothing Then
            If procs.Count > 0 Then IsProcessRunning = True
        End If
    End If
    Err.Clear
    On Error GoTo 0
End Function

Dim WshShell, py, cmd
If Not AllowBackgroundDaemons() Then WScript.Quit 0
If IsProcessRunning("inquisitor_daemon.py") Then WScript.Quit 0

Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = "C:\WORK\01_PROJECTS\KOSMODROM"
py = FindPython("python.exe")
cmd = """" & py & """ ""C:\WORK\01_PROJECTS\KOSMODROM\03_INQUISITOR\inquisitor_daemon.py"""
WshShell.Run cmd, 0, False
