// Conta os cliques em "Ver na loja" (por loja e por origem) no Worker da Cloudflare.
// Origem = utm_source/utm_medium/utm_campaign do link que trouxe a pessoa (ex.: post do Instagram).
// Não guarda nada pessoal: só loja, origem, página e a data.
(function(){
  var API="https://vydescontos-busca.djehbarbosa.workers.dev";
  var K="vy_origem", o={};
  try{
    var p=new URLSearchParams(location.search);
    if(p.get("utm_source")){o={s:p.get("utm_source"),m:p.get("utm_medium")||"",c:p.get("utm_campaign")||""};sessionStorage.setItem(K,JSON.stringify(o))}
    else o=JSON.parse(sessionStorage.getItem(K)||"{}");
  }catch(e){}
  if(!o.s){o={s:document.referrer&&!/vydescontos\.com\.br/.test(document.referrer)?(document.referrer.match(/^https?:\/\/(?:www\.|l\.|lm\.)?([^\/]+)/)||[])[1]||"direto":"direto",m:"",c:""}}
  function loja(h){h=h||"";
    if(/shopee/.test(h))return"Shopee";if(/meli\.la|mercadoli[bv]re/.test(h))return"Mercado Livre";
    if(/magazinevoce|magazineluiza|magalu/.test(h))return"Magalu";if(/amazon|amzn/.test(h))return"Amazon";
    if(/lmdee|lomadee/.test(h))return"Lomadee";return"outra"}
  document.addEventListener("click",function(ev){
    var a=ev.target.closest&&ev.target.closest("a[href]");if(!a)return;
    var u;try{u=new URL(a.href)}catch(e){return}
    if(u.hostname===location.hostname||/^(www\.)?(instagram|t\.me|wa\.me|whatsapp)/.test(u.hostname))return;
    var d=JSON.stringify({l:/^\/ir\/shopee/.test(u.pathname)?"Shopee":loja(u.hostname),s:o.s,m:o.m,c:o.c,p:location.pathname});
    try{navigator.sendBeacon?navigator.sendBeacon(API+"/clique",d):fetch(API+"/clique",{method:"POST",body:d,keepalive:true,mode:"no-cors"})}catch(e){}
  },true);
})();
