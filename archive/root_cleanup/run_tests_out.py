import sys, unittest

sys.path.insert(0, r'C:\WORK\01_PROJECTS\KOSMODROM')
sys.path.insert(0, r'C:\WORK\01_PROJECTS\KOSMODROM\projects\sample_project')

loader = unittest.TestLoader()
suite = loader.discover(r'C:\WORK\01_PROJECTS\KOSMODROM\projects\sample_project\tests', pattern='test*.py')
runner = unittest.TextTestRunner(verbosity=0)
result = runner.run(suite)

with open(r'C:\WORK\01_PROJECTS\KOSMODROM\test_run_out.txt', 'w', encoding='utf-8') as f:
    f.write(result)

with open(r'C:\WORK\01_PROJECTS\KOSMODROM\test_run_out.txt', 'a', encoding='utf-8') as f:
    runner.stream = f
    result2 = runner.run(suite)

sys.exit(0 if result2.wasSuccessful() else 1)
