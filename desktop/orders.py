"""Oolivo Windows. Attach only to a Flask service with the Oolivo live key."""
import re,time,hashlib
from flask import request,jsonify
import stripe

def attach_pdf(app,limiter,base):
    def owned(s,code):
        return (s.get('livemode') is True and s.get('mode')=='payment' and
            s.get('amount_total')==1990 and s.get('currency')=='brl' and
            s.get('metadata',{}).get('app')=='oolivo-win-pro' and
            s.get('client_reference_id')==code)
    def check(s,code):
        if not owned(s,code):return dict(ended=True)
        if s.get('status')=='expired':return dict(ended=True)
        if s.get('payment_status')!='paid' or s.get('status')!='complete':return dict(active=False)
        intent=s['payment_intent']
        charge=intent['latest_charge']
        ok=(intent['status']=='succeeded' and intent['amount_received']==1990 and charge['paid'] and not charge['disputed'] and charge['amount_refunded']==0)
        return dict(active=ok,device=code,ended=not ok)
    @app.get('/oolivo/thanks')
    def pdf_thanks():
        return '<meta charset=utf-8><title>Oolivo PDF</title><h1>Volte ao Oolivo PDF</h1><p>O programa verifica o pagamento diretamente na Stripe. Se já fechou, abra novamente no mesmo computador.</p>'
    @app.post('/oolivo/<op>')
    @limiter.limit('30 per minute')
    def pdf_order(op):
        b=request.get_json(silent=True)
        if not isinstance(b,dict) or op not in ('checkout','status'):return jsonify(error='invalid'),400
        code=b.get('device');order=b.get('order','')
        if not isinstance(code,str) or not re.fullmatch('[0-9A-F]{16}',code) or not isinstance(order,str) or len(order)>180:return jsonify(error='invalid'),400
        try:
            if order:
                if not re.fullmatch('cs_live_[A-Za-z0-9_]+',order):return jsonify(error='invalid'),400
                s=stripe.checkout.Session.retrieve(order,expand=['payment_intent.latest_charge'])
                if not owned(s,code):return jsonify(error='mismatch'),403
                if op=='status' or s['status']=='complete':return jsonify(check(s,code))
                if s['status']=='open':return jsonify(order=s.id,url=s.url)
            if op!='checkout':return jsonify(error='missing'),400
            if not stripe.api_key or not stripe.api_key.startswith(('sk_live_','rk_live_')):return jsonify(error='offline'),503
            s=stripe.checkout.Session.create(mode='payment',client_reference_id=code,
                payment_method_types=['card'],metadata={'app':'oolivo-win-pro'},
                payment_intent_data={'metadata':{'app':'oolivo-win-pro','device':code}},
                line_items=[dict(quantity=1,price_data=dict(currency='brl',unit_amount=1990,
                product_data=dict(name='Oolivo PDF Pro para Windows',description='Compra única para um computador. Ativação no aplicativo.')))],
                success_url=base+'/oolivo/thanks',cancel_url=base+'/oolivo/',
                idempotency_key='oolivo-'+code+'-'+str(int(time.time())//1800))
            return jsonify(order=s.id,url=s.url)
        except stripe.StripeError:return jsonify(error='unavailable'),503
