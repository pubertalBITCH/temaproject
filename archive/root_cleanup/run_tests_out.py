import sys, unittest

sys.path.insert(0, r'C:\Users\user\Downloads\temaproject')
sys.path.insert(0, r'C:\Users\user\Downloads\temaproject\projects\sample_project')

loader = unittest.TestLoader()
suite = loader.discover(r'C:\Users\user\Downloads\temaproject\projects\sample_project\tests', pattern='test*.py')
runner = unittest.TextTestRunner(verbosity=0)
result = runner.run(suite)

with open(r'C:\Users\user\Downloads\temaproject\test_run_out.txt', 'w', encoding='utf-8') as f:
    f.write(result)

with open(r'C:\Users\user\Downloads\temaproject\test_run_out.txt', 'a', encoding='utf-8') as f:
    runner.stream = f
    result2 = runner.run(suite)

sys.exit(0 if result2.wasSuccessful() else 1)
