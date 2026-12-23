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
s=dict(livemode=True,mode='payment',amount_total=1990,currency='brl',metadata={'app':'oolivo-win-pro'},client_reference_id=code,status='complete',payment_status='paid',payment_intent=dict(status='succeeded',amount_received=1990,latest_charge=charge))
def check():
    return client.post('/oolivo/status',json={'device':code,'order':'cs_live_example'}).get_json().get('active',False)
with patch('stripe.checkout.Session.retrieve',return_value=s):
    assert check()
    for k,v in [('amount_total',1900),('currency','usd'),('payment_status','unpaid'),('client_reference_id','other'),('livemode',False)]:
        with patch.dict(s,{k:v}):assert not check()
    charge['amount_refunded']=1990
    assert not check()
print('Payment validation OK')