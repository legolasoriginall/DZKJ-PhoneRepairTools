import os, json, re, datetime, secrets
from flask import Flask, Blueprint, render_template, request, redirect, url_for, session, g, jsonify, abort, flash, send_from_directory, current_app
from .config import Config
from .database import get_db, close_db
from .auth import hash_password, verify_password, csrf_token, require_csrf, login_required, admin_required, login_blocked, record_login_failure, clear_login_failures, MIN_PASSWORD_LENGTH
from .payment import zarinpal_request, zarinpal_verify
from .parsers import import_board_text, export_device_cad_json

main=Blueprint("main", __name__)
def json_list(value):
 try: return json.loads(value) if value else []
 except ValueError: return []
def active_plan(u):
    return u and (u["role"]=="admin" or (u["plan"] in ("pro","vip") and (not u["sub_expires_at"] or u["sub_expires_at"]>datetime.datetime.now(datetime.timezone.utc).isoformat())))
def device_access(d): return d and (d["access_level"]!="vip" or active_plan(g.user))

@main.route('/')
@main.route('/dashboard')
@login_required
def dashboard():
 db=get_db(); brands=db.execute('SELECT * FROM brands ORDER BY name').fetchall(); devices=db.execute('SELECT d.*,b.name brand_name FROM devices d JOIN brands b ON b.id=d.brand_id ORDER BY b.name,d.model').fetchall()
 recent=db.execute('SELECT d.*,b.name brand_name FROM view_history h JOIN devices d ON d.id=h.device_id JOIN brands b ON b.id=d.brand_id WHERE h.user_id=? ORDER BY h.viewed_at DESC LIMIT 6',(g.user['id'],)).fetchall()
 bookmarks=db.execute('SELECT d.*,b.name brand_name FROM bookmarks x JOIN devices d ON d.id=x.device_id JOIN brands b ON b.id=d.brand_id WHERE x.user_id=? ORDER BY x.created_at DESC',(g.user['id'],)).fetchall()
 return render_template('dashboard.html',brands=brands,devices=devices,recent=recent,bookmarks=bookmarks)

@main.route('/login',methods=['GET','POST'])
def login():
 if request.method=='POST':
  require_csrf(); db=get_db(); username=request.form.get('username','').strip()
  attempt_key='%s|%s'%(request.remote_addr,username.lower())
  if login_blocked(attempt_key):
   flash('تعداد تلاش‌های ناموفق ورود زیاد بود؛ چند دقیقه دیگر دوباره تلاش کنید','error')
   return render_template('auth.html',mode='login'),429
  u=db.execute('SELECT * FROM users WHERE username=? OR email=?',(username,username)).fetchone()
  if u and verify_password(request.form.get('password',''),u['password_hash']):
   clear_login_failures(attempt_key)
   # Authed sessions start from a clean slate, so a session fixed before login
   # (or replayed) carries no user id and gets a fresh CSRF token.
   session.clear(); session['user_id']=u['id']; session['csrf_token']=secrets.token_urlsafe(32)
   return redirect(request.args.get('next') or url_for('main.dashboard'))
  record_login_failure(attempt_key)
  flash('نام کاربری یا رمز عبور نادرست است','error')
 return render_template('auth.html',mode='login')
@main.route('/register',methods=['GET','POST'])
def register():
 if request.method=='POST':
  require_csrf(); db=get_db(); username=request.form.get('username','').strip(); email=request.form.get('email','').strip(); pw=request.form.get('password','')
  if len(pw)<MIN_PASSWORD_LENGTH:
   flash('رمز عبور باید حداقل %d کاراکتر باشد'%MIN_PASSWORD_LENGTH,'error')
   return render_template('auth.html',mode='register')
  try: db.execute('INSERT INTO users(username,email,phone,password_hash) VALUES(?,?,?,?)',(username,email,request.form.get('phone',''),hash_password(pw))); db.commit(); flash('ثبت نام انجام شد','success'); return redirect(url_for('main.login'))
  except Exception: flash('نام کاربری یا ایمیل تکراری است','error')
 return render_template('auth.html',mode='register')
@main.post('/logout')
@login_required
def logout(): require_csrf(); session.clear(); return redirect(url_for('main.login'))
@main.post('/api/lang')
@login_required
def lang():
 require_csrf(); lang=request.json.get('lang') if request.is_json else request.form.get('lang'); lang='en' if lang=='en' else 'fa'; session['lang']=lang; get_db().execute('UPDATE users SET preferred_lang=? WHERE id=?',(lang,g.user['id'])); get_db().commit(); return jsonify(ok=True,lang=lang)

