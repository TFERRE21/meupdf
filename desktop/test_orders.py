from flask import Flask
from orders import attach_pdf
from unittest.mock import patch,MagicMock
app=Flask(__name__)
limit=MagicMock()
limit.limit.return_value=lambda f:f
attach_pdf(app,limit,'https://example.invalid')
client=app.test_client()
code='DEADBEEF12345678'
charge=dict(paid=True,disputed=False,amount_refunded=0)
s=dict(livemode=True,mode='payment',amount_total=1990,currency='brl',metadata={'app':'oolivo-win-pro'},client_reference_id=code,status='complete',payment_status='paid',payment_intent=dict(currency='brl',status='succeeded',amount_received=1990,latest_charge=charge))
def check():
    return client.post('/oolivo/status',json={'device':code,'order':'cs_live_example'}).get_json().get('active',False)
with patch('stripe.checkout.Session.retrieve',return_value=s):
    assert check()
    for k,v in [('amount_total',1900),('currency','usd'),('payment_status','unpaid'),('client_reference_id','other'),('livemode',False)]:
        with patch.dict(s,{k:v}):assert not check()
    charge['amount_refunded']=1990
    assert not check()
print('Payment validation OK')
import stripe
with patch('stripe.Account.retrieve'),patch('orders.hashlib.sha256') as hashed,patch.object(stripe,'api_key','sk_live_mock'),patch('stripe.checkout.Session.create') as create:
    hashed.return_value.hexdigest.return_value='33b1534625dbc0f9916f83f7058f21a77c306995b4a9f7c00f5db42f9088ae9f'
    create.return_value=MagicMock(id='cs_live_example',url='https://checkout.stripe.com/c/pay/example')
    r=client.post('/oolivo/checkout',json={'device':code,'amount':2})
    assert r.status_code==200 and r.json['order']=='cs_live_example'
    fields=create.call_args.kwargs
    assert fields['mode']=='payment' and fields['line_items'][0]['price_data']['unit_amount']==1990
    assert fields['client_reference_id']==code
    assert client.post('/oolivo/checkout',json={'device':'invalid'}).status_code==400
    assert create.call_count==1
assert client.get('/oolivo/').status_code==200

charge['amount_refunded']=0
for cur,amount in [('brl',1990),('usd',990),('eur',990),('gbp',790)]:
    with patch('stripe.Account.retrieve',return_value=MagicMock(id='acct_1T4SvgCCSBhBJict')),patch.object(stripe,'api_key','sk_live_mock'),patch('stripe.checkout.Session.create') as make:
        make.return_value=MagicMock(id='cs_live_example',url='https://checkout.stripe.com/c/pay/example')
        response=client.post('/oolivo/checkout',json={'device':code,'currency':cur,'amount':1})
        assert response.json['currency']==cur
        item=make.call_args.kwargs['line_items'][0]['price_data']
        assert (item['currency'],item['unit_amount'])==(cur,amount)
    with patch('stripe.checkout.Session.retrieve',return_value=s),patch.dict(s,currency=cur,amount_total=amount),patch.dict(s['payment_intent'],currency=cur,amount_received=amount):
        assert check()
        with patch.dict(s['payment_intent'],amount_received=amount-1):assert not check()
        with patch.dict(charge,disputed=True):assert not check()
for bad in ('xxx',[],None):
    assert client.post('/oolivo/checkout',json={'device':code,'currency':bad}).status_code==400
print('Multi-currency OK')

with patch('stripe.Account.retrieve',return_value=MagicMock(id='acct_1T4SvgCCSBhBJict')),patch.object(stripe,'api_key','sk_live_mock'),patch('stripe.checkout.Session.create') as make,patch('stripe.checkout.Session.retrieve') as fetch,patch('stripe.checkout.Session.expire') as expire:
    class Session(dict):
        __getattr__=dict.__getitem__
    pending=Session(s,id='cs_live_pending',status='open',payment_status='unpaid',url='https://checkout.stripe.com/c/pay/example')
    fetch.return_value=pending
    make.return_value=MagicMock(id='cs_live_new',url='https://checkout.stripe.com/c/pay/new')
    body=dict(device=code,order=pending.id)
    assert client.post('/oolivo/checkout',json=body).json['order']==pending.id
    expire.assert_not_called()
    assert client.post('/oolivo/checkout',json=dict(body,currency='eur')).json['order']=='cs_live_new'
    expire.assert_called_once_with(pending.id)
    fetch.return_value=s
    assert client.post('/oolivo/checkout',json=dict(body,currency='usd')).json['active']
    make.assert_called_once()
