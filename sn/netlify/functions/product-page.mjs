import {catalog,reviewsFor} from './_lib.mjs';
import SH from './_shell.mjs';
// Page for a product that was added in the admin page after the last site build (same design as the built pages).
const E=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const INR=n=>'₹'+Number(n).toLocaleString('en-IN');
const stars=n=>'★'.repeat(Math.round(n))+'☆'.repeat(5-Math.round(n));
const ldjs=j=>'<script type="application/ld+json">'+JSON.stringify(j).replace(/</g,'\\u003c')+'</script>';
const head=(title,desc,theme,path,ld,img,noindex)=>{const u=SH.site+'/'+path.replace(/^\//,'');
 return '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'+SH.verify+SH.fav+'<title>'+E(title)+'</title><meta name="description" content="'+E(desc)+'"><link rel="canonical" href="'+E(u)+'">'+(noindex?'<meta name="robots" content="noindex">':'')
 +'<meta property="og:title" content="'+E(title)+'"><meta property="og:description" content="'+E(desc)+'"><meta property="og:type" content="website"><meta property="og:url" content="'+E(u)+'"><meta property="og:site_name" content="Sharpalign">'
 +'<meta property="og:image" content="'+E(img||SH.site+'/assets/og-default.png')+'"><meta name="twitter:card" content="summary_large_image"><meta name="robots" content="index,follow,max-image-preview:large">'
 +'<link rel="stylesheet" href="'+SH.fonts+'"><link rel="stylesheet" href="/assets/style.css"><script src="/assets/site.js" defer></script>'+SH.campjs+ld.map(ldjs).join('')+'</head><body class="t-'+theme+'"><div class="top"><a class="logo" href="/">Sharpalign</a><nav aria-label="Main">'+SH.nav+'</nav></div>';};
const cover=(slug,p)=>p.cover?['/api/cover?slug='+slug,true]:p.img?['/covers/'+p.img,true]:['',false];
const altOf=p=>(p.alt||(p.rec&&p.rec.alt))||('Cover of '+p.title);
const descHtml=t=>{const lines=String(t||'').split('\n').map(l=>l.trim()).filter(Boolean),out=[];let buf=[];
 const flush=()=>{if(buf.length){out.push('<ul class="cols">'+buf.map(x=>'<li>'+E(x)+'</li>').join('')+'</ul>');buf=[];}};
 for(const l of lines){if(l.length<=48&&!/[.!?]$/.test(l))buf.push(l);else{flush();out.push('<p>'+E(l)+'</p>');}}flush();
 const long=lines.length>8||String(t||'').length>700;
 return '<div class="desc'+(long?' clamp':'')+'" id="desc">'+out.join('')+'</div>'+(long?'<button class="more" data-more="desc" type="button">Read more</button>':'');};
const cvparts=(slug,p)=>{const [src,has]=cover(slug,p);return has?[' img','<img src="'+E(src)+'" alt="'+E(altOf(p))+'" loading="lazy" width="600" height="800">']:['',E(p.emoji||'📘')+'<small>'+E(p.title)+'</small>'];};
const card=(slug,p)=>{const [cls,inner]=cvparts(slug,p),h=`/${p.cat}/${slug}/`;
 return `<article class="card" data-slug="${E(slug)}"><a class="cv${cls}" href="${h}" style="background:${E(p.color||'#3b82f6')}"${cls?'':' aria-hidden="true"'} tabindex="-1">${inner}</a><h3><a href="${h}">${E(p.title)}</a></h3><p>${E(p.short||'')}</p><div class="row"><span class="pr" data-cat="${p.cat}" data-price="${p.price}">${INR(p.price)}</span><a class="buy" href="${h}">${p.pdf?(p.cat==='websites'?'View template':'View PDF'):'Coming soon'}</a></div></article>`;};
const RVF=slug=>`<h3>Write a review</h3><form id="rvf" data-slug="${E(slug)}"><label for="rvr">Your rating</label><select id="rvr"><option value="5">★★★★★ 5 – Loved it</option><option value="4">★★★★☆ 4</option><option value="3">★★★☆☆ 3</option><option value="2">★★☆☆☆ 2</option><option value="1">★☆☆☆☆ 1</option></select><label for="rvn">Your name</label><input id="rvn" maxlength="40" autocomplete="name"><label for="rvt">Your review</label><textarea id="rvt" rows="4" maxlength="600" required></textarea><input id="rvw" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px"><button class="cta" type="submit">Submit review</button><p id="rvm" class="note" role="status">Reviews are checked before they appear. Readers who bought this PDF here get a “Verified buyer” label.</p></form>`;
const page=(html,status=200)=>new Response(html,{status,headers:{'content-type':'text/html; charset=utf-8','cache-control':'public, max-age=0, must-revalidate','netlify-cdn-cache-control':'public, max-age=60, stale-while-revalidate=300'}});
// Netlify routes these addresses straight to this function. preferStatic keeps every already-built page working as before.
export const config={preferStatic:true,path:['/kids/:slug','/kids/:slug/','/cooking/:slug','/cooking/:slug/','/journals/:slug','/journals/:slug/','/novels/:slug','/novels/:slug/','/trading/:slug','/trading/:slug/','/websites/:slug','/websites/:slug/']};
export default async (req,context)=>{
 const u=new URL(req.url),m=u.pathname.match(/^\/(kids|cooking|journals|novels|trading|websites)\/([a-z0-9-]+)\/?$/);
 // Netlify passes the ORIGINAL address to the function, so read the section and product from the path (the query is only a fallback).
 const cat=m?m[1]:(u.searchParams.get('cat')||''),slug=m?m[2]:((context&&context.params&&context.params.slug)||u.searchParams.get('slug')||'');
 const c=await catalog(),p=Object.hasOwn(c,slug)?c[slug]:null;
 if(p&&p.cat===cat&&!p.rec&&SH.cats[cat]){ // a built product: hand back its built page (safety net if Netlify ever routes it here)
  try{const r=await fetch(new URL('/'+cat+'/'+slug+'/index.html',req.url));if(r.ok)return page(await r.text());}catch(e){}
 }
 if(!p||p.cat!==cat||!p.rec||!SH.cats[cat])return page(head('Page not found','Page not found','home','',[],'',true)+'<main class="w"><div class="panel"><h1>Page not found</h1><p><a href="/">Back to the shop</a></p></div></main>'+SH.foot,404);
 const r=p.rec,ci=SH.cats[cat],rv=await reviewsFor(slug),av=rv.length?rv.reduce((a,x)=>a+x.rating,0)/rv.length:0,path=`${cat}/${slug}/`,img=p.cover?SH.site+'/api/cover?slug='+slug:(p.img?SH.site+'/covers/'+p.img:'');
 const pj={'@context':'https://schema.org','@type':'Product',name:r.title,description:r.short||r.title,brand:{'@type':'Brand',name:ci.name},offers:{'@type':'Offer',price:r.price,priceCurrency:'INR',availability:p.pdf?'https://schema.org/InStock':'https://schema.org/OutOfStock',url:SH.site+'/'+path}};
 if(img)pj.image={'@type':'ImageObject',url:img,caption:altOf(p),description:altOf(p),name:r.title};
 if((p.gallery||[]).length)pj.image=[...(pj.image?[pj.image]:[]),...p.gallery.map((n,i)=>({'@type':'ImageObject',url:SH.site+'/api/img?slug='+slug+'&n='+n,caption:r.title+': inside page '+(i+1),name:r.title}))];
 const gids=p.gallery||[],galH=`<section class="panel" id="inside"${gids.length?'':' hidden'}><h2>Look inside</h2><div class="gal" id="gal">${gids.map((n,i)=>`<img src="/api/img?slug=${E(slug)}&amp;n=${n}" alt="${E(r.title+': inside page '+(i+1))}" loading="lazy" width="600" height="800">`).join('')}</div></section>`;
 const faqs=[...(r.faq||[]).filter(x=>x&&x.q&&x.a).map(x=>[x.q,x.a]),...((SH.faqd&&(SH.faqd[cat]||SH.faqd.default))||[])];
 const fq={'@context':'https://schema.org','@type':'FAQPage',mainEntity:faqs.map(([q,a])=>({'@type':'Question',name:q,acceptedAnswer:{'@type':'Answer',text:a}}))};
 const faqH='<section class="panel" id="faq"><h2>Questions</h2>'+faqs.map(([q,a])=>'<details><summary>'+E(q)+'</summary><p>'+E(a)+'</p></details>').join('')+'</section>';
 if(rv.length){pj.aggregateRating={'@type':'AggregateRating',ratingValue:Math.round(av*10)/10,reviewCount:rv.length};pj.review=rv.map(x=>({'@type':'Review',author:{'@type':'Person',name:x.name},reviewRating:{'@type':'Rating',ratingValue:x.rating},reviewBody:x.text}));}
 const bc={'@context':'https://schema.org','@type':'BreadcrumbList',itemListElement:[{'@type':'ListItem',position:1,name:'Home',item:SH.site+'/'},{'@type':'ListItem',position:2,name:ci.short,item:SH.site+'/'+cat+'/'},{'@type':'ListItem',position:3,name:r.title}]};
 const [cls,inner]=cvparts(slug,p),vf=av.toFixed(1);
 const rate=rv.length?`<p class="rate"><span class="stars" aria-label="${vf} out of 5">${stars(av)}</span> ${vf} (${rv.length} review${rv.length>1?'s':''}) · <a href="#reviews">Write a review</a></p>`:'<p class="rate note">No reviews yet. <a href="#reviews">Be the first to review</a></p>';
 const buy=`<div id="buybox" hidden><label for="buyer">Your email (we send the download link here)</label><input id="buyer" type="email" autocomplete="email" placeholder="you@example.com"><button class="cta" data-buy="${E(slug)}">Buy now · ${INR(r.price)}</button><p id="msg" class="note" role="status"></p><p class="note">Secure payment by Razorpay: UPI, cards, net banking and wallets. After paying you return to our site and your download opens right away.</p><script src="https://checkout.razorpay.com/v1/checkout.js"></script></div>`;
 const revs=rv.map(x=>`<div class="rev"><span class="stars">${stars(x.rating)}</span> <b>${E(x.name)}</b>${x.verified?' <small>Verified buyer</small>':''}<p>${E(x.text)}</p></div>`).join('')||'<p>No reviews yet.</p>';
 const rel=Object.entries(c).filter(([k,x])=>x.cat===cat&&k!==slug).slice(0,3);
 const body=`<main class="w"><p class="crumbs"><a href="/">Home</a> / <a href="/${cat}/">${E(ci.short)}</a> / ${E(r.title)}</p><div class="prod"><div class="cv big${cls}" style="background:${E(r.color||'#3b82f6')}"${cls?'':` role="img" aria-label="${E(altOf(p))}"`}>${inner}</div><div class="panel"><h1>${E(r.title)}</h1>${rate}<p class="pr big" id="price">${INR(r.price)}</p><div id="offers"></div><div id="soon"></div><p>${E(r.short||'')}</p><p><a id="sample" class="cta ghost" href="/api/sample?slug=${E(slug)}" target="_blank" rel="noopener"${p.sample?'':' hidden'}>&#128196; ${cat==='websites'?'Free sample download':'Free sample PDF'}</a></p>${r.demo?`<p><a class="cta ghost" href="${E(r.demo)}" target="_blank" rel="noopener nofollow">&#128269; Live demo</a></p>`:''}${buy}<div id="bundle" hidden></div></div></div>`
  +`<section class="panel"><h2>${cat==='websites'?'About this template':'About this PDF'}</h2>${descHtml(r.desc)}<ul>${cat==='websites'?((parseInt(r.pages)?'<li>'+parseInt(r.pages)+' pages included</li>':'')+'<li>ZIP file with HTML, CSS and JavaScript</li><li>Edit it and upload it to any hosting</li><li>Use it for your own or your clients\' websites (<a href="/page/license/">licence</a>)</li><li>Download link sent by email after payment</li>'):'<li>'+(parseInt(r.pages)||0)+' pages, PDF format</li><li>Opens on phone, tablet and computer</li><li>Link sent by email after payment</li>'}</ul></section>${cat==='trading'?SH.disc:''}${galH}${faqH}<section class="panel" id="reviews"><h2>Reviews</h2><div id="revlist" data-slug="${E(slug)}">${revs}</div>${RVF(slug)}</section>`
  +(rel.length?`<h2 class="tag">More from ${E(ci.name)}</h2><div class="grid">${rel.map(([k,x])=>card(k,x)).join('')}</div>`:'')+'</main>';
 return page(head(r.title+(cat==='websites'?' (Website template) | ':' (PDF) | ')+ci.name,r.short||r.title,cat,path,[pj,bc,fq],img)+body+SH.foot);
};
