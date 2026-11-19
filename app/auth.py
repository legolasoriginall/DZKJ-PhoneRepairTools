import hashlib,hmac,secrets,datetime,functools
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
def has_vip_access(user):
    if not user: return False
    if user['role']=='admin': return True
    if user['plan'] not in ('vip','pro'): return False
    expires=user['sub_expires_at']
    if not expires: return True
    try: return datetime.datetime.fromisoformat(expires.replace('Z','+00:00'))>datetime.datetime.now(datetime.timezone.utc)
    except ValueError: return False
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
def current_user_id(): return session.get('user_id')