@main.route('/workbench/<int:device_id>')
@login_required
def workbench(device_id):
 d=get_db().execute('SELECT d.*,b.name brand_name FROM devices d JOIN brands b ON b.id=d.brand_id WHERE d.id=?',(device_id,)).fetchone()
 if not d: abort(404)
 if not device_access(d): return render_template('workbench.html',device=d,locked=True),403
 get_db().execute('INSERT INTO view_history(user_id,device_id) VALUES(?,?)',(g.user['id'],device_id)); get_db().commit()
 return render_template('workbench.html',device=d,locked=False)

@main.get('/api/devices/<int:device_id>/cad')
@login_required
def cad(device_id):
 db=get_db(); d=db.execute('SELECT d.*,b.name brand_name FROM devices d JOIN brands b ON b.id=d.brand_id WHERE d.id=?',(device_id,)).fetchone()
 if not d:return jsonify(error='not_found'),404
 if not device_access(d):return jsonify(error='vip_required',upgrade='/pricing'),403
 comps=[dict(x) for x in db.execute('SELECT * FROM components WHERE device_id=? ORDER BY ref_des',(device_id,))]; nets=[dict(x) for x in db.execute('SELECT * FROM nets WHERE device_id=?',(device_id,))]
 pads=[dict(x) for x in db.execute('SELECT p.*,n.name net_name FROM pads p LEFT JOIN nets n ON n.id=p.net_id WHERE p.device_id=?',(device_id,))]; wires=[dict(x) for x in db.execute('SELECT * FROM schematic_wires WHERE device_id=?',(device_id,))]; cases=[dict(x) for x in db.execute('SELECT * FROM repair_cases WHERE device_id=?',(device_id,))]
 for c in cases:
  for k in ('highlight_nets','highlight_refs','jumper_paths_json'): c[k]=json_list(c[k])
 notes=[dict(x) for x in db.execute('SELECT * FROM tech_notes WHERE user_id=? AND device_id=?',(g.user['id'],device_id))]; bookmarked=bool(db.execute('SELECT 1 FROM bookmarks WHERE user_id=? AND device_id=?',(g.user['id'],device_id)).fetchone())
 return jsonify(device=dict(d),components=comps,nets=nets,pads=pads,schematic_wires=wires,repair_cases=cases,bookmarked=bookmarked,tech_notes=notes)

@main.get('/api/search')
@login_required
def search():
 q='%'+request.args.get('q','').strip()+'%'; db=get_db(); out=[]
 for r in db.execute('SELECT d.id,d.model,d.code_name,b.name brand_name FROM devices d JOIN brands b ON b.id=d.brand_id WHERE d.model LIKE ? OR d.code_name LIKE ? OR b.name LIKE ?',(q,q,q)):out.append({'type':'device','id':r['id'],'label':r['brand_name']+' '+r['model'],'url':url_for('main.workbench',device_id=r['id'])})
 for r in db.execute('SELECT c.device_id,c.ref_des,c.name,c.ic_code,d.model FROM components c JOIN devices d ON d.id=c.device_id WHERE c.ref_des LIKE ? OR c.name LIKE ? OR c.ic_code LIKE ?',(q,q,q)):out.append({'type':'component','id':r['device_id'],'ref_des':r['ref_des'],'label':"%s %s %s (%s)"%(r['ref_des'],r['name'] or '',r['ic_code'] or '',r['model'])})
 for r in db.execute('SELECT n.device_id,n.name,d.model FROM nets n JOIN devices d ON d.id=n.device_id WHERE n.name LIKE ?',(q,)):out.append({'type':'net','id':r['device_id'],'label':'%s (%s)'%(r['name'],r['model'])})
 return jsonify(results=out[:100])
@main.get('/api/ic-lookup')
@login_required
def ic_lookup():
 code=request.args.get('code','').strip(); db=get_db(); rows=db.execute('SELECT c.*,d.model,d.access_level,b.name brand_name FROM components c JOIN devices d ON d.id=c.device_id JOIN brands b ON b.id=d.brand_id WHERE c.ic_code LIKE ? OR c.ref_des LIKE ?',(code,code)).fetchall(); return jsonify(matches=[dict(r,workbench=url_for('main.workbench',device_id=r['device_id'],focus=r['ref_des'])) for r in rows])
