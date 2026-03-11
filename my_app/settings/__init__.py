from dotenv import load_dotenv
import os

load_dotenv()
env = os.getenv('DJANGO_ENV', default='dev')

if env == 'prod':
    from .prod import *
elif env == 'dev':
    from .dev import *