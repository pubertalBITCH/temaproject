' ORBITA local browser bridge (ps_agent_bridge.py) - silent launcher
' Role & Lock Guard:
'   - local bridge is allowed on the primary PC AND on the laptop client
'     (laptop autostart is intentionally limited to this bridge only);
'   - any other disabled/client state with allow_background_daemons=false does not start;
'   - single instance guard prevents duplicate bridge processes.
Option Explicit

Function GetNodeRole()
    Dim fso, ts, txt, re, m
    GetNodeRole = "primary_pc"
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
    re.Pattern = """role""\s*:\s*""([^""]+)"""
    If re.Test(txt) Then
        Set m = re.Execute(txt)
        If m.Count > 0 Then GetNodeRole = LCase(m(0).SubMatches(0))
    End If
End Function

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

Function FindBridgePython()
    Dim fso, shell, venvPy, venvFastapi, candidates, i, exec, line
    Set fso = CreateObject("Scripting.FileSystemObject")
    Set shell = CreateObject("WScript.Shell")
    ' Prefer project .venv when bootstrap has installed the bridge stack there (laptop)
    venvPy = "C:\WORK\01_PROJECTS\KOSMODROM\.venv\Scripts\pythonw.exe"
    venvFastapi = "C:\WORK\01_PROJECTS\KOSMODROM\.venv\Lib\site-packages\fastapi"
    If fso.FileExists(venvPy) And fso.FolderExists(venvFastapi) Then
        FindBridgePython = venvPy
        Exit Function
    End If
    ' Primary PC system interpreters (existing behavior first)
    candidates = Array( _
        "C:\Users\Tema12\AppData\Local\Programs\Python\Python315\pythonw.exe", _
        shell.ExpandEnvironmentStrings("%LOCALAPPDATA%\Programs\Python\Python315\pythonw.exe"), _
        shell.ExpandEnvironmentStrings("%LOCALAPPDATA%\Programs\Python\Python314\pythonw.exe"), _
        shell.ExpandEnvironmentStrings("%LOCALAPPDATA%\Programs\Python\Python313\pythonw.exe"), _
        shell.ExpandEnvironmentStrings("%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe"), _
        "C:\Python312\pythonw.exe", _
        shell.ExpandEnvironmentStrings("%ProgramFiles%\Python312\pythonw.exe"))
    For i = 0 To UBound(candidates)
        If fso.FileExists(candidates(i)) Then
            FindBridgePython = candidates(i)
            Exit Function
        End If
    Next
    On Error Resume Next
    Set exec = shell.Exec("cmd /c where pythonw.exe")
    Do While Not exec.StdOut.AtEndOfStream
        line = Trim(exec.StdOut.ReadLine)
        If Len(line) > 0 And fso.FileExists(line) Then
            FindBridgePython = line
            Exit Function
        End If
    Loop
    On Error GoTo 0
    FindBridgePython = "pythonw.exe"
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

Dim WshShell, role, allow, py, cmd
role = GetNodeRole()
allow = AllowBackgroundDaemons()

' Local browser bridge: runs on primary PC, and on laptop_client even with daemons disabled
If (Not allow) And role <> "laptop_client" Then WScript.Quit 0
If IsProcessRunning("ps_agent_bridge.py") Then WScript.Quit 0

Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = "C:\WORK\01_PROJECTS\KOSMODROM\ps_bridge"
py = FindBridgePython()
cmd = """" & py & """ ""C:\WORK\01_PROJECTS\KOSMODROM\ps_bridge\ps_agent_bridge.py"""
WshShell.Run cmd, 0, False
