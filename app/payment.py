"""ZarinPal v4 REST adapter and offline local simulator."""
import json,urllib.request,urllib.error,secrets
from flask import current_app

def zarinpal_request(amount_irr,description,callback_url):
    merchant=current_app.config.get('ZARINPAL_MERCHANT_ID','')
    if not merchant: return {'mode':'mock','authority':'MOCK-'+secrets.token_hex(10),'url':None}
    sandbox=current_app.config.get('ZARINPAL_SANDBOX',True)
    base='https://sandbox.zarinpal.com/pg/v4/payment' if sandbox else 'https://api.zarinpal.com/pg/v4/payment'
    payload={'merchant_id':merchant,'amount':int(amount_irr),'description':description,'callback_url':callback_url}
    req=urllib.request.Request(base+'/request.json',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'},method='POST')
    try:
        with urllib.request.urlopen(req,timeout=15) as res: data=json.loads(res.read().decode())
    except (urllib.error.URLError,TimeoutError,ValueError) as e: raise RuntimeError('ZarinPal request failed: '+str(e))
    result=data.get('data',{}); authority=result.get('authority')
    if not authority or data.get('errors'): raise RuntimeError('ZarinPal rejected payment request')
    url=('https://sandbox.zarinpal.com/pg/StartPay/' if sandbox else 'https://www.zarinpal.com/pg/StartPay/')+authority
    return {'mode':'zarinpal','authority':authority,'url':url}

def zarinpal_verify(authority,amount_irr):
    merchant=current_app.config.get('ZARINPAL_MERCHANT_ID',''); sandbox=current_app.config.get('ZARINPAL_SANDBOX',True)
    base='https://sandbox.zarinpal.com/pg/v4/payment' if sandbox else 'https://api.zarinpal.com/pg/v4/payment'
    payload={'merchant_id':merchant,'amount':int(amount_irr),'authority':authority}
    req=urllib.request.Request(base+'/verify.json',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'},method='POST')
    with urllib.request.urlopen(req,timeout=15) as res: data=json.loads(res.read().decode())
    result=data.get('data',{}); return result.get('code') in (100,101),str(result.get('ref_id',''))
