Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = "C:\WORK\01_PROJECTS\KOSMODROM\ps_bridge"
WshShell.Run """C:\Users\user\AppData\Local\Programs\Python\Python315\pythonw.exe"" ""C:\WORK\01_PROJECTS\KOSMODROM\ps_bridge\ps_agent_bridge.py""", 0, False
