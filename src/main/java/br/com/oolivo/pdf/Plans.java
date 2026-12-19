package br.com.oolivo.pdf;
import android.app.*;
import android.content.*;
import android.net.Uri;
import android.view.*;
import android.widget.*;
import com.android.billingclient.api.*;
import com.google.android.gms.ads.*;
import com.google.android.ump.*;
import java.util.*;

final class Plans {
 static final String SKU="oolivo_pro", SUB=BillingClient.ProductType.SUBS;
 final Main a;final BillingClient client;final ConsentInformation privacy;
 boolean paidByPlay,complimentary,active,checked,requested,eligible,connecting;
 AdView ad; LinearLayout slot;
 ProductDetails product;String token,price;
 Plans(Main owner){
  a=owner;if(!a.adult){privacy=null;client=null;return;}
  syncPlan();int n=a.db.getInt("launches",0)+1;
  a.db.edit().putInt("launches",n).apply();
  eligible=n-a.db.getInt("lastBannerLaunch",-3)>=3 && System.currentTimeMillis()-a.db.getLong("adTime",0)>=86400000L;
  privacy=UserMessagingPlatform.getConsentInformation(a);
  client=BillingClient.newBuilder(a).setListener((result,list)->{
   if(ok(result))refresh();else if(result.getResponseCode()!=1)a.toast("Não foi possível concluir a compra.");
  }).enablePendingPurchases(PendingPurchasesParams.newBuilder().enableOneTimeProducts().build()).enableAutoServiceReconnection().build();
 }
 boolean ok(BillingResult r){return r.getResponseCode()==BillingClient.BillingResponseCode.OK;}
 boolean syncPlan(){
  boolean was=active;
  complimentary=a.adult&&a.account.complimentary();
  active=paidByPlay||complimentary;
  if(active)removeAd();
  return was!=active;
 }
 void resume(){
  if(syncPlan()&&a.home!=null&&a.home.isShown())a.dashboard();
  if(ad!=null)ad.resume();
  if(client.isReady()){refresh();return;}
  if(connecting)return;
  connecting=true;
  client.startConnection(new BillingClientStateListener(){
   public void onBillingServiceDisconnected(){connecting=false;}
   public void onBillingSetupFinished(BillingResult r){connecting=false;if(ok(r))refresh();}
  });
 }
 void refresh(){
  client.queryPurchasesAsync(QueryPurchasesParams.newBuilder().setProductType(SUB).build(),(r,list)->{
   if(!ok(r))return;
   boolean paid=false;
   for(Purchase p:list)if(p.getProducts().contains(SKU)&&p.getPurchaseState()==Purchase.PurchaseState.PURCHASED){
    paid=true;
    if(!p.isAcknowledged())client.acknowledgePurchase(AcknowledgePurchaseParams.newBuilder().setPurchaseToken(p.getPurchaseToken()).build(),result->{if(!ok(result))a.runOnUiThread(()->a.toast("Reabra o app com internet para confirmar a assinatura."));});
   }
   final boolean granted=paid;
   a.runOnUiThread(()->{if(a.isDestroyed())return;paidByPlay=granted;boolean changed=syncPlan();checked=true;
    if(active)removeAd();
    if(changed&&a.home!=null&&a.home.isShown())a.dashboard();else maybeAd();
   });
  });
  QueryProductDetailsParams.Product item=QueryProductDetailsParams.Product.newBuilder().setProductId(SKU).setProductType(SUB).build();
  client.queryProductDetailsAsync(QueryProductDetailsParams.newBuilder().setProductList(Collections.singletonList(item)).build(),(r,data)->{
   if(a.isDestroyed())return;
   a.runOnUiThread(()->{product=null;price=null;token=null;});
   if(!ok(r))return;
   for(ProductDetails d:data.getProductDetailsList())if(d.getSubscriptionOfferDetails()!=null)
    for(ProductDetails.SubscriptionOfferDetails offer:d.getSubscriptionOfferDetails()){
     if(offer.getOfferId()!=null||!offer.getBasePlanId().equals("mensal"))continue;
     List<ProductDetails.PricingPhase> phases=offer.getPricingPhases().getPricingPhaseList();
     if(phases.size()!=1||phases.get(0).getPriceAmountMicros()!=5000000L||!"BRL".equals(phases.get(0).getPriceCurrencyCode())||!"P1M".equals(phases.get(0).getBillingPeriod())||phases.get(0).getRecurrenceMode()!=ProductDetails.RecurrenceMode.INFINITE_RECURRING)continue;
     a.runOnUiThread(()->{product=d;token=offer.getOfferToken();price=phases.get(0).getFormattedPrice();});return;
    }
  });
 }
 void show(){if(!a.adult){a.toast("Recurso indisponível nesta sessão.");return;}
  final ProductDetails selected=product;final String offerToken=token;
  AlertDialog.Builder b=new AlertDialog.Builder(a).setTitle(active?"Oolivo Premium ativo":"Escolha seu plano")
   .setMessage("GRÁTIS\nLeitura e anotações em PDF, voz, modo Pregação e visualização simplificada de DOCX, XLSX e PPTX. Banner ocasional na biblioteca.\n\nOOLIVO PREMIUM\nTudo do gratuito, sem anúncios. Salve documentos DOCX e planilhas XLSX simples. Exporte o conteúdo em tela para PDF. Imagens, fórmulas e layout original não são preservados.\n\n"+(complimentary&&!paidByPlay?"Acesso de cortesia pela conta Oolivo. Não há cobrança.":active?"Gerencie sua assinatura no Google Play.":product==null?"R$ 5,00 por mês. Assinatura ainda indisponível no Google Play.":price+" por mês. Renovação automática até cancelar no Google Play."))
   .setNegativeButton("Fechar",null).setNeutralButton("Restaurar",(d,w)->{resume();a.toast("Consultando o Google Play…");});
  if(complimentary&&!paidByPlay){b.show();return;}
  if(active)b.setPositiveButton("Gerenciar",(d,w)->{try{a.startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse("https://play.google.com/store/account/subscriptions?sku="+SKU+"&package="+a.getPackageName())));}catch(Exception e){a.toast("Abra Assinaturas no Google Play.");}});
  else if(product!=null&&checked)b.setPositiveButton("Assinar",(d,w)->{
   BillingFlowParams.ProductDetailsParams p=BillingFlowParams.ProductDetailsParams.newBuilder().setProductDetails(selected).setOfferToken(offerToken).build();
   if(!ok(client.launchBillingFlow(a,BillingFlowParams.newBuilder().setProductDetailsParamsList(Collections.singletonList(p)).build())))a.toast("Compra indisponível. Tente mais tarde.");
  });
  b.show();
 }
 void attach(LinearLayout body){
  slot=new LinearLayout(a);slot.setGravity(android.view.Gravity.CENTER);slot.setOrientation(1);body.addView(slot,-1,-2);
  if(ad!=null&&!active){slot.setPadding(0,a.dp(26),0,a.dp(24));if(ad.getParent()!=null)((ViewGroup)ad.getParent()).removeView(ad);slot.addView(ad);}
  TextView opt=a.label(body,"Privacidade dos anúncios",13,0xff71899c,false);
  opt.setGravity(17);opt.setMinHeight(a.dp(48));
  opt.setOnClickListener(v->{if(privacy.getPrivacyOptionsRequirementStatus()==ConsentInformation.PrivacyOptionsRequirementStatus.REQUIRED)
    UserMessagingPlatform.showPrivacyOptionsForm(a,e->{removeAd();eligible=false;});
    else a.toast("Sem opções adicionais de consentimento disponíveis.");});
  slot.post(this::maybeAd);
 }
 boolean visible(){return !a.isDestroyed()&&!a.isFinishing()&&a.foreground&&a.home!=null&&a.home.isShown()&&!a.busy&&!active;}
 void maybeAd(){
  if(!checked||requested||slot==null||!visible())return;
  requested=true;
  privacy.requestConsentInfoUpdate(a,new ConsentRequestParameters.Builder().build(),()->{
   if(!visible())return;
   UserMessagingPlatform.loadAndShowConsentFormIfRequired(a,error->{
    if(error!=null||!eligible||!privacy.canRequestAds()||!visible())return;
    display();
   });
  },error->{});
 }
 void display(){
    MobileAds.initialize(a,status->a.runOnUiThread(()->{
     if(!visible()||!eligible||!privacy.canRequestAds()||slot.getWidth()<=0)return;
     ad=new AdView(a);ad.setAdSize(AdSize.getCurrentOrientationAnchoredAdaptiveBannerAdSize(a,Math.max(200,(int)(slot.getWidth()/a.getResources().getDisplayMetrics().density))));ad.setAdUnitId(a.getString(R.string.banner_id));
     final AdView banner=ad;
     ad.setAdListener(new AdListener(){
      public void onAdLoaded(){
       if(ad!=banner)return;
       if(!visible()||!privacy.canRequestAds()){removeAd();return;}
       eligible=false;
       a.db.edit().putLong("adTime",System.currentTimeMillis()).putInt("lastBannerLaunch",a.db.getInt("launches",0)).apply();
       a.timer.postDelayed(()->{if(ad==banner)removeAd();},29000L);
      }
      public void onAdFailedToLoad(LoadAdError e){if(ad==banner)removeAd();}
     });
     slot.setPadding(0,a.dp(26),0,a.dp(24));slot.addView(ad);ad.loadAd(new AdRequest.Builder().build());
    }));
 }
 void removeAd(){if(ad!=null){AdView old=ad;ad=null;if(old.getParent()!=null)((ViewGroup)old.getParent()).removeView(old);old.destroy();if(slot!=null)slot.setPadding(0,0,0,0);}}
 void close(){removeAd();if(client!=null)client.endConnection();}
}