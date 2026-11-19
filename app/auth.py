import hashlib,hmac,secrets,functools
from datetime import datetime,timedelta,timezone
from flask import session,request,abort,g,redirect,url_for,flash
from .database import get_db

def hash_password(password,salt=None):
    salt=salt or secrets.token_bytes(16)
    if isinstance(salt,str): salt=bytes.fromhex(salt)
    digest=hashlib.pbkdf2_hmac('sha256',password.encode(),salt,310000)
    return salt.hex()+':'+digest.hex()
def verify_password(password,stored):
    try:
        salt,digest=stored.split(':',1)
        got=hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),310000).hex()
        return hmac.compare_digest(got,digest)
    except (ValueError,AttributeError): return False
def csrf_token():
    if 'csrf_token' not in session: session.update({'csrf_token':secrets.token_urlsafe(32)})
    return session.get('csrf_token')
def require_csrf():
    expected=session.get('csrf_token')
    payload=request.get_json(silent=True) if request.is_json else None
    supplied=request.headers.get('X-CSRF-Token') or request.form.get('csrf_token') or (payload.get('csrf_token') if isinstance(payload,dict) else None)
    if not expected or not supplied or not hmac.compare_digest(expected,supplied): abort(400,'CSRF validation failed')
def login_required(fn):
    @functools.wraps(fn)
    def wrap(*a,**kw):
        if not g.get('user'):
            if request.path.startswith('/api/'): return {'error':'authentication_required'},401
            return redirect(url_for('main.login',next=request.path))
        return fn(*a,**kw)
    return wrap
def admin_required(fn):
    @functools.wraps(fn)
    def wrap(*a,**kw):
        if not g.get('user'): return redirect(url_for('main.login'))
        if g.user['role']!='admin': abort(403)
        return fn(*a,**kw)
    return wrap


# Failed logins are stored in SQLite so the limit also holds across gunicorn
# workers and survives restarts.
LOGIN_MAX_FAILURES=5
LOGIN_WINDOW_MINUTES=15
MIN_PASSWORD_LENGTH=8


def _now_utc():
    return datetime.now(timezone.utc)

def login_blocked(attempt_key):
    cutoff=(_now_utc()-timedelta(minutes=LOGIN_WINDOW_MINUTES)).isoformat()
    row=get_db().execute('SELECT COUNT(*) FROM login_attempts WHERE attempt_key=? AND attempted_at>=?',(attempt_key,cutoff)).fetchone()
    return row[0]>=LOGIN_MAX_FAILURES

def record_login_failure(attempt_key):
    db=get_db(); now=_now_utc()
    db.execute('INSERT INTO login_attempts(attempt_key,attempted_at) VALUES(?,?)',(attempt_key,now.isoformat()))
    db.execute('DELETE FROM login_attempts WHERE attempted_at<?',((now-timedelta(days=1)).isoformat(),))
    db.commit()

def clear_login_failures(attempt_key):
    db=get_db(); db.execute('DELETE FROM login_attempts WHERE attempt_key=?',(attempt_key,)); db.commit()