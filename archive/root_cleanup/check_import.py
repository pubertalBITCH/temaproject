import sys
sys.path.insert(0, r'C:\WORK\01_PROJECTS\KOSMODROM')
sys.path.insert(0, r'C:\WORK\01_PROJECTS\KOSMODROM\projects\sample_project')
from src import texts
print('AI_ENABLE_LABEL' in dir(texts), repr(texts.AI_ENABLE_LABEL))
from src import config
print('config.AI_ENABLE_LABEL:', repr(config.AI_ENABLE_LABEL))
print('config.AI_ACTIVE_LABEL:', repr(config.AI_ACTIVE_LABEL))
print('config.AI_SETUP_LABEL:', repr(getattr(config, 'AI_SETUP_LABEL', 'MISSING')))
