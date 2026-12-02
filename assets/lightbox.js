// Photo lightbox + gallery filters. Plain JS, no libraries. Photos stay normal links, so everything still works if this file doesn't load.
(function(){
var dlg,img,cap,cnt,list=[],i=0,opener=null,tx=0,ty=0,prevOverflow='';
function build(){
 if(dlg)return;
 dlg=document.createElement('dialog');dlg.className='lb';dlg.setAttribute('aria-label','Photo viewer');
 dlg.innerHTML='<div class="lb-in"><figure class="lb-f"><img alt=""><figcaption></figcaption></figure>'+
 '<button type="button" class="lb-x" aria-label="Close photo viewer"><svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button>'+
 '<button type="button" class="lb-p" aria-label="Previous photo"><svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg></button>'+
 '<button type="button" class="lb-n" aria-label="Next photo"><svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg></button>'+
 '<p class="lb-c" aria-live="polite"></p></div>';
 document.body.appendChild(dlg);
 img=dlg.querySelector('img');cap=dlg.querySelector('figcaption');cnt=dlg.querySelector('.lb-c');
 dlg.querySelector('.lb-x').onclick=function(){dlg.close()};
 dlg.querySelector('.lb-p').onclick=function(){show(i-1)};
 dlg.querySelector('.lb-n').onclick=function(){show(i+1)};
 dlg.addEventListener('click',function(e){var t=e.target;if(t===dlg||t.classList.contains('lb-in')||t.classList.contains('lb-f'))dlg.close()});
 dlg.addEventListener('keydown',function(e){if(e.key==='ArrowLeft'){e.preventDefault();show(i-1)}else if(e.key==='ArrowRight'){e.preventDefault();show(i+1)}});
 dlg.addEventListener('touchstart',function(e){tx=e.changedTouches[0].clientX;ty=e.changedTouches[0].clientY},{passive:true});
 dlg.addEventListener('touchend',function(e){var dx=e.changedTouches[0].clientX-tx,dy=e.changedTouches[0].clientY-ty;if(Math.abs(dx)>50&&Math.abs(dx)>Math.abs(dy)*1.5)show(i+(dx<0?1:-1))},{passive:true});
 dlg.addEventListener('close',function(){document.documentElement.style.overflow=prevOverflow;img.removeAttribute('src');if(opener&&opener.focus)opener.focus()});
}
function pre(n){if(list.length<2)return;[1,-1].forEach(function(d){var o=list[(n+d+list.length)%list.length],p=new Image();p.src=o.href})}
function show(n){
 i=(n+list.length)%list.length;var it=list[i];
 img.src=it.href;img.alt=it.alt;cap.textContent=it.cap;cap.hidden=!it.cap;
 cnt.textContent=list.length>1?(i+1)+' of '+list.length:'';
 dlg.querySelector('.lb-p').hidden=dlg.querySelector('.lb-n').hidden=list.length<2;pre(i);
}
function open(a){
 var g=a.getAttribute('data-lb'),els=[].slice.call(document.querySelectorAll('a[data-lb="'+g+'"]')).filter(function(x){return x.offsetParent!==null});
 if(els.indexOf(a)<0)els=[a];
 list=els.map(function(x){var im=x.querySelector('img'),fc=x.parentNode&&x.parentNode.querySelector('figcaption');return{href:x.href,alt:im?im.alt:'',cap:x.getAttribute('data-cap')||(fc?fc.textContent:'')}});
 build();opener=a;prevOverflow=document.documentElement.style.overflow;document.documentElement.style.overflow='hidden';
 show(els.indexOf(a));dlg.showModal();dlg.querySelector('.lb-x').focus();
}
document.addEventListener('click',function(e){
 var a=e.target.closest&&e.target.closest('a[data-lb]');
 if(!a||e.defaultPrevented||e.button||e.metaKey||e.ctrlKey||e.shiftKey||typeof HTMLDialogElement==='undefined')return;
 e.preventDefault();open(a);
});
// Gallery filters (buttons are hidden until this runs, so the page works without JavaScript)
var gf=document.getElementById('gf');
if(gf){
 var secs=[].slice.call(document.querySelectorAll('[data-cat]')),st=document.getElementById('gfs');
 var set=function(c,push){
  secs.forEach(function(s){s.hidden=!(c==='all'||s.getAttribute('data-cat')===c)});
  [].forEach.call(gf.querySelectorAll('button'),function(b){b.setAttribute('aria-pressed',String(b.getAttribute('data-f')===c))});
  if(st){var n=document.querySelectorAll('[data-cat]:not([hidden]) a[data-lb]').length;st.textContent='Showing '+n+' photo'+(n===1?'':'s')}
  if(push){try{history.replaceState(null,'',c==='all'?location.pathname+location.search:'#'+c)}catch(x){}}
 };
 gf.hidden=false;
 gf.addEventListener('click',function(e){var b=e.target.closest('button');if(b)set(b.getAttribute('data-f'),true)});
 var h=location.hash.slice(1);set(secs.some(function(s){return s.getAttribute('data-cat')===h})?h:'all',false);
}
})();
