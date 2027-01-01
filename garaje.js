// Datos del garaje. Sin conexión configurada se guarda en este móvil; con ella, en la base de datos compartida (supabase.sql).
// La clave «publishable» es pública a propósito: quien manda son los permisos de la base de datos. Aquí nunca va una clave secreta.
(()=>{
const SB="https://aphccgragrioganeuvvy.supabase.co",KEY="sb_publishable_olrtBCEQXYPBbe_E7zuwng_-5NgdB7P";
const lee=(k,x)=>{try{return JSON.parse(localStorage.getItem(k))??x}catch{return x}},pon=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v));return true}catch{return false}};
const con=!!(SB&&KEY);let ses=con?lee("garaje-sesion",null):null;
const falla=(code,message)=>Object.assign(new Error(message||code),{code});
const mezcla=(a,d)=>{const r={...a,...d};for(const k of["fans","chk"])if(d[k])r[k]={...a[k],...d[k]};return r};
// En este móvil
const L=()=>lee("garaje-local",{}),guarda=o=>{if(!pon("garaje-local",o))throw falla("lleno")};
const local={lee:async()=>Object.entries(L()).map(([p,datos])=>{const i=p.indexOf("/");return{col:p.slice(0,i),id:p.slice(i+1),datos}}),pon:async(c,i,d)=>{const o=L();o[c+"/"+i]=d;guarda(o)},cambia:async(c,i,d)=>{const o=L(),p=c+"/"+i;if(!o[p])throw falla("falta");o[p]=mezcla(o[p],d);guarda(o)},borra:async(c,i)=>{const o=L();delete o[c+"/"+i];guarda(o)}};
// En la base de datos
const auth=async(ruta,b)=>{let r,j;try{r=await fetch(SB+"/auth/v1/"+ruta,{method:"POST",headers:{apikey:KEY,"Content-Type":"application/json"},body:JSON.stringify(b)});j=await r.json()}catch{throw falla("red")}if(r.ok&&!j.access_token)throw falla("confirma");if(!r.ok)throw falla(/not_authorized|rate_limit/.test(j.error_code)?"correo":/exist|registered/.test(j.error_code+j.msg)?"existe":/weak/.test(j.error_code)?"debil":/signup_disabled/.test(j.error_code)?"cerrado":/Database error|invitacion/.test(j.msg)?"invitacion":r.ok||r.status<500&&r.status!==429?"clave":"red",j.msg);ses={a:j.access_token,r:j.refresh_token,id:j.user.id,x:Date.now()+j.expires_in*1000};pon("garaje-sesion",ses);return ses};
const b64=b=>btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"");
const token=(tipo,b)=>auth("token?grant_type="+tipo,b);
let ren;const renueva=()=>ren||(ren=(async()=>{const o=lee("garaje-sesion",null);if(o&&o.r!==ses.r&&o.x>Date.now()+6e4){ses=o;return}try{await token("refresh_token",{refresh_token:ses.r})}catch(e){if(e.code==="clave"){ses=null;pon("garaje-sesion",null);throw falla("sesion")}throw e}})().finally(()=>ren=null));
const pide=async(ruta,o={},otra)=>{if(!ses)throw falla("sesion");if(ses.x<Date.now()+3e4)await renueva();let r;try{r=await fetch(SB+ruta,{...o,headers:{apikey:KEY,Authorization:"Bearer "+ses.a,...o.headers}})}catch{throw falla("red")}if(r.status===401&&!otra){await renueva();return pide(ruta,o,1)}if(!r.ok){const m=await r.text();throw falla(r.status===403||/row-level|42501/.test(m)?"permiso":r.status===413?"grande":"red",m)}return r};
const js=(m,b,h={})=>({method:m,headers:{"Content-Type":"application/json",...h},body:JSON.stringify(b)});
const nube={
 lee:async()=>{const t=[];for(;;){const l=await(await pide(`/rest/v1/garaje?select=col,id,datos&order=col,id&limit=1000&offset=${t.length}`)).json();t.push(...l);if(l.length<1000)return t}},
 pon:(col,id,datos)=>pide("/rest/v1/garaje",js("POST",{col,id,datos},{Prefer:"resolution=merge-duplicates,return=minimal"})),
 cambia:async(c,i,d)=>{if(await(await pide("/rest/v1/rpc/garaje_cambia",js("POST",{c,i,d}))).json()!==true)throw falla("falta")},
 borra:(c,i)=>pide(`/rest/v1/garaje?col=eq.${encodeURIComponent(c)}&id=eq.${encodeURIComponent(i)}`,{method:"DELETE"})};
const B=()=>con?nube:local,yo=()=>con?ses?.id||"":"local";
const idde=u=>{let a=0xdeadbeef,b=0x41c6ce57;for(const c of u){const k=c.codePointAt(0);a=Math.imul(a^k,2654435761);b=Math.imul(b^k,1597334677)}a=Math.imul(a^a>>>16,2246822507)^Math.imul(b^b>>>13,3266489909);b=Math.imul(b^b>>>16,2246822507)^Math.imul(a^a>>>13,3266489909);return"c"+(4294967296*(2097151&b)+(a>>>0)).toString(36)};
const mete=async(c,si=true)=>{const id=idde(c.u),f={fans:{[yo()]:si}};try{await B().cambia("coches",id,f)}catch(e){if(e.code!=="falta")throw e;if(si)await B().pon("coches",id,{...c,...f,fase:0,ts:Date.now(),por:yo()})}return id};
// Estrellas pendientes: si no hay sesión o conexión, esperan aquí y suben al entrar
let sub;const sube=()=>sub||(sub=(async()=>{if(!yo())return false;for(;;){const q=lee("garaje-cola",[]);if(!q.length)return true;await mete(q[0].c,q[0].si);const r=lee("garaje-cola",[]);pon("garaje-cola",r.filter(x=>!(x.c.u===q[0].c.u&&x.t===q[0].t)))}})().finally(()=>sub=null));
window.Garaje={conectado:con,yo,idde,mete,lee:()=>B().lee(),pon:(c,i,d)=>B().pon(c,i,d),cambia:(c,i,d)=>B().cambia(c,i,d),borra:(c,i)=>B().borra(c,i),
 entra:(email,password)=>token("password",{email,password}),crea:(email,password,invitacion)=>auth("signup",{email,password,data:{invitacion}}),
 socio:async()=>!con||await(await pide("/rest/v1/rpc/es_socio",js("POST",{}))).json()===true,acepta:async c=>(await pide("/rest/v1/rpc/garaje_acepta",js("POST",{c}))).json(),
 // Google y Apple: los botones salen solos cuando están activados en Supabase
 otros:async()=>{if(!con)return[];try{const j=await(await fetch(SB+"/auth/v1/settings",{headers:{apikey:KEY}})).json();return["google","apple"].filter(k=>j.external?.[k])}catch{return[]}},
 con:async prov=>{const v=b64(crypto.getRandomValues(new Uint8Array(48)));pon("garaje-pkce",v);location.href=`${SB}/auth/v1/authorize?provider=${prov}&redirect_to=${encodeURIComponent(location.origin+location.pathname)}&code_challenge=${b64(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(v)))}&code_challenge_method=s256`},
 vuelta:async()=>{const p=new URLSearchParams(location.search),c=p.get("code"),e=p.get("error");if(!c&&!e)return;history.replaceState(null,"",location.pathname);const v=lee("garaje-pkce",null);pon("garaje-pkce",null);if(e||!v)throw falla("vuelta");await auth("token?grant_type=pkce",{auth_code:c,code_verifier:v})},
 invita:async()=>(await pide("/rest/v1/rpc/garaje_invita",js("POST",{}))).json(),sale:()=>{ses=null;pon("garaje-sesion",null)},
 estrella:(c,si)=>{pon("garaje-cola",[...lee("garaje-cola",[]).filter(x=>x.c.u!==c.u),{c,si,t:Date.now()}]);return sube()},sube,
 // Lo apuntado en el móvil antes de conectar pasa a la base de datos sin pisar lo que ya haya
 muda:async()=>{if(!con||!ses)return;const o=L(),k=Object.keys(o);if(!k.length)return;const hay=new Set((await nube.lee()).map(x=>x.col+"/"+x.id));for(const p of k){const i=p.indexOf("/"),c=p.slice(0,i),id=p.slice(i+1)==="local"?ses.id:p.slice(i+1),d=JSON.parse(JSON.stringify(o[p]).replaceAll('"local"',JSON.stringify(ses.id)));if(!hay.has(c+"/"+id))await nube.pon(c,id,d);else if(c==="coches"&&d.fans)await nube.cambia(c,id,{fans:d.fans});const r=L();delete r[p];guarda(r)}},
 archivo:async b=>{const n=crypto.randomUUID();await pide("/storage/v1/object/garaje/"+n,{method:"POST",headers:{"Content-Type":b.type||"application/octet-stream"},body:b});return{id:n,t:b.type}},
 firma:async ids=>{const l=await(await pide("/storage/v1/object/sign/garaje",js("POST",{expiresIn:43200,paths:ids}))).json();return Object.fromEntries(l.filter(x=>x.signedURL).map(x=>[x.path,SB+"/storage/v1"+x.signedURL]))},
 quita:ids=>pide("/storage/v1/object/garaje",js("DELETE",{prefixes:ids}))};
})();
// Fotos verticales: se ven enteras y centradas, con la misma foto desenfocada detrás, para que el recorte no se coma el coche
(()=>{
const e=document.createElement("style");e.textContent=`.vert{position:relative;display:block;overflow:hidden;background:#0c0c0c;width:100%;align-self:stretch}.car .vert img{display:block;position:relative;object-fit:contain;background:none;border-radius:0}.car .vert img.fon{position:absolute;inset:0;width:100%;height:100%;min-height:0;aspect-ratio:auto;object-fit:cover;filter:blur(18px) brightness(.55);transform:scale(1.15)}body:not(.lis) .car a>.vert img:not(.fon){aspect-ratio:1.15}.foto .vert{position:absolute;inset:0}.foto .vert img:not(.fon){position:absolute}#port.entera{object-fit:contain;background:#0c0c0c}`;document.head.append(e);
document.addEventListener("load",v=>{const i=v.target;if(!(i instanceof HTMLImageElement))return;const alta=i.naturalHeight>i.naturalWidth*1.05;if(i.id==="port"){i.classList.toggle("entera",alta);return}
 if(!alta||!i.closest(".car")||i.parentNode.classList.contains("vert")||i.classList.contains("fon"))return;const s=document.createElement("span"),f=i.cloneNode();f.className="fon";f.alt="";f.removeAttribute("onerror");f.setAttribute("aria-hidden","true");s.className="vert";i.replaceWith(s);s.append(f,i)},true);
})();
