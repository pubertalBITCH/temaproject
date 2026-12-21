Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = "C:\WORK\01_PROJECTS\KOSMODROM"
WshShell.Run """C:\Users\user\AppData\Local\Programs\Python\Python315\pythonw.exe"" ""C:\WORK\01_PROJECTS\KOSMODROM\02_MONSTER_LAB\local_bridge.py""", 0, False
