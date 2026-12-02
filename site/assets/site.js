// Site helpers. Contact details are written into the HTML pages; config.js overrides them in the browser if changed.
(function(){var C=window.LCM_CONFIG||{};
var esc=function(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})};
var safe=function(u){try{return u&&new URL(u).protocol==='https:'?u:null}catch(e){return null}};
var tag=function(t){return '<span class="t">['+t+']</span>'};
var rawp=String(C.phone||''),dg=rawp.replace(/\D/g,''),ph=dg.length===10?'+1'+dg:(dg.length===11&&dg.charAt(0)==='1'?'+'+dg:rawp.replace(/[^\d+]/g,''));
var L=window.LCM={C:C,esc:esc,safe:safe,tag:tag,
 db:function(){if(!C.supabaseUrl||!C.supabaseAnonKey||!window.supabase)return null;return window.supabase.createClient(C.supabaseUrl,C.supabaseAnonKey)},
 classes:function(all){if(all)return L._cl(true);return L._pub||(L._pub=L._cl(false))},
 _cl:async function(all){var d=L.db();if(!d)return[];var q=d.from('classes').select('*').order('date');if(!all)q=q.eq('published',true);var r=await q;return r.data||[]},
 day:function(d){return new Date(d+'T00:00:00').toLocaleDateString('en-US',{weekday:'short',month:'short',day:'numeric',year:'numeric'})},
 time:function(t){var p=String(t).split(':'),h=+p[0];return(h%12||12)+':'+p[1]+(h<12?' AM':' PM')},
 img:function(u){u=String(u||'');if(/^assets\/[\w\-\/.]+\.(webp|jpe?g|png|gif)$/i.test(u)&&u.indexOf('..')<0)return u;return safe(u)},
 imgs:function(c){var a=Array.isArray(c&&c.image_urls)?c.image_urls:[];return a.map(function(s){s=String(s||'');var i=s.indexOf('|'),u=(i<0?s:s.slice(0,i)).trim();return{u:L.img(u),raw:u,cap:i<0?'':s.slice(i+1).trim()}}).filter(function(x){return x.u})},
 IC:{tag:'<path d="M3 12V4h8l9 9-8 8z"/><circle cx="7.5" cy="8.5" r="1.2"/>',kid:'<circle cx="12" cy="8" r="3.2"/><path d="M5.5 20c.6-3.8 3.2-5.6 6.5-5.6s5.9 1.8 6.5 5.6"/>',dollar:'<circle cx="12" cy="12" r="9"/><path d="M14.8 9.2c-.5-1-1.6-1.5-2.8-1.5-1.5 0-2.6.8-2.6 2 0 3 5.6 1.4 5.6 4.4 0 1.2-1.2 2.1-2.8 2.1-1.3 0-2.4-.6-2.9-1.6M12 6v1.7M12 16.3V18"/>',cal:'<rect x="4" y="5.5" width="16" height="14.5" rx="3"/><path d="M4 10h16M8.5 3.5v4M15.5 3.5v4"/>',clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.2 2"/>',pin:'<path d="M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.3"/>',pay:'<rect x="3" y="6" width="18" height="12.5" rx="3"/><path d="M3 10.5h18"/>'},
 ico:function(k){return '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+(L.IC[k]||'')+'</svg>'},
 pill:function(k,t,cls){return '<span class="pill'+(cls?' '+cls:'')+'">'+L.ico(k)+esc(t)+'</span>'},
 money:function(v){var n=Number(v);return n===0?'Free':'$'+(n%1?n.toFixed(2):n)},
 ages:function(v){v=String(v||'').trim();return !v?'':(/^\d/.test(v)?'Ages '+v:v)},
 catk:function(c){var i=(C.categories||[]).indexOf(c);return 'k'+(i<0?0:i%7)},
 card:function(c){var m=L.imgs(c)[0],pl=[L.pill('tag',c.category,L.catk(c.category))];if(c.age_range)pl.push(L.pill('kid',L.ages(c.age_range)));if(c.price!=null&&!isNaN(Number(c.price)))pl.push(L.pill('dollar',L.money(c.price)+(Number(c.price)?' per child':'')));
  return '<li class="c cc">'+(m?'<img class="th" src="'+esc(m.u)+'" alt="" loading="lazy">':'')+'<p class="pills">'+pl.join('')+'</p><h3 class="ct">'+esc(c.title)+'</h3><p class="cw">'+L.ico('cal')+'<span>'+L.day(c.date)+' · '+L.time(c.start_time)+'–'+L.time(c.end_time)+'</span></p><a class="btn p" href="register.html?slug='+encodeURIComponent(c.slug)+'">Register</a><a class="btn s" href="class.html?slug='+encodeURIComponent(c.slug)+'">Details</a></li>'}};
document.querySelectorAll('[data-bind]').forEach(function(e){var k=e.dataset.bind,v=C[k];if(!v)return;e.innerHTML=k==='email'?'<a href="mailto:'+esc(v)+'">'+esc(v)+'</a>':'<a href="tel:'+esc(ph)+'">'+esc(v)+'</a>'});
var ic={facebook:'<path d="M14 8h2.2V5H13.5C11 5 10 6.6 10 8.6V10H8v3h2v6h3v-6h2.3l.4-3H13V8.8c0-.5.2-.8.8-.8z"/>',instagram:'<rect x="5" y="5" width="14" height="14" rx="4" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="12" r="3.2" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="16.4" cy="7.6" r="1.1"/>'};
var so=document.getElementById('social'),fl=document.getElementById('fl');
if(fl&&!fl.querySelector('a[href="/indoor-activities-volusia.html"]')){var ia=document.createElement('a');ia.href='/indoor-activities-volusia.html';ia.textContent='Indoor Activities';var oa=fl.querySelector('a[href="/outdoor-activities.html"]');if(oa)fl.insertBefore(ia,oa);else fl.appendChild(ia)}
if(so&&!so.children.length)['facebook','instagram'].forEach(function(k){var u=safe(C[k]);if(u)so.insertAdjacentHTML('beforeend','<li><a href="'+esc(u)+'" target="_blank" rel="noopener noreferrer" aria-label="Little Creative Minds on '+k[0].toUpperCase()+k.slice(1)+' (opens in a new tab)"><svg viewBox="0 0 24 24" width="24" height="24" fill="currentColor" aria-hidden="true">'+ic[k]+'</svg></a></li>')});
if(fl&&safe(C.googleReviewsUrl)&&!fl.querySelector('[data-review]'))fl.insertAdjacentHTML('beforeend','<a data-review href="'+esc(C.googleReviewsUrl)+'" target="_blank" rel="noopener noreferrer">Leave a review</a>');
if(ph){document.body.classList.add('hasbar');document.body.insertAdjacentHTML('beforeend','<div class="cb"><a class="btn p" href="tel:'+esc(ph)+'">Call us</a><a class="btn s" href="sms:'+esc(ph)+'">Text us</a></div>')}
document.querySelectorAll('[data-print]').forEach(function(b){b.addEventListener('click',function(){window.print()})});
})();
(function(){var els=document.querySelectorAll('.g > .c, .ph2 figure');
if('IntersectionObserver' in window&&!matchMedia('(prefers-reduced-motion: reduce)').matches){var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}})},{threshold:.1});els.forEach(function(e){e.classList.add('reveal');io.observe(e)})}})();
(function(){var b=document.getElementById('rn');if(!b)return;
var f=document.createElement('a');f.className='rn rn-f';f.href=b.href;f.textContent='Register';f.setAttribute('aria-hidden','true');f.tabIndex=-1;document.body.appendChild(f);
function set(h){b.href=h;f.href=h}
if('IntersectionObserver' in window){var hv=true,cv=false,upd=function(){var on=!hv&&!cv;f.classList.toggle('show',on);f.tabIndex=on?0:-1;f.setAttribute('aria-hidden',on?'false':'true')};
new IntersectionObserver(function(e){hv=e[0].isIntersecting;upd()}).observe(b);
var cl=document.getElementById('classes');if(cl)new IntersectionObserver(function(e){cv=e[0].isIntersecting;upd()}).observe(cl)}
if(window.LCM&&window.supabase)LCM.classes().then(function(a){var t=new Date().toISOString().slice(0,10),u=a.filter(function(c){return c.date>=t});
if(u.length===1&&u[0].slug)set('register.html?slug='+encodeURIComponent(u[0].slug))}).catch(function(){})})();
