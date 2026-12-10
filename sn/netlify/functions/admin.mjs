import {createHash,randomBytes} from 'node:crypto';
import {json,store,env,mail,P,catalog,bust,servePdf,bundleLive,CFG,CP,rwp,rkey,rcode,mkToken,mkAdmin,isAdmin,passOkAsync,hashPw,same,PW_MIN,balance,settings} from './_lib.mjs';
const SLUG=/^[a-z0-9-]{1,80}$/,CATS=['kids','cooking','journals','novels','trading','websites'];
export default async (req,context)=>{
 const u=new URL(req.url),a=u.searchParams.get('a')||'',q=k=>u.searchParams.get(k)||'',s=store(),origin=u.origin;
 const g=async(k,d)=>(await s.get(k,{type:'json'}))||d,mark=async()=>{bust();};
 const all=async p=>{const o=[];for(const b of (await s.list({prefix:p})).blobs.slice(0,300))o.push([b.key,await g(b.key,null)]);return o;};
 const tries=async()=>{const ip=(context&&context.ip)||req.headers.get('x-nf-client-connection-ip')||'?',k='rl/a'+createHash('sha256').update(ip+new Date().toISOString().slice(0,13)).digest('hex').slice(0,22);return {k,c:((await s.get(k,{type:'json'}))||{c:0}).c};};
 const ck=(v)=>new Response('{"ok":true}',{headers:{'content-type':'application/json','set-cookie':'adm='+v+'; Path=/; HttpOnly; Secure; SameSite=Strict; Max-Age='+(v?43200:0)}});
 if(a==='health')return json({admin_password:env('ADMIN_PASSWORD').length>=6,password_source:(await s.get('adm/pw',{type:'json'}))?'saved in the admin page':env('ADMIN_PASSWORD').length>=6?'ADMIN_PASSWORD setting':env('TOKEN_SECRET').length>=16?'TOKEN_SECRET (fallback)':'none',token_secret:env('TOKEN_SECRET').length>=16,razorpay_keys:!!env('RAZORPAY_KEY_ID')&&!!env('RAZORPAY_KEY_SECRET'),razorpay_webhook_secret:!!env('RAZORPAY_WEBHOOK_SECRET'),email:!!env('BREVO_API_KEY')&&!!env('FROM_EMAIL'),export_key:env('EXPORT_KEY').length>=16,build_hook:!!env('BUILD_HOOK_URL'),diag:(()=>{const raw=String(Netlify.env.get('ADMIN_PASSWORD')??''),ks=typeof Netlify.env.toObject==='function'?Object.keys(Netlify.env.toObject()).filter(k=>/admin|pass/i.test(k)).map(k=>JSON.stringify(k)):[];return {deploy_context:(context&&context.deploy&&context.deploy.context)||'unknown',admin_or_pass_names_seen:ks,admin_value:raw===''?'EMPTY or not found':raw.length<6?'too short ('+raw.length+' characters)':'ok (6+ characters)',spaces_or_quotes_at_edges:raw!==raw.trim()||/^["']|["']$/.test(raw.trim())};})()});
 if(a==='login'&&req.method==='POST'){const b=await req.json().catch(()=>({}));
  if(env('TOKEN_SECRET').length<16)return json({error:'The server cannot see TOKEN_SECRET (missing or under 16 characters). Check it in Netlify, then deploy again.'},500);const rk=await tries(),saved=await s.get('adm/pw',{type:'json'});
  if(rk.c>=10)return json({error:'Too many wrong tries. Please wait an hour and try again.'},429);
  if(!(await passOkAsync(b.password))){await s.setJSON(rk.k,{c:rk.c+1});await new Promise(r=>setTimeout(r,1500));return json({error:saved?'Wrong password':'Wrong password. If you have not created one yet, use "Set or reset password" below.'},401);}return ck(mkAdmin());}
 if(a==='setpw'&&req.method==='POST'){const b=await req.json().catch(()=>({})),t=env('TOKEN_SECRET'),pw=String(b.password||'').trim(),rk=await tries();
  if(t.length<16)return json({error:'The server cannot see TOKEN_SECRET (missing or under 16 characters). Check it in Netlify, then deploy again.'},500);
  if(rk.c>=10)return json({error:'Too many wrong tries. Please wait an hour and try again.'},429);
  if(!same(String(b.key||'').trim(),t)){await s.setJSON(rk.k,{c:rk.c+1});await new Promise(r=>setTimeout(r,1500));return json({error:'That setup key is not right. It is the TOKEN_SECRET value from Netlify.'},401);}
  if(pw.length<PW_MIN)return json({error:'Use at least '+PW_MIN+' characters for the new password.'},400);
  await s.setJSON('adm/pw',hashPw(pw));return ck(mkAdmin());}
 if(a==='logout')return ck('');
 if(!isAdmin(req))return json({error:'login'},401);
 if(req.method!=='GET'&&req.headers.get('x-admin')!=='1')return json({error:'bad request'},400);
 const CAT=await catalog();
 if(a==='chpw'){const pw=String((await req.json().catch(()=>({}))).password||'').trim();if(pw.length<PW_MIN)return json({error:'Use at least '+PW_MIN+' characters.'},400);await s.setJSON('adm/pw',hashPw(pw));return json({ok:true});}
 if(a==='pdf'){const sl=q('slug');if(!SLUG.test(sl))return json({error:'bad'},400);if(!(CAT[sl]&&CAT[sl].pdf))return new Response('No PDF has been uploaded for this product yet.',{status:404});return servePdf(sl,s,async()=>{},true);}
 if(a==='me')return json({ok:true,dirty:!!((await s.get('adm/dirty',{type:'json'}))||{}).v});
 if(a==='orders'){const o=(await all('order/')).filter(x=>x[1]).map(([k,r])=>({oid:k.slice(6),email:r.email,title:(r.slugs||[r.slug]).map(x=>CAT[x]?.title||x).join(', '),t:r.t,dl:Object.values(r.dls||{}).reduce((a,x)=>a+x,0)+(typeof r.dl==='number'?r.dl:0)}));o.sort((x,y)=>y.t-x.t);return json({items:o.slice(0,100)});}
 if(a==='resend'){const b=await req.json(),r=await g('order/'+b.oid,null);if(!r)return json({error:'Order not found'},404);
  await mail(r.email,'Your download link: '+(CAT[r.slug]?.title||r.slug),`Here is your download link again:\n${origin}/thank-you/?t=${mkToken(b.oid,r.slug,Date.now())}\n\nThe link works for ${CFG.link_days} days.\n\nSharpalign`);return json({ok:true});}
 if(a==='resetdl'){const b=await req.json(),r=await g('order/'+b.oid,null);if(!r)return json({error:'Order not found'},404);r.dl=0;r.dls={};await s.setJSON('order/'+b.oid,r);return json({ok:true});}
 if(a==='credit'){const o=(await all('ref/')).filter(x=>x[1]).map(([k,r])=>{const [b,p]=balance(r);return {code:k.slice(4),email:r.email,avail:b,pending:p,earned:r.ledger.reduce((n,x)=>n+(x.type==='earn'?x.amt:0),0),refs:(r.refs||[]).length,unlock:r.unlock||null,founder:r.founder||0,top:r.top||'',ledger:r.ledger.slice(-6).reverse()};});o.sort((x,y)=>(y.avail+y.pending)-(x.avail+x.pending));return json({items:o,days:CFG.hold_days,max:CFG.credit_max_pct,fd:CFG.friend_discount_pct,cm:CFG.ref_commission_pct,need:CP.unlock_referrals||5});}
 if(a==='adjust'){const b=await req.json().catch(()=>({})),em=String(b.email||'').trim().toLowerCase(),amt=Math.round(Number(b.amt));let k=b.code?'ref/'+String(b.code).trim().toUpperCase():em?'ref/'+rcode(em):'';
  if(!k||!amt||Math.abs(amt)>100000)return json({error:'Type the customer email (or code) and an amount in rupees. Use a minus to take credit away.'},400);
  let r=await g(k,null);if(!r){if(!/^\S+@\S+\.\S+$/.test(em)||amt<0)return json({error:'No account found for that email yet, so there is nothing to deduct. You can add credit to it: the account is created for you.'},404);r={email:em,ledger:[],refs:[],buyer:false};}
  r.ledger.push({t:Date.now(),type:'adj',amt,note:String(b.note||'').trim().slice(0,80)});await s.setJSON(k,r);return json({ok:true,email:r.email});}
 if(a==='unlock'){const b=await req.json(),k='ref/'+String(b.code).toUpperCase(),r=await g(k,null);if(!r)return json({error:'Not found'},404);if(b.on)r.unlock={t:Date.now(),until:Date.now()+((rwp()||[0,{}])[1].reward_days||7)*864e5};else delete r.unlock;await s.setJSON(k,r);return json({ok:true});}
 if(a==='waitlist'){return json({items:(await all('wl/')).filter(x=>x[1]).map(x=>x[1])});}
 if(a==='notify'){const b=await req.json(),cat=String(b.cat||'');if(!b.subject||!b.body)return json({error:'Write a subject and a message.'},400);let sent=0,left=0;
  for(const [k,e] of await all('wl/')){if(!e||!e.cats||!e.cats[cat]||(e.notified||{})[cat])continue;if(sent>=80){left++;continue;}
   await mail(e.email,String(b.subject).slice(0,150),String(b.body).slice(0,3000)+'\n\n--\nSharpalign. You get this because you asked to be notified. Reply STOP to unsubscribe.');e.notified={...(e.notified||{}),[cat]:Date.now()};await s.setJSON(k,e);sent++;}
  return json({ok:true,sent,left});}
 if(a==='ranking'){const lst=await all('ref/'),rows=[];for(const [k,r] of lst){if(!r)continue;const n=(r.refs||[]).length;if(n||r.top||r.founder)rows.push({code:k.slice(4),email:r.email,n,t:n?Math.max(...r.refs.map(x=>x.t)):0,founder:r.founder||0,top:r.top||''});}
  rows.sort((x,y)=>y.n-x.n||x.t-y.t);return json({items:rows.slice(0,150),members:lst.length,rankEnd:CP.rank_end||0,finalized:await g('meta/finalized',null),min:(CP.perks||{}).min_referrals||3,on:!!(await settings()).ranking,foundersOn:!!(await settings()).founders});}
 if(a==='finalize'){if(!(await settings()).ranking)return json({error:'The ranking is closed. Switch it on in the Offers tab first.'},400);const pk=CP.perks||{},min=pk.min_referrals||3,lst=await all('ref/');
  const rows=lst.filter(x=>x[1]&&(x[1].refs||[]).length>=min).map(([k,r])=>({k,r,n:r.refs.length,t:Math.max(...r.refs.map(x=>x.t))})).sort((x,y)=>y.n-x.n||x.t-y.t).slice(0,pk.top_vip||100);
  let i=0;for(const {k,r} of rows){i++;r.top=i<=(pk.top_free||10)?'top10':'top100';r.rank=i;await s.setJSON(k,r);
   await mail(r.email,'You made the Sharpalign Top '+(i<=(pk.top_free||10)?'10':'100')+'!','Congratulations! You finished at rank #'+i+' in our referral ranking.\n\nYour perks: '+pk.discount_pct+'% off any PDF, early access to new launches'+(r.top==='top10'?', and free access to new launches':'')+'. Open your private page to see them: '+origin+'/credit/#'+rkey(k.slice(4))+'\n\nWe will contact you about any prize.\n\nSharpalign');}
  await s.setJSON('meta/finalized',{t:Date.now(),count:rows.length});return json({ok:true,count:rows.length});}
 if(a==='display'){const S=await settings(),now=Date.now(),pk=CP.perks||{};return json({settings:S,campaign:!!CP.enabled,phases:Object.entries(CP.phases||{}).map(([c,f])=>({cat:c,launch_price:f.launch_price||0,discount_pct:f.discount_pct||0,reward_price:f.reward_price||0,waitlist:!!f.waitlist_required,open:f.open||0,end:f.end||0,state:!CP.enabled?'off':!f.end||f.end<=f.open?'none':now<f.open?'soon':now<f.end?'live':'ended'})),friend:CFG.friend_discount_pct,commission:CFG.ref_commission_pct,founders_n:pk.founders||0,perk_pct:pk.discount_pct||0,top_free:pk.top_free||10,top_vip:pk.top_vip||100});}
 if(a==='displaysave'&&req.method==='POST'){const b=await req.json().catch(()=>({})),n=(x,lo,hi,d)=>{const v=parseInt(x);return Number.isFinite(v)?Math.max(lo,Math.min(hi,v)):d;};
  await s.setJSON('adm/display',{founders:b.founders===true,ranking:b.ranking===true,popup:b.popup!==false,popup_delay:n(b.popup_delay,0,60,4),popup_pages:['all','shop','home'].includes(b.popup_pages)?b.popup_pages:'all',popup_hours:n(b.popup_hours,0,168,8),popup_kicker:String(b.popup_kicker||'').trim().slice(0,40)||'Limited-time offer',banner:b.banner!==false});await mark();return json({ok:true});}
 if(a==='reviews'){return json({items:(await all('rv/')).filter(x=>x[1]).map(([k,r])=>({oid:k.slice(3),title:CAT[r.slug]?.title||r.slug,...r,status:r.status||'pending'}))});}
 if(a==='reviewset'){const b=await req.json(),k='rv/'+b.oid,r=await g(k,null);if(!r)return json({error:'Not found'},404);r.status=['approved','rejected'].includes(b.status)?b.status:'pending';await s.setJSON(k,r);await s.setJSON('adm/dirty',{v:true});await mark();return json({ok:true});}
 if(a==='reviewadd'&&req.method==='POST'){const b=await req.json().catch(()=>({})),sl=String(b.slug||''),cl=(x,n)=>String(x||'').trim().slice(0,n),today=new Date().toISOString().slice(0,10);
  if(!CAT[sl])return json({error:'Choose the product this review is for.'},400);
  if(b.real!==true)return json({error:'Please tick the box to confirm this is a real review from a real customer.'},400);
  const text=cl(b.text,600),name=cl(b.name,40);if(text.length<10||!name)return json({error:'Write the customer name and the review (at least 10 characters).'},400);
  const dt=/^\d{4}-\d{2}-\d{2}$/.test(String(b.date||''))&&b.date<=today?b.date:today;
  await s.setJSON('rv/a-'+randomBytes(6).toString('hex'),{slug:sl,name,rating:Math.max(1,Math.min(5,parseInt(b.rating)||5)),text,date:dt,status:'approved',verified:false,admin:true,source:cl(b.source,30)||'Direct message'});
  await s.setJSON('adm/dirty',{v:true});await mark();return json({ok:true});}
 if(a==='reviewdel'&&req.method==='POST'){const b=await req.json().catch(()=>({})),oid=String(b.oid||'');if(!/^[A-Za-z0-9_-]{1,80}$/.test(oid))return json({error:'Bad id'},400);await s.delete('rv/'+oid);await s.setJSON('adm/dirty',{v:true});await mark();return json({ok:true});}
 if(a==='products'){return json({items:Object.entries(CAT).map(([sl,p])=>({slug:sl,title:p.title,cat:p.cat,price:p.price,source:p.source,pdf:!!p.pdf,pdfmeta:p.pdfmeta||null,ext:(p.pdfmeta&&p.pdfmeta.ext)||'pdf',sample:!!p.sample,gallery:(p.gallery||[]).length,cover:!!p.cover,rec:p.rec||null}))});}
 if(a==='save'){const b=await req.json(),title=String(b.title||'').trim().slice(0,120),cat=String(b.cat),price=parseInt(b.price);
  const slug=String(b.slug||'')||title.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'').slice(0,80);
  if(!title||!CATS.includes(cat)||!(price>0)||!SLUG.test(slug))return json({error:'Please fill title, section and price.'},400);
  const ap=await g('adm/products',[]),old=ap.find(x=>x.slug===slug);
  if(!b.slug&&(old||Object.hasOwn(CAT,slug)))return json({error:'A product with this title already exists.'},400);
  const rec={slug,cat,title,price,pages:parseInt(b.pages)||0,emoji:String(b.emoji||'📘').slice(0,4),color:/^#[0-9a-f]{6}$/i.test(b.color)?b.color:'#3b82f6',prices:(()=>{const o={};for(const c of ['USD','EUR','GBP']){const v=Math.round(parseFloat((b.prices||{})[c])*100)/100;if(v>=0.5&&v<=100000)o[c]=v;}return o;})(),alt:String(b.alt||'').trim().slice(0,200),demo:/^https?:\/\/[^\s"<>]{3,280}$/i.test(String(b.demo||'').trim())?String(b.demo).trim():'',faq:String(b.faq||'').split('\n').map(l=>l.trim()).filter(Boolean).slice(0,12).map(l=>{const i=l.indexOf('|');return i>0?{q:l.slice(0,i).trim().slice(0,200),a:l.slice(i+1).trim().slice(0,800)}:null}).filter(x=>x&&x.q&&x.a),short:String(b.short||'').slice(0,160),desc:String(b.desc||'').slice(0,4000),added:old?.added||new Date().toISOString().slice(0,10)};
  await s.setJSON('adm/products',[...ap.filter(x=>x.slug!==slug),rec]);await mark();return json({slug});}
 if(a==='guides')return json({items:await g('adm/guides',[])});
 if(a==='guidesave'){const b=await req.json().catch(()=>({})),title=String(b.title||'').trim().slice(0,120),cat=String(b.cat||''),desc=String(b.desc||'').trim().slice(0,200),body=String(b.body||'').slice(0,20000).replace(/\r/g,'');
  const slug=String(b.slug||'')||title.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'').slice(0,80);
  if(!title||!CATS.includes(cat)||!SLUG.test(slug)||body.trim().length<50)return json({error:'Please fill the title, choose a section and write the article (at least a few sentences).'},400);
  const gl=await g('adm/guides',[]),old=gl.find(x=>x.slug===slug);if(!b.slug&&old)return json({error:'A guide with this title already exists.'},400);
  const rec={slug,cat,title,desc:desc||title,body,date:old?.date||new Date().toISOString().slice(0,10)};
  await s.setJSON('adm/guides',[...gl.filter(x=>x.slug!==slug),rec]);await s.setJSON('adm/dirty',{v:true});return json({slug});}
 if(a==='guidedel'){const sl=String((await req.json().catch(()=>({}))).slug||'');await s.setJSON('adm/guides',(await g('adm/guides',[])).filter(x=>x.slug!==sl));await s.setJSON('adm/dirty',{v:true});return json({ok:true});}
 if(a==='bundles'){const bl=await g('adm/bundles',[]);return json({items:bl.map(b=>({...b,count:Object.values(CAT).filter(p=>p.cat===b.cat&&p.pdf).length,live:bundleLive(b)}))});}
 if(a==='bundlesave'){const b=await req.json().catch(()=>({})),cat=String(b.cat||''),price=parseInt(b.price);
  if(!CATS.includes(cat)||!(price>0))return json({error:'Choose a section and a rupee price.'},400);
  const num=v=>{const x=Number(v);return x>0?Math.round(x):0},pr={};for(const c of ['USD','EUR','GBP']){const v=Math.round(parseFloat((b.prices||{})[c])*100)/100;if(v>=0.5&&v<=100000)pr[c]=v;}
  const bl=await g('adm/bundles',[]),id=String(b.id||'')||Math.random().toString(36).slice(2,10);
  const rec={id,cat,title:String(b.title||'').trim().slice(0,100)||('All '+cat+(cat==='websites'?' templates':' PDFs')),text:String(b.text||'').trim().slice(0,200),price,prices:pr,starts:num(b.starts),ends:num(b.ends),active:b.active!==false};
  await s.setJSON('adm/bundles',[...bl.filter(x=>x.id!==id),rec]);return json({ok:true,id});}
 if(a==='bundledel'){const id=String((await req.json().catch(()=>({}))).id||'');await s.setJSON('adm/bundles',(await g('adm/bundles',[])).filter(x=>x.id!==id));return json({ok:true});}
 if(a==='setprices'){const b=await req.json().catch(()=>({})),items=Array.isArray(b.items)?b.items.slice(0,300):[];let ap=await g('adm/products',[]),n=0;
  const pp=o=>{const r={};for(const c of ['USD','EUR','GBP']){const v=Math.round(parseFloat((o||{})[c])*100)/100;if(v>=0.5&&v<=100000)r[c]=v;}return r;};
  for(const it of items){const sl=String(it.slug||''),price=parseInt(it.price);if(!SLUG.test(sl)||!(price>0))continue;
   let rec=ap.find(x=>x.slug===sl);
   if(!rec){const c=CAT[sl];if(!c)continue;rec={slug:sl,cat:c.cat,title:c.title,price:c.price,pages:0,emoji:c.emoji||'📘',color:c.color||'#3b82f6',short:c.short||'',desc:'',added:c.added||new Date().toISOString().slice(0,10)};ap=[...ap,rec];}
   rec.price=price;rec.prices=pp(it.prices);n++;}
  await s.setJSON('adm/products',ap);await mark();return json({ok:true,updated:n});}
 if(a==='delete'){const sl=String((await req.json()).slug),ap=await g('adm/products',[]);await s.setJSON('adm/products',ap.filter(x=>x.slug!==sl));
  if(Object.hasOwn(P,sl)){const rm=await g('adm/removed',[]);if(!rm.includes(sl))await s.setJSON('adm/removed',[...rm,sl]);}await mark();return json({ok:true});}
 if(a==='chunk'){const sl=q('slug'),i=parseInt(q('i')),n=parseInt(q('n')),size=parseInt(q('size')),buf=await req.arrayBuffer();
  if(!SLUG.test(sl)||!(n>0&&n<=6)||!(i>=0&&i<n)||buf.byteLength>4.2e6)return json({error:'Bad upload (each file must be under about 18 MB)'},400);
  const ext=q('ext')==='zip'?'zip':'pdf';
  if(i===0){const hd=Buffer.from(buf.slice(0,5)),zipOk=ext==='zip'&&CAT[sl]&&CAT[sl].cat==='websites'&&hd[0]===0x50&&hd[1]===0x4B,pdfOk=ext==='pdf'&&hd.toString()==='%PDF-';if(!zipOk&&!pdfOk)return json({error:ext==='zip'?'ZIP files can only be used in the Websites section.':'That file is not a PDF'},400);}
  const kd=q('kind')==='sample'?'sample':'pdf',ix=kd==='sample'?'adm/samples':'adm/pdfs';
  await s.set(`${kd}/${sl}/${i}`,buf);
  if(i===n-1){const pd=await g(ix,{});pd[sl]={parts:n,size,t:Date.now(),ext};await s.setJSON(ix,pd);await mark();}
  return json({ok:true});}
 if(a==='sample'){const sl=q('slug');if(!SLUG.test(sl))return json({error:'bad'},400);return servePdf(sl,s,async()=>{},true,'sample');}
 if(a==='img'){const sl=q('slug'),buf=await req.arrayBuffer(),b=Buffer.from(buf);
  if(!SLUG.test(sl)||!CAT[sl]||buf.byteLength>9e5||b[0]!==0xFF||b[1]!==0xD8)return json({error:'Each picture must be a JPEG under 900 KB'},400);
  const gl=await g('adm/gallery',{}),list=gl[sl]||[];if(list.length>=12)return json({error:'At most 12 pictures per product. Clear them first.'},400);
  const id=(list.length?Math.max(...list):0)+1;await s.set(`img/${sl}/${id}`,buf);gl[sl]=[...list,id];await s.setJSON('adm/gallery',gl);await mark();return json({ok:true,n:id});}
 if(a==='imgclear'){const sl=String((await req.json().catch(()=>({}))).slug||''),gl=await g('adm/gallery',{});delete gl[sl];await s.setJSON('adm/gallery',gl);await mark();return json({ok:true});}
 if(a==='cover'){const sl=q('slug'),buf=await req.arrayBuffer(),b=Buffer.from(buf);
  if(!SLUG.test(sl)||buf.byteLength>9e5||b[0]!==0xFF||b[1]!==0xD8)return json({error:'Cover must be a JPEG under 900 KB'},400);
  await s.set('cover/'+sl,buf);const cv=await g('adm/covers',{});cv[sl]=1;await s.setJSON('adm/covers',cv);await mark();return json({ok:true});}
 if(a==='undirty'){await s.setJSON('adm/dirty',{v:false});return json({ok:true});}
 if(a==='publish'){const h=env('BUILD_HOOK_URL');if(!h)return json({error:'BUILD_HOOK_URL is not set. In Netlify, open Deploys and press Trigger deploy instead.'},400);
  if(!/^https:\/\/api\.netlify\.com\/build_hooks\/[A-Za-z0-9]+/.test(h))return json({error:'BUILD_HOOK_URL does not look like a Netlify build hook. It must start with https://api.netlify.com/build_hooks/ . In Netlify open Site configuration > Build & deploy > Build hooks, add a new hook, paste its full link into BUILD_HOOK_URL, then deploy again.'},400);
  const r=await fetch(h+(h.includes('?')?'&':'?')+'trigger_title='+encodeURIComponent('Published from admin'),{method:'POST',headers:{'content-type':'application/json'},body:'{}'}).catch(()=>null);if(!r)return json({error:'Could not reach Netlify. Try again in a minute.'},502);if(!r.ok)return json({error:'Netlify answered '+r.status+'. The build hook link is old, deleted or from another site. In Netlify create a NEW build hook, paste its full link into BUILD_HOOK_URL, then deploy again. Until then, press Trigger deploy in Netlify.'},502);await s.setJSON('adm/dirty',{v:false});return json({ok:true});}
 return json({error:'unknown'},404);
};
