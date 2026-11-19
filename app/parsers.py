"""Safe portable BoardView ASCII and JSON CAD importer/exporter."""
import json,re,sqlite3
from .database import get_db

def _section(text,name):
    m=re.search(r'(?im)^\s*'+re.escape(name)+r'\s*:?\s*$',text)
    if not m:return ''
    tail=text[m.end():]
    nxt=re.search(r'(?im)^\s*(?:BRDOUT|PARTS|PINS|NAILS|NETS|END)\s*:?\s*$',tail)
    return tail[:nxt.start()] if nxt else tail

def parse_brd(text):
    if not isinstance(text,str): raise ValueError('BoardView input must be text')
    if len(text)>32*1024*1024: raise ValueError('BoardView input too large')
    stripped=text.lstrip()
    if stripped.startswith('{'):
        data=json.loads(text)
        return _normalize_bundle(data)
    if not re.search(r'(?im)^\s*(?:BRDOUT|PARTS|NAILS|PINS)\b',text): raise ValueError('No BRDOUT/PARTS/PINS or NAILS sections found')
    parts={}; nets={}; pins=[]
    for line in _section(text,'PARTS').splitlines():
        s=line.strip()
        if not s or s.startswith(('#',';')):continue
        tok=re.split(r'[\s,|]+',s)
        if tok[0].lower() in ('refdes','part','name'):continue
        if len(tok)>=2: parts[tok[0]]={'ref_des':tok[0],'name':tok[1],'ic_code':tok[2] if len(tok)>2 and tok[2]!='-' else None,'package_type':'BGA','side':'top','x_mm':_num(tok,3),'y_mm':_num(tok,4),'width_mm':max(.8,_num(tok,5,.8)),'height_mm':max(.8,_num(tok,6,.8))}
    for line in (_section(text,'NETS') or _section(text,'BRDOUT')).splitlines():
        s=line.strip()
        if not s or s.startswith(('#',';')):continue
        tok=re.split(r'[\s,|]+',s)
        if tok[0].lower() in ('net','netname','name','brdout'):continue
        if len(tok)>=1 and tok[0] not in ('PARTS','PINS','NAILS'): nets[tok[0]]={'name':tok[0],'category':'ground' if tok[0].upper() in ('GND','GROUND') else 'power' if tok[0].upper().startswith(('PP','VCC','VBUS')) else 'data','nominal_voltage':None,'diode_reading':None,'resistance_ohm':None}
    pinsec=_section(text,'PINS') or _section(text,'NAILS')
    for line in pinsec.splitlines():
        s=line.strip()
        if not s or s.startswith(('#',';')):continue
        tok=re.split(r'[\s,|]+',s)
        if tok[0].lower() in ('part','refdes','pin','pin_number'):continue
        # Common forms: ref pin net x y [diameter], or pin ref net x y
        if len(tok)<3:continue
        if tok[0] in parts: ref,pin,net=tok[0],tok[1],tok[2]; xy=tok[3:]
        elif tok[1] in parts: pin,ref,net=tok[0],tok[1],tok[2]; xy=tok[3:]
        else: ref,pin,net=tok[0],tok[1],tok[2]; xy=tok[3:]
        parts.setdefault(ref,{'ref_des':ref,'name':ref,'package_type':'SMD2','side':'top','x_mm':0,'y_mm':0,'width_mm':1,'height_mm':1})
        nets.setdefault(net,{'name':net,'category':'ground' if net.upper()=='GND' else 'power' if net.upper().startswith(('PP','VCC','VBUS')) else 'data','nominal_voltage':None,'diode_reading':None,'resistance_ohm':None})
        pins.append({'ref_des':ref,'pin_number':pin,'pin_name':pin,'net_name':net,'rel_x_mm':_num(xy,0),'rel_y_mm':_num(xy,1),'diameter_mm':max(.1,_num(xy,2,.3))})
    if not parts: raise ValueError('No parts parsed from PARTS section')
    return {'parts':list(parts.values()),'nets':list(nets.values()),'pins':pins}

def _num(t,i,default=0):
    try:return float(t[i])
    except (IndexError,ValueError,TypeError):return default

