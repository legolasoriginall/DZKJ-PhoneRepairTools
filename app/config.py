import os
BASE_DIR=os.path.abspath(os.path.join(os.path.dirname(__file__),'..'))
def _path(v,default):
    p=v or default
    return os.path.abspath(os.path.join(BASE_DIR,p)) if not os.path.isabs(p) else p


def _load_dotenv():
    """Load KEY=VALUE pairs from .env without overriding real environment vars."""
    path=os.path.join(BASE_DIR,'.env')
    if not os.path.exists(path):
        return
    with open(path,encoding='utf-8') as fh:
        for line in fh:
            line=line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key,value=line.split('=',1)
            key=key.strip()
            value=value.strip().strip('"').strip("'")
            if key:
                os.environ.setdefault(key,value)


_load_dotenv()


def _is_production():
    """Treat container platforms as production; plain local runs are not."""
    env=(os.environ.get('APP_ENV') or os.environ.get('FLASK_ENV') or '').strip().lower()
    if env in ('prod','production'):
        return True
    if env in ('dev','development'):
        return False
    if os.environ.get('FLASK_DEBUG','0')=='1':
        return False
    # Render/Cloud Run/Koyeb inject PORT; a local `python run.py` does not.
    return bool(os.environ.get('RENDER') or os.environ.get('PORT'))


def _secure_cookies():
    """Session cookies are HTTPS-only in production unless explicitly overridden."""
    value=(os.environ.get('SESSION_COOKIE_SECURE') or '').strip().lower()
    if value in ('1','true','yes','on'):
        return True
    if value in ('0','false','no','off'):
        return False
    return _is_production()


class Config:
    # No hardcoded fallback: an unset key is a dev warning or a hard failure.
    SECRET_KEY=os.environ.get('SECRET_KEY','').strip() or None
    IS_PRODUCTION=_is_production()
    DATABASE_PATH=_path(os.environ.get('DATABASE_PATH'),'instance/repair_pro.db')
    UPLOAD_FOLDER=_path(os.environ.get('UPLOAD_FOLDER'),'instance/uploads')
    MAX_CONTENT_LENGTH=int(os.environ.get('MAX_CONTENT_LENGTH_MB','32'))*1024*1024
    ZARINPAL_MERCHANT_ID=os.environ.get('ZARINPAL_MERCHANT_ID','').strip()
    ZARINPAL_SANDBOX=os.environ.get('ZARINPAL_SANDBOX','true').lower() in ('1','true','yes')
    SESSION_COOKIE_HTTPONLY=True
    SESSION_COOKIE_SAMESITE='Lax'
    # Without Secure the cookie can leak over plain HTTP; production is HTTPS.
    SESSION_COOKIE_SECURE=_secure_cookies()
