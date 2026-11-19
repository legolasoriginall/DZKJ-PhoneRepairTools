import os
BASE_DIR=os.path.abspath(os.path.join(os.path.dirname(__file__),'..'))
def _path(v,default):
    p=v or default
    return os.path.abspath(os.path.join(BASE_DIR,p)) if not os.path.isabs(p) else p
class Config:
    SECRET_KEY=os.environ.get('SECRET_KEY','local-dev-change-me')
    DATABASE_PATH=_path(os.environ.get('DATABASE_PATH'),'instance/repair_pro.db')
    UPLOAD_FOLDER=_path(os.environ.get('UPLOAD_FOLDER'),'instance/uploads')
    MAX_CONTENT_LENGTH=int(os.environ.get('MAX_CONTENT_LENGTH_MB','32'))*1024*1024
    ZARINPAL_MERCHANT_ID=os.environ.get('ZARINPAL_MERCHANT_ID','').strip()
    ZARINPAL_SANDBOX=os.environ.get('ZARINPAL_SANDBOX','true').lower() in ('1','true','yes')
    ZARINPAL_CALLBACK_URL=os.environ.get('ZARINPAL_CALLBACK_URL','')
    SESSION_COOKIE_HTTPONLY=True
    SESSION_COOKIE_SAMESITE='Lax'