def _normalize_bundle(data):
    if not isinstance(data,dict) or not isinstance(data.get('parts',data.get('components')),list): raise ValueError('Invalid CAD JSON bundle')
    return {'parts':data.get('parts',data.get('components',[])),'nets':data.get('nets',[]),'pins':data.get('pins',data.get('pads',[]))}

def import_board_text(device_id,text):
    bundle=parse_brd(text); db=get_db()
    # Transactional replacement for deterministic imports, preserving device metadata.
    try:
        with db:
            db.execute('DELETE FROM components WHERE device_id=?',(device_id,)); db.execute('DELETE FROM nets WHERE device_id=?',(device_id,))
            net_ids={}
            for n in bundle['nets']:
                name=str(n.get('name','NET'))[:120]
                cur=db.execute('INSERT INTO nets(device_id,name,category,nominal_voltage,diode_reading,resistance_ohm) VALUES(?,?,?,?,?,?)',(device_id,name,n.get('category','data') if n.get('category') in ('power','ground','nc','data','clock','rf') else 'data',n.get('nominal_voltage'),n.get('diode_reading'),n.get('resistance_ohm'))); net_ids[name]=cur.lastrowid
            comp_ids={}
            for p in bundle['parts']:
                ref=str(p.get('ref_des') or p.get('ref') or p.get('name') or 'U?')[:80]
                pkg=p.get('package_type','SMD2'); pkg=pkg if pkg in ('BGA','QFN','SMD2','FPC','SOT','TESTPOINT') else 'SMD2'
                side=p.get('side','top'); side=side if side in ('top','bottom') else 'top'
                cur=db.execute('INSERT INTO components(device_id,ref_des,name,ic_code,package_type,side,x_mm,y_mm,width_mm,height_mm,rotation_deg) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(device_id,ref,str(p.get('name',ref))[:160],p.get('ic_code'),pkg,side,_num([p.get('x_mm')],0),_num([p.get('y_mm')],0),_num([p.get('width_mm')],.8),_num([p.get('height_mm')],.8),_num([p.get('rotation_deg')],0))); comp_ids[ref]=cur.lastrowid
            for pad in bundle['pins']:
                ref=str(pad.get('ref_des') or pad.get('component') or pad.get('ref') or '')
                if ref not in comp_ids: continue
                net=str(pad.get('net_name') or pad.get('net') or 'NC')
                if net not in net_ids:
                    c=db.execute("INSERT INTO nets(device_id,name,category) VALUES(?,?,?)",(device_id,net,'nc' if net.upper()=='NC' else 'data')); net_ids[net]=c.lastrowid
                db.execute('INSERT INTO pads(component_id,device_id,pin_number,pin_name,net_id,rel_x_mm,rel_y_mm,shape,diameter_mm,diode_override,voltage_override) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(comp_ids[ref],device_id,str(pad.get('pin_number',pad.get('pin','1'))),str(pad.get('pin_name',''))[:100],net_ids[net],_num([pad.get('rel_x_mm',pad.get('x',0))],0),_num([pad.get('rel_y_mm',pad.get('y',0))],0),'rect' if pad.get('shape')=='rect' else 'circle',_num([pad.get('diameter_mm',pad.get('diameter',.3))],.3),pad.get('diode_override'),pad.get('voltage_override')))
    except sqlite3.IntegrityError as e: raise ValueError('Invalid or duplicate BoardView data: '+str(e))
    return {'components':len(bundle['parts']),'nets':len(net_ids),'pads':len(bundle['pins'])}

def export_device_cad_json(device_id):
    db=get_db(); device=db.execute('SELECT * FROM devices WHERE id=?',(device_id,)).fetchone()
    if not device: raise ValueError('Device not found')
    parts=[dict(r) for r in db.execute('SELECT * FROM components WHERE device_id=? ORDER BY ref_des',(device_id,))]
    nets=[dict(r) for r in db.execute('SELECT * FROM nets WHERE device_id=? ORDER BY name',(device_id,))]
    pins=[]
    for r in db.execute('SELECT p.*,c.ref_des,n.name net_name FROM pads p JOIN components c ON c.id=p.component_id LEFT JOIN nets n ON n.id=p.net_id WHERE p.device_id=?',(device_id,)):
        pins.append(dict(r))
    return json.dumps({'format':'dzkj-cad-v1','device':dict(device),'parts':parts,'nets':nets,'pins':pins},ensure_ascii=False,indent=2)
