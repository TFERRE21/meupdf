package br.com.oolivo.pdf;

import android.content.Context;
import android.content.res.ColorStateList;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.view.*;
import android.widget.*;

/** Small native UI kit with consistent 24dp line icons and touch targets. */
final class OolivoUi {
    static final int NAVY=0xff102b3c, GREEN=0xff008d78, TEAL=0xff096d60,
            BG=0xfff4f6f8, PAPER=0xffffffff, LINE=0xffdce2e7, MUTED=0xff526374;
    private OolivoUi(){}
    static int dp(Context c,int n){return Math.round(n*c.getResources().getDisplayMetrics().density);}
    static GradientDrawable background(Context c,int fill,int stroke,int radius){
        GradientDrawable g=new GradientDrawable();g.setColor(fill);g.setCornerRadius(dp(c,radius));
        if(stroke!=0)g.setStroke(dp(c,1),stroke);return g;
    }
    static void surface(View v,int fill,int stroke,int radius,boolean interactive){
        GradientDrawable shape=background(v.getContext(),fill,stroke,radius);
        v.setBackground(interactive?new RippleDrawable(ColorStateList.valueOf(0x22008d78),shape,null):shape);
    }
    static TextView text(Context c,String value,int sp,int color,boolean bold){
        TextView t=new TextView(c);t.setText(value);t.setTextSize(sp);t.setTextColor(color);
        t.setTypeface(Typeface.create(bold?"sans-serif-medium":"sans-serif",Typeface.NORMAL));
        t.setGravity(Gravity.CENTER_VERTICAL);t.setIncludeFontPadding(true);return t;
    }
    static LinearLayout vertical(Context c){LinearLayout l=new LinearLayout(c);l.setOrientation(LinearLayout.VERTICAL);return l;}
    static LinearLayout horizontal(Context c){LinearLayout l=new LinearLayout(c);l.setGravity(Gravity.CENTER_VERTICAL);return l;}
    static void action(View view,String desc,Runnable op){
        view.setContentDescription(desc);view.setFocusable(true);view.setClickable(true);
        view.setOnClickListener(v->op.run());
    }
    static LinearLayout iconButton(Context c,String icon,String title,int fg,int fill,int stroke,boolean stack,Runnable op){
        LinearLayout l=stack?vertical(c):horizontal(c);l.setGravity(Gravity.CENTER);
        l.setPadding(dp(c,stack?3:4),dp(c,4),dp(c,stack?3:4),dp(c,4));
        Glyph g=new Glyph(c,icon,fg);l.addView(g,dp(c,stack?23:20),dp(c,stack?23:20));
        TextView t=text(c,title,stack?11:13,fg,true);t.setGravity(Gravity.CENTER);t.setMaxLines(2);
        t.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        LinearLayout.LayoutParams lp=stack?new LinearLayout.LayoutParams(-1,-2):new LinearLayout.LayoutParams(-2,-2);
        if(stack)lp.topMargin=dp(c,3);else lp.leftMargin=dp(c,6);l.addView(t,lp);
        surface(l,fill,stroke,12,true);action(l,title,op);return l;
    }
    static Glyph iconOnly(Context c,String name,String desc,int color,Runnable op){
        Glyph g=new Glyph(c,name,color);g.setPadding(dp(c,10),dp(c,10),dp(c,10),dp(c,10));
        surface(g,Color.TRANSPARENT,0,12,true);g.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);action(g,desc,op);return g;
    }
    static void recolor(LinearLayout btn,int fg,int fill,int stroke){
        surface(btn,fill,stroke,12,true);
        for(int i=0;i<btn.getChildCount();i++){
            View v=btn.getChildAt(i);
            if(v instanceof Glyph)((Glyph)v).setTint(fg);
            else if(v instanceof TextView)((TextView)v).setTextColor(fg);
        }
    }

    /** Original simple line illustrations, rendered at any density without bitmap assets. */
    static final class Glyph extends View {
        String kind;int tint;
        final Paint pen=new Paint(Paint.ANTI_ALIAS_FLAG);
        Glyph(Context c,String kind,int tint){super(c);this.kind=kind;this.tint=tint;setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);}
        void setTint(int c){tint=c;invalidate();}
        void setKind(String s){kind=s;invalidate();}
        void line(Canvas c,float... xs){
            Path p=new Path();p.moveTo(xs[0],xs[1]);for(int j=2;j<xs.length;j+=2)p.lineTo(xs[j],xs[j+1]);c.drawPath(p,pen);
        }
        void poly(Canvas c,float... xs){
            Path p=new Path();p.moveTo(xs[0],xs[1]);for(int j=2;j<xs.length;j+=2)p.lineTo(xs[j],xs[j+1]);p.close();c.drawPath(p,pen);
        }
        void rect(Canvas c,float l,float t,float r,float b,float radius){c.drawRoundRect(l,t,r,b,radius,radius,pen);}
        void dot(Canvas c,float x,float y,float r){Paint.Style s=pen.getStyle();pen.setStyle(Paint.Style.FILL);c.drawCircle(x,y,r,pen);pen.setStyle(s);}
        void file(Canvas c,float x,float y,float w,float h){
            line(c,x+2,y,x+w-5,y,x+w,y+5,x+w,y+h-2,x+w-2,y+h,x+2,y+h,x,y+h-2,x,y+2,x+2,y);
            line(c,x+w-5,y,x+w-5,y+5,x+w,y+5);
        }
        @Override protected void onDraw(Canvas c){
            super.onDraw(c);
            float w=getWidth()-getPaddingLeft()-getPaddingRight(),h=getHeight()-getPaddingTop()-getPaddingBottom();
            float scale=Math.min(w,h)/24f;if(scale<=0)return;
            c.save();c.translate(getPaddingLeft()+(w-24*scale)/2,getPaddingTop()+(h-24*scale)/2);c.scale(scale,scale);
            pen.setColor(tint);pen.setStyle(Paint.Style.STROKE);pen.setStrokeWidth(1.8f);pen.setStrokeJoin(Paint.Join.ROUND);pen.setStrokeCap(Paint.Cap.ROUND);
            switch(kind){
                case "pdf":
                    pen.setStyle(Paint.Style.FILL);pen.setColor(0xffe83243);
                    poly(c,4,1,15,1,21,7,21,21,19,23,4,23,2,21,2,3);
                    pen.setColor(0xffff9299);poly(c,15,1,15,7,21,7);
                    pen.setColor(Color.WHITE);pen.setTextSize(7.5f);pen.setTypeface(Typeface.DEFAULT_BOLD);pen.setTextAlign(Paint.Align.CENTER);c.drawText("PDF",11.5f,17,pen);break;
                case "search":c.drawCircle(10,10,6,pen);line(c,14.5f,14.5f,21,21);break;
                case "open":file(c,4,2,16,20);line(c,8,15,16,15);line(c,12,11,12,19);break;
                case "merge":file(c,8,2,13,16);pen.setColor(tint);line(c,6,6,4,6,3,8,3,20,5,22,16,22,18,20);break;
                case "extract":file(c,4,2,16,20);line(c,8,12,16,12);line(c,12,8,12,16);line(c,15,19,21,19);break;
                case "image":rect(c,2,3,22,21,2);c.drawCircle(8,8,2,pen);line(c,3,18,10,11,15,16,18,13,22,17);break;
                case "swap":line(c,3,7,21,7,16,2);line(c,21,17,3,17,8,22);break;
                case "home":poly(c,2,11,12,2,22,11,19.5f,11,19.5f,22,14.5f,22,14.5f,15,9.5f,15,9.5f,22,4.5f,22,4.5f,11);break;
                case "folder":poly(c,2,6,2,20,22,20,22,8,12,8,9,5,2,5);break;
                case "tools":line(c,13,5,18,2,21,5,19,9,15,10,6,20,3,21,2,18,12,9,13,5);line(c,3,3,7,7);line(c,16,15,21,20);break;
                case "account":c.drawCircle(12,7,4,pen);c.drawArc(3,13,21,25,180,180,false,pen);line(c,3,19,3,22,21,22,21,19);break;
                case "back":line(c,14,5,7,12,14,19);line(c,7,12,22,12);break;
                case "chevron":line(c,9,5,16,12,9,19);break;
                case "prev":line(c,15,5,8,12,15,19);break;
                case "next":line(c,9,5,16,12,9,19);break;
                case "down":line(c,5,9,12,16,19,9);break;
                case "bookmark":case "bookmarked":
                    if(kind.equals("bookmarked"))pen.setStyle(Paint.Style.FILL_AND_STROKE);
                    poly(c,5,3,19,3,19,22,12,17,5,22);break;
                case "more":dot(c,12,5,1.5f);dot(c,12,12,1.5f);dot(c,12,19,1.5f);break;
                case "moreh":dot(c,5,12,1.5f);dot(c,12,12,1.5f);dot(c,19,12,1.5f);break;
                case "fit":line(c,8,3,3,3,3,8);line(c,16,3,21,3,21,8);line(c,3,16,3,21,8,21);line(c,21,16,21,21,16,21);line(c,7,9,17,9);line(c,7,15,17,15);break;
                case "focus":line(c,8,3,3,3,3,8);line(c,16,3,21,3,21,8);line(c,3,16,3,21,8,21);line(c,21,16,21,21,16,21);break;
                case "hand":
                    line(c,7,14,7,5,9,3,11,5,11,12,11,3,13,2,15,3,15,12,15,5,17,4,19,6,19,14,20,12,22,13,20,19,16,22,10,22,3,14,3,12,5,11,7,14);break;
                case "highlight":
                    pen.setColor(0xffe9bd13);pen.setStyle(Paint.Style.FILL);rect(c,3,19,21,22,1);pen.setColor(tint);pen.setStyle(Paint.Style.STROKE);
                    poly(c,4,15,16,3,21,8,9,20,4,20);line(c,4,15,9,20);break;
                case "pen":poly(c,3,17,16,4,20,4,21,7,8,20,3,21);line(c,14,6,19,11);break;
                case "copy":rect(c,8,8,22,22,2);line(c,5,16,2,16,2,2,16,2,16,5);break;
                case "text":line(c,4,5,20,5);line(c,12,5,12,21);line(c,8,21,16,21);break;
                case "lock":rect(c,5,10,19,22,2);c.drawArc(7,2,17,14,180,180,false,pen);line(c,7,8,7,10);line(c,17,8,17,10);dot(c,12,15,1.5f);break;
                case "star":poly(c,12,2,15,9,22,9,17,14,19,22,12,17,5,22,7,14,2,9,9,9);break;
                case "sun":c.drawCircle(12,12,5,pen);for(int i=0;i<8;i++){double a=i*Math.PI/4;line(c,12+8*(float)Math.cos(a),12+8*(float)Math.sin(a),12+10*(float)Math.cos(a),12+10*(float)Math.sin(a));}break;
                case "settings":c.drawCircle(12,12,6,pen);c.drawCircle(12,12,2,pen);for(int i=0;i<8;i++){double a=i*Math.PI/4;line(c,12+6*(float)Math.cos(a),12+6*(float)Math.sin(a),12+10*(float)Math.cos(a),12+10*(float)Math.sin(a));}break;
                case "shield":poly(c,12,2,21,5,20,15,16,20,12,22,8,20,4,15,3,5);line(c,8,12,11,15,16,9);break;
                case "download":line(c,12,3,12,16,7,11);line(c,12,16,17,11);line(c,3,15,3,21,21,21,21,15);break;
                default: file(c,4,2,16,20);break;
            }
            c.restore();
        }
    }
}
