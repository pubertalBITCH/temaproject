import sys, unittest

sys.path.insert(0, r'C:\Users\user\Downloads\temaproject')
sys.path.insert(0, r'C:\Users\user\Downloads\temaproject\projects\sample_project')

loader = unittest.TestLoader()
suite = loader.discover(r'C:\Users\user\Downloads\temaproject\projects\sample_project\tests', pattern='test*.py')
runner = unittest.TextTestRunner(verbosity=1)
result = runner.run(suite)
sys.exit(0 if result.wasSuccessful() else 1)