@main.post('/api/bookmarks/<int:device_id>')
@login_required
def bookmark(device_id):
 require_csrf(); db=get_db(); x=db.execute('SELECT 1 FROM bookmarks WHERE user_id=? AND device_id=?',(g.user['id'],device_id)).fetchone()
 if x:db.execute('DELETE FROM bookmarks WHERE user_id=? AND device_id=?',(g.user['id'],device_id)); val=False
 else:db.execute('INSERT INTO bookmarks(user_id,device_id) VALUES(?,?)',(g.user['id'],device_id)); val=True
 db.commit(); return jsonify(bookmarked=val)
@main.post('/api/notes')
@login_required
def notes():
 require_csrf(); p=request.get_json(force=True); db=get_db(); db.execute('INSERT INTO tech_notes(user_id,device_id,ref_des,note_text) VALUES(?,?,?,?) ON CONFLICT(user_id,device_id,ref_des) DO UPDATE SET note_text=excluded.note_text,updated_at=CURRENT_TIMESTAMP',(g.user['id'],int(p['device_id']),p['ref_des'],p.get('note_text',''))); db.commit(); return jsonify(ok=True)

@main.post('/api/diagnose')
@login_required
def diagnose():
 require_csrf(); p=request.get_json(silent=True) or {}; db=get_db()
 try: device_id=int(p.get('device_id'))
 except (TypeError,ValueError): return jsonify(error='device_id_required'),400
 symptoms=(p.get('symptoms') or '').strip()
 if not symptoms: return jsonify(error='symptoms_required'),400
 d=db.execute('SELECT * FROM devices WHERE id=?',(device_id,)).fetchone()
 if not d: return jsonify(error='not_found'),404
 if not device_access(d): return jsonify(error='vip_required',upgrade='/pricing'),403
 words={w for w in re.findall(r'\w+',symptoms.lower()) if len(w)>2}
 scored=[]
 for c in db.execute('SELECT * FROM repair_cases WHERE device_id=?',(device_id,)):
  blob=' '.join(str(c[k] or '') for k in ('title_fa','title_en','symptoms_fa','symptoms_en','steps_fa','steps_en')).lower()
  score=sum(1 for w in words if w in blob)
  if score: scored.append((score,c))
 scored.sort(key=lambda x:-x[0])
 return jsonify([{'title_fa':c['title_fa'],'title_en':c['title_en'],'snippet':(c['symptoms_en'] or c['symptoms_fa'] or '')[:200],'highlight_refs':json_list(c['highlight_refs'])} for _,c in scored[:5]])

@main.route('/pricing',methods=['GET'])
@login_required
def pricing():
 db=get_db(); return render_template('pricing.html',plans=db.execute('SELECT * FROM plans ORDER BY price_irr').fetchall(),payments=db.execute('SELECT p.*,pl.code FROM payments p JOIN plans pl ON pl.id=p.plan_id WHERE user_id=? ORDER BY p.created_at DESC',(g.user['id'],)).fetchall())
@main.post('/payment/checkout/<int:plan_id>')
@login_required
def checkout(plan_id):
 require_csrf(); db=get_db(); plan=db.execute('SELECT * FROM plans WHERE id=?',(plan_id,)).fetchone()
 if not plan or plan['code']=='free': return redirect(url_for('main.pricing'))
 authority='MOCK-'+secrets.token_hex(10); mode='mock'; gateway=url_for('main.mock_gateway',authority=authority,_external=True)
 if current_app.config.get('ZARINPAL_MERCHANT_ID'):
  x=zarinpal_request(plan['price_irr'],plan['name_en'],url_for('main.payment_callback',_external=True)); authority=x['authority'];mode=x['mode'];gateway=x['url'] or gateway
 db.execute('INSERT INTO payments(user_id,plan_id,amount_irr,authority,status,gateway_mode) VALUES(?,?,?,?,?,?)',(g.user['id'],plan_id,plan['price_irr'],authority,'pending',mode));db.commit(); return redirect(gateway)
def _activate_plan(db,payment,ref_id):
 exp=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(days=payment['duration_days'])).isoformat()
 db.execute("UPDATE payments SET status='paid',ref_id=? WHERE id=?",(ref_id,payment['id']))
 db.execute('UPDATE users SET plan=?,sub_expires_at=? WHERE id=?',(payment['code'],exp,payment['user_id']))
 db.commit()
