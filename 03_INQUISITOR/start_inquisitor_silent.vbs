Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = "C:\WORK\01_PROJECTS\KOSMODROM"
WshShell.Run """C:\Users\user\AppData\Local\Programs\Python\Python315\pythonw.exe"" ""C:\WORK\01_PROJECTS\KOSMODROM\03_INQUISITOR\inquisitor_daemon.py""", 0, False
