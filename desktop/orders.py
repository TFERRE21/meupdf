"""Oolivo Windows. Attach only to a Flask service with the Oolivo live key."""
import re,time,hashlib
from flask import request,jsonify
import stripe

PRICES={'brl':1990,'usd':990,'eur':990,'gbp':790}

def attach_pdf(app,limiter,base):
    def owned(s,code):
        return (s.get('livemode') is True and s.get('mode')=='payment' and
            s.get('currency') in PRICES and s.get('amount_total')==PRICES[s['currency']] and
            s.get('metadata',{}).get('app')=='oolivo-win-pro' and
            s.get('client_reference_id')==code)
    def check(s,code):
        if not owned(s,code):return dict(ended=True)
        if s.get('status')=='expired':return dict(ended=True)
        if s.get('payment_status')!='paid' or s.get('status')!='complete':return dict(active=False)
        intent=s['payment_intent']
        charge=intent['latest_charge']
        ok=(intent['status']=='succeeded' and intent['amount_received']==s['amount_total'] and intent.get('currency')==s['currency'] and charge['paid'] and not charge['disputed'] and charge['amount_refunded']==0)
        return dict(active=ok,device=code,ended=not ok)
    def merchant():
        return hashlib.sha256(stripe.Account.retrieve().id.encode()).hexdigest()=='33b1534625dbc0f9916f83f7058f21a77c306995b4a9f7c00f5db42f9088ae9f'
    @app.get('/oolivo/')
    def pdf_site():
        return "<!doctype html><html lang=\"pt-BR\"><meta charset=utf-8><meta name=viewport content=\"width=device-width,initial-scale=1\"><title>Oolivo PDF para Windows</title>\n<style>body{background:#f1f5ff;color:#112548;font:18px/1.6 system-ui;margin:0}main{max-width:960px;margin:auto;padding:6vw}small{letter-spacing:2px;font-weight:bold;color:#2856d9}h1{font-size:clamp(42px,7vw,82px);letter-spacing:-.055em;line-height:1.02;margin:36px 0}a{color:#254fc5}.download{display:inline-block;background:#215adc;color:white;text-decoration:none;padding:16px 26px;border-radius:15px;font-weight:bold;margin:14px 0}section{border-radius:20px;background:white;padding:24px;margin-top:30px}p{max-width:650px}footer{font-size:14px;margin-top:30px}</style><main><small>◉  OOLIVO PDF  /  WINDOWS</small><h1>Leia com foco.<br>Anote do seu jeito.</h1><p>Abra PDFs com senha, busque palavras e ouça o texto em voz alta. Os documentos ficam no computador.</p><a class=download href=\"https://github.com/TFERRE21/meupdf/releases/download/oolivo-windows/Oolivo-PDF-Setup.exe\">↓ Baixar para Windows</a><div>Windows 10 e 11 • x64 • Instalador sem assinatura digital</div><section><b>Leitura gratuita • Editor Pro por R$ 19,90</b><p>Teste as ferramentas antes de comprar. O Pro libera a gravação das cópias anotadas em um computador, sem mensalidade. Abra o botão Pro no programa.</p></section><footer>As atualizações são consultadas no GitHub. O checkout utiliza o código do computador para vincular a compra. <a href=\"mailto:tjesusferreira19@gmail.com\">Atendimento</a></footer></main></html>"
    @app.get('/oolivo/thanks')
    def pdf_thanks():
        return '<meta charset=utf-8><title>Oolivo PDF</title><h1>Volte ao Oolivo PDF</h1><p>O programa verifica o pagamento diretamente na Stripe. Se já fechou, abra novamente no mesmo computador.</p>'
    @app.post('/oolivo/<op>')
    @limiter.limit("90 per minute")
    @limiter.limit("6 per minute",exempt_when=lambda:request.path!='/oolivo/checkout')
    def pdf_order(op):
        b=request.get_json(silent=True)
        if not isinstance(b,dict) or op not in ('checkout','status'):return jsonify(error='invalid'),400
        code=b.get('device');order=b.get('order','')
        if not isinstance(code,str) or not re.fullmatch('[0-9A-F]{16}',code) or not isinstance(order,str) or len(order)>180:return jsonify(error='invalid'),400
        currency=b.get('currency','brl')
        if not isinstance(currency,str) or currency not in PRICES:return jsonify(error='currency'),400
        try:
            if order:
                if not re.fullmatch('cs_live_[A-Za-z0-9_]+',order):return jsonify(error='invalid'),400
                s=stripe.checkout.Session.retrieve(order,expand=['payment_intent.latest_charge'])
                if not owned(s,code):return jsonify(error='mismatch'),403
                if op=='status' or s['status']=='complete':return jsonify(check(s,code))
                if s['status']=='open':
                    if 'currency' not in b or s['currency']==currency:
                        return jsonify(order=s.id,url=s.url,currency=s['currency'])
                    # Only invalidate an unpaid link after an explicit currency change.
                    if not merchant():return jsonify(error='offline'),503
                    stripe.checkout.Session.expire(order)
            if op!='checkout':return jsonify(error='missing'),400
            if not stripe.api_key or not stripe.api_key.startswith(('sk_live_','rk_live_')):return jsonify(error='offline'),503
            if not merchant():return jsonify(error='offline'),503
            s=stripe.checkout.Session.create(mode='payment',client_reference_id=code,
                payment_method_types=['card'],metadata={'app':'oolivo-win-pro'},
                payment_intent_data={'metadata':{'app':'oolivo-win-pro','device':code}},
                line_items=[dict(quantity=1,price_data=dict(currency=currency,unit_amount=PRICES[currency],
                product_data=dict(name='Oolivo PDF Pro para Windows',description='Compra única para um computador. Ativação no aplicativo.')))],
                success_url=base+'/oolivo/thanks',cancel_url=base+'/oolivo/',
                idempotency_key='oolivo-v3-'+currency+'-'+hashlib.sha256(order.encode()).hexdigest()[:20]+'-'+code+'-'+str(int(time.time())//1800))
            return jsonify(order=s.id,url=s.url,currency=currency)
        except stripe.StripeError:return jsonify(error='unavailable'),503
