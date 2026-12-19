import {createClient} from 'npm:@supabase/supabase-js@2'
const url=Deno.env.get('SUPABASE_URL')!
const key=Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!
const opts={auth:{persistSession:false,autoRefreshToken:false}}
const reply=(status:number,msg:string)=>Response.json({msg},{status})
Deno.serve(async req=>{
 if(req.method==='GET')return new Response('Oolivo PDF | Exclusão de conta\n\nNo aplicativo, entre em Minha conta e escolha Excluir conta. Sem acesso ao app, solicite a exclusão pelo canal de suporte indicado na ficha Oolivo PDF do Google Play, informando seu nome de usuário. Nunca envie a senha. Será necessário validar a titularidade. A exclusão remove o cadastro e as sessões. Os documentos continuam no dispositivo. Cancele assinaturas separadamente no Google Play.',{headers:{'Content-Type':'text/plain; charset=UTF-8'}})
 if(req.method!=='POST')return reply(405,'method')
 try{
 const {action,username,password}=await req.json()
 const admin=createClient(url,key,opts)
 if(action==='delete'){
   const bearer=req.headers.get('authorization')?.match(/^Bearer (.+)$/i)?.[1]
   if(!bearer)return reply(401,'auth')
   const {data:{user},error}=await admin.auth.getUser(bearer)
   if(error||!user||!user.email||typeof password!=='string')return reply(401,'auth')
   const verify=createClient(url,Deno.env.get('SUPABASE_ANON_KEY')!,opts)
   const confirmation=await verify.auth.signInWithPassword({email:user.email,password})
   if(confirmation.error||confirmation.data.user?.id!==user.id)return reply(403,'auth')
   const result=await admin.auth.admin.deleteUser(user.id)
   return result.error?reply(500,'failed'):reply(200,'deleted')
 }
 if(action!=='register'||typeof username!=='string'||!/^[a-z0-9_]{4,30}$/.test(username)||typeof password!=='string'||password.length<10||new TextEncoder().encode(password).length>72)return reply(400,'invalid')
 const ip=req.headers.get('x-forwarded-for')?.split(',').pop()?.trim()||'unknown'
 const bucket=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(ip+key))
 const {data:allowed,error:limited}=await admin.rpc('allow_registration',{client_hash:Array.from(new Uint8Array(bucket)).join('-')})
 if(limited||!allowed)return reply(429,'limit')
 // Internal sign-in identifier only. No user-supplied email is marked as verified.
 const {error}=await admin.auth.admin.createUser({email:username+'@accounts.oolivo.invalid',password,email_confirm:true,user_metadata:{username}})
 return error?reply(409,'unavailable'):reply(201,'created')
 }catch{return reply(400,'invalid')}
})