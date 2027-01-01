// Crea web/c/<id>.html: una página por coche con la miniatura que enseña WhatsApp al compartir.
// Las cuentas no se repiten aquí: se ejecuta el mismo código de la web y se leen sus resultados.
import fs from "node:fs";import vm from "node:vm";
const W=new URL("./web/",import.meta.url),URLW="https://alvarogmendez99.github.io/heat-hills-finds/";
const nada=new Proxy(function(){},{get:(_,k)=>k===Symbol.toPrimitive?()=>"":k===Symbol.iterator?function*(){}:k==="then"?undefined:nada,apply:()=>nada,construct:()=>nada,set:()=>true,has:()=>true});
const esc=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c])),mil=n=>String(Math.round(Math.abs(n))).replace(/\B(?=(\d{3})+$)/g,".");
const coches=(f,marca)=>{const h=fs.readFileSync(new URL(f,W),"utf8"),s=[...h.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]).sort((a,b)=>b.length-a.length)[0];
 if(s.split(marca).length!==2)throw Error(f+": no encuentro el final");
 const g={document:nada,localStorage:{getItem:()=>null,setItem(){}},location:{search:"",hash:"",href:URLW},navigator:nada,addEventListener(){},scrollTo(){},matchMedia:()=>nada,URLSearchParams,URL,console,setTimeout(){},fetch:()=>nada,alGaraje(){},misEstrellas(){},Garaje:nada};g.window=g;g.globalThis=g;
 vm.runInNewContext(s.replace(marca,()=>"window.SALE=COCHES.map(c=>({id:cid(c.u),n:c.n,a:c.a,k:c.k,mi:c.mi,p:c.p,o:c.o,c:c.c,l:c.l,i:c.i,of:c.of,t:c.t,V:(c.eu||c).V}));"+marca),g,{timeout:60000});return g.SALE};
const foto=u=>!u?"":u.replace(/(listing-images\/.*\.jpg)\/\d+x\d+\.webp$/,"$1/800x600.jpg");
const pag=(c,uk)=>{const t=c.n+(c.a?" "+c.a:"")+(c.p?uk?`, £${mil(c.p)}`:`, ${mil(c.p)} €`:""),V=c.V,d=[];
 d.push([uk?c.mi&&mil(c.mi)+" millas":c.k&&mil(c.k)+" km",[c.l,uk?"Reino Unido":c.c].filter(Boolean).join(", ")].filter(Boolean).join(" · "));
 if(/sospechos/i.test(c.t||""))d.push("Ojo: precio sospechoso, puede ser una estafa");
 if(V){if(V.r>=.5)d.push(`Beneficio estimado: ${mil(V.m)} € (+${Math.round(V.r)} %)`);else if(c.of&&!uk)d.push(`Ofreciendo ${mil(c.of)} € ganas un 5 %`);else if(V.r<-.5)d.push(`A ese precio pierdes ${mil(V.m)} €`);d.push(`Todo incluido en España: ${mil(V.inv)} €`)}
 const im=foto(c.i)||URLW+"portada.png",ir=`../${uk?"uk":"index"}.html?c=${c.id}`,des=d.filter(Boolean).join(". ")+".";
 return`<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>${esc(t)} | Heat Hills Club</title><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><meta name="description" content="${esc(des)}"><meta property="og:type" content="website"><meta property="og:site_name" content="Heat Hills Club | Finds"><meta property="og:title" content="${esc(t)}"><meta property="og:description" content="${esc(des)}"><meta property="og:url" content="${URLW}c/${c.id}.html"><meta property="og:image" content="${esc(im)}"><meta property="og:image:alt" content="Foto del anuncio"><meta name="twitter:card" content="summary_large_image"><style>body{background:#0c0c0c;color:#fff;font:17px system-ui;padding:40px 20px}a{color:#f4ee00}</style></head><body><p>${esc(t)}</p><p>${esc(des)}</p><p><a href="${ir}">Ver el análisis</a></p><script>location.replace(${JSON.stringify(ir)})</script></body></html>`};
fs.rmSync(new URL("c/",W),{recursive:true,force:true});fs.mkdirSync(new URL("c/",W));let n=0;
for(const[f,m,uk]of[["index.html","pone();pinta();misEstrellas",0],["uk.html","pinta();misEstrellas",1]])for(const c of coches(f,m)){fs.writeFileSync(new URL(`c/${c.id}.html`,W),pag(c,uk));n++}
// Un coche que ya no está: la web lo explica en vez de dar error
fs.writeFileSync(new URL("404.html",W),`<!DOCTYPE html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Heat Hills Club | Finds</title><body style="background:#0c0c0c;color:#fff;font:17px system-ui;padding:40px 20px"><p>Esta página ya no existe.</p><p><a style="color:#f4ee00" href="/heat-hills-finds/">Ver los coches</a></p><script>const m=location.pathname.match(/\\/c\\/(c\\w+)\\.html$/);if(m)location.replace("/heat-hills-finds/index.html?c="+m[1])</script>`);
console.log(`${n} fichas para compartir`);