@main.route('/payment/mock/<authority>',methods=['GET','POST'])
def mock_gateway(authority):
 if request.method=='POST':
  db=get_db(); p=db.execute('SELECT p.*,pl.code,pl.duration_days FROM payments p JOIN plans pl ON pl.id=p.plan_id WHERE authority=?',(authority,)).fetchone()
  if not p: abort(404)
  if request.form.get('action')=='approve':
   _activate_plan(db,p,'MOCK-'+secrets.token_hex(6)); return redirect(url_for('main.payment_callback',authority=authority,Status='OK'))
  db.execute("UPDATE payments SET status='failed' WHERE id=?",(p['id'],)); db.commit(); return redirect(url_for('main.payment_callback',authority=authority,Status='NOK'))
 return render_template('mock_gateway.html',authority=authority)
@main.get('/payment/callback')
@login_required
def payment_callback():
 db=get_db(); p=db.execute('SELECT p.*,pl.code,pl.duration_days FROM payments p JOIN plans pl ON pl.id=p.plan_id WHERE authority=?',(request.args.get('authority'),)).fetchone()
 if not p: abort(404)
 if p['user_id']!=g.user['id']: abort(403)
 if p['status']=='paid': return redirect(url_for('main.pricing'))
 if p['status']=='pending' and request.args.get('Status')=='OK' and p['gateway_mode']=='zarinpal':
  try: verified,ref_id=zarinpal_verify(p['authority'],p['amount_irr'])
  except Exception: verified,ref_id=False,''
  if verified: _activate_plan(db,p,ref_id); return redirect(url_for('main.pricing'))
  db.execute("UPDATE payments SET status='failed' WHERE id=?",(p['id'],)); db.commit()
 return 'Payment cancelled',400

@main.route('/admin',methods=['GET','POST'])
@admin_required
def admin():
 db=get_db(); return render_template('admin.html',brands=db.execute('SELECT * FROM brands').fetchall(),devices=db.execute('SELECT d.*,b.name brand_name FROM devices d JOIN brands b ON b.id=d.brand_id').fetchall(),users=db.execute('SELECT * FROM users').fetchall(),cases=db.execute('SELECT r.*,d.model FROM repair_cases r JOIN devices d ON d.id=r.device_id').fetchall())
@main.post('/api/admin/device/<int:device_id>/export-cad')
@admin_required
def export_cad(device_id):
 require_csrf(); return jsonify(json.loads(export_device_cad_json(device_id)))
@main.post('/api/admin/import-brd/<int:device_id>')
@admin_required
def import_brd(device_id):
 require_csrf(); f=request.files.get('file');
 if not f:return jsonify(error='file_required'),400
 try:return jsonify(import_board_text(device_id,f.read().decode('utf-8')))
 except Exception as e:return jsonify(error=str(e)),400
@main.post('/api/admin/user/<int:user_id>')
@admin_required
def user_update(user_id):
 require_csrf(); p=request.get_json(force=True); db=get_db(); db.execute('UPDATE users SET role=?,plan=? WHERE id=?',(p.get('role','technician'),p.get('plan','free'),user_id));db.commit();return jsonify(ok=True)
def _user_upload_dir(user):
    """Uploads live in a per-user folder; only admins may read across users."""
    root=current_app.config['UPLOAD_FOLDER']
    if user['role']=='admin': return root
    private=os.path.join(root,str(user['id']))
    os.makedirs(private,exist_ok=True)
    return private
@main.get('/uploads/<path:filename>')
@login_required
def uploads(filename): return send_from_directory(_user_upload_dir(g.user),filename)
@main.get('/healthz')
def health(): return {'ok':True}

def create_app(config_class=Config):
 app=Flask(__name__,instance_relative_config=True,template_folder='../templates',static_folder='../static'); app.config.from_object(config_class)
 if not app.config.get('SECRET_KEY'):
  if app.config.get('IS_PRODUCTION') and not app.config.get('TESTING'): raise RuntimeError('SECRET_KEY is not set. Refusing to start with an insecure default; set the SECRET_KEY environment variable, e.g. python -c "import secrets;print(secrets.token_hex(32))"')
  app.config['SECRET_KEY']=secrets.token_hex(32); app.logger.warning('SECRET_KEY is not set; generated an ephemeral development key. Sessions will reset on restart and this is never allowed in production.')
 os.makedirs(app.config['UPLOAD_FOLDER'],exist_ok=True); app.register_blueprint(main); app.teardown_appcontext(close_db)
 @app.before_request
 def load_user():
  g.user=get_db().execute('SELECT * FROM users WHERE id=?',(session.get('user_id'),)).fetchone() if session.get('user_id') else None
 @app.context_processor
 def inject(): return {'user':g.get('user'),'csrf_token':csrf_token(),'lang':session.get('lang',g.user['preferred_lang'] if g.get('user') else 'fa')}
 return app
