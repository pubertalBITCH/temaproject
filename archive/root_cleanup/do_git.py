import subprocess, os

os.chdir(r"C:\WORK\01_PROJECTS\KOSMODROM")
subprocess.run(["git", "reset", "HEAD~1"], check=True)
subprocess.run(["git", "rm", "--cached", "-r", "stalzone_rust/"], check=False)
with open(".gitignore", "a", encoding="utf-8") as f:
    f.write("\nstalzone_rust/\nEasyAntiCheat/\n")
subprocess.run(["git", "add", "."], check=True)
subprocess.run(["git", "commit", "-m", "Kosmodrom finalized: Inquisitor native python, green tests, referral and billing verified"], check=True)
res = subprocess.run(["git", "push"], capture_output=True, text=True)
print("Push stdout:", res.stdout)
print("Push stderr:", res.stderr)
print("Push code:", res.returncode)
