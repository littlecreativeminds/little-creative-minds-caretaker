/* Accessible visual-only seasonal theme renderer. Business content and functions stay untouched. */
(function () {
  'use strict';

  var config = window.LCM_CONFIG || {};
  var url = config.supabaseUrl;
  var key = config.supabaseAnonKey;
  var currentScriptSrc = document.currentScript && document.currentScript.src ? document.currentScript.src : '';
  var themeAssetBase = currentScriptSrc.indexOf('/studio-preview/') >= 0 ? '/studio-preview/assets/themes/' : '/assets/themes/';
  var previewOnly = document.currentScript && document.currentScript.getAttribute('data-preview-only') === 'true';

  var themes = {
    'valentines-day': {p:{pink:'#F28EAD',purple:'#A75C91',turq:'#F2B7C7',yellow:'#FFD5DF',coral:'#E65D83',lpink:'#FFE5EC',white:'#FFF9FB',ink:'#54243B'},motif:'💗',particles:['♡','♥','✧'],specialMotion:'burst',font:'Georgia, "Trebuchet MS", serif',radius:'28px',shadow:'0 12px 30px rgba(84,36,59,.12)',header:'linear-gradient(105deg,#FFF9FB,#FFE5EC 62%,#F2B7C7)',hero:'radial-gradient(circle at 88% 22%,#FFD5DF 0 7%,transparent 7.5%),linear-gradient(135deg,#FFE5EC,#FFF9FB 55%,#F2B7C7)',motion:'heart-float'},
    'st-patricks-day': {p:{pink:'#75C69A',purple:'#397B59',turq:'#A8DEC0',yellow:'#F5D36C',coral:'#36A66A',lpink:'#DFF5E8',white:'#FAFFF9',ink:'#214A35'},motif:'🍀',particles:['☘','✦','✧'],specialMotion:'twinkle',font:'"Trebuchet MS",Nunito,system-ui,sans-serif',radius:'18px',shadow:'0 10px 26px rgba(33,74,53,.12)',header:'linear-gradient(105deg,#FAFFF9,#DFF5E8 62%,#A8DEC0)',hero:'radial-gradient(circle at 86% 18%,#F5D36C 0 5%,transparent 5.5%),linear-gradient(135deg,#DFF5E8,#FAFFF9 55%,#A8DEC0)',motion:'shamrock-spin'},
    easter: {p:{pink:'#F5B6CE',purple:'#B9A0DC',turq:'#A9DCCB',yellow:'#F7DF8B',coral:'#F3A78F',lpink:'#FBE8F0',white:'#FFFCF7',ink:'#51405F'},motif:'🐣',particles:['🦋','✿','◦'],specialMotion:'twinkle',font:'Nunito,"Trebuchet MS",system-ui,sans-serif',radius:'30px',shadow:'0 10px 28px rgba(81,64,95,.10)',header:'linear-gradient(105deg,#FFFCF7,#FBE8F0 50%,#EDE5FA)',hero:'radial-gradient(circle at 84% 20%,#F7DF8B 0 6%,transparent 6.5%),linear-gradient(135deg,#FBE8F0,#FFFCF7 52%,#A9DCCB)',motion:'egg-bob'},
    'mothers-day': {p:{pink:'#E9A7BD',purple:'#A78BBE',turq:'#A9C9B1',yellow:'#F1D58A',coral:'#D98F9D',lpink:'#F8E6EC',white:'#FFFCFA',ink:'#514052'},motif:'🌷',particles:['❀','✿','🌸'],specialMotion:'twinkle',font:'Georgia,"Trebuchet MS",serif',radius:'24px',shadow:'0 12px 30px rgba(81,64,82,.10)',header:'linear-gradient(105deg,#FFFCFA,#F8E6EC 65%,#A9C9B1)',hero:'radial-gradient(ellipse at 88% 16%,#F1D58A 0 5%,transparent 5.5%),linear-gradient(135deg,#F8E6EC,#FFFCFA 55%,#A9C9B1)',motion:'petal-drift'},
    'fathers-day': {p:{pink:'#8BB8E2',purple:'#657CA8',turq:'#72C8C3',yellow:'#F5D16B',coral:'#E99A70',lpink:'#E6F0FA',white:'#F9FCFF',ink:'#263A55'},motif:'⭐',particles:['★','✦','✧'],specialMotion:'twinkle',font:'"Trebuchet MS",Nunito,system-ui,sans-serif',radius:'16px',shadow:'0 10px 24px rgba(38,58,85,.12)',header:'linear-gradient(105deg,#F9FCFF,#E6F0FA 60%,#8BB8E2)',hero:'radial-gradient(circle at 88% 18%,#F5D16B 0 5%,transparent 5.5%),linear-gradient(135deg,#E6F0FA,#F9FCFF 55%,#72C8C3)',motion:'star-pulse'},
    'fourth-of-july': {p:{pink:'#E98A91',purple:'#455F9B',turq:'#83BCE8',yellow:'#F6D36C',coral:'#D94C59',lpink:'#FBE8E9',white:'#FBFDFF',ink:'#243653'},motif:'🇺🇸',particles:['✦','★','✧'],font:'"Trebuchet MS",Arial,sans-serif',radius:'18px',shadow:'0 10px 26px rgba(36,54,83,.13)',header:'linear-gradient(105deg,#FBFDFF,#FBE8E9 48%,#83BCE8)',hero:'radial-gradient(circle at 86% 18%,#F6D36C 0 5%,transparent 5.5%),linear-gradient(135deg,#FBE8E9,#FBFDFF 55%,#83BCE8)',motion:'firework-burst'},
    halloween: {p:{pink:'#F29A55',purple:'#7250A1',turq:'#8CC6A4',yellow:'#F6C85F',coral:'#E87532',lpink:'#FCEBDD',white:'#FFFAF5',ink:'#39264E'},motif:'🎃',particles:['🦇','👻','🎃','✦'],specialMotion:'glow',font:'"Trebuchet MS",Nunito,system-ui,sans-serif',radius:'16px',shadow:'0 12px 28px rgba(57,38,78,.16)',header:'linear-gradient(105deg,#FFFAF5,#FCEBDD 50%,#7250A1)',hero:'radial-gradient(circle at 88% 18%,#F6C85F 0 6%,transparent 6.5%),linear-gradient(135deg,#FCEBDD,#FFFAF5 54%,#7250A1)',motion:'ghost-glow'},
    thanksgiving: {p:{pink:'#D98B67',purple:'#8E6177',turq:'#A4A66A',yellow:'#E8B95C',coral:'#C96B45',lpink:'#F5E5D9',white:'#FFFBF5',ink:'#51382D'},motif:'🍂',particles:['🍂','🍁','✧'],font:'Georgia,"Trebuchet MS",serif',radius:'20px',shadow:'0 10px 26px rgba(81,56,45,.12)',header:'linear-gradient(105deg,#FFFBF5,#F5E5D9 60%,#E8B95C)',hero:'radial-gradient(ellipse at 88% 18%,#E8B95C 0 6%,transparent 6.5%),linear-gradient(135deg,#F5E5D9,#FFFBF5 55%,#A4A66A)',motion:'leaf-tumble'},
    christmas: {p:{pink:'#C65D70',purple:'#416F61',turq:'#8CBDA4',yellow:'#E8C76A',coral:'#B83F50',lpink:'#F5E4E6',white:'#FCFFFC',ink:'#263E36'},motif:'🎄',particles:['❄','❅','✧'],specialMotion:'twinkle',font:'Georgia,"Trebuchet MS",serif',radius:'18px',shadow:'0 12px 28px rgba(38,62,54,.14)',header:'linear-gradient(105deg,#FCFFFC,#F5E4E6 50%,#8CBDA4)',hero:'radial-gradient(circle at 88% 18%,#E8C76A 0 5%,transparent 5.5%),linear-gradient(135deg,#F5E4E6,#FCFFFC 55%,#8CBDA4)',motion:'snowfall'},
    'new-years': {p:{pink:'#C6A4E8',purple:'#6E5794',turq:'#9CCBD1',yellow:'#E9CA7A',coral:'#B68AD8',lpink:'#F0E9F8',white:'#FCFAFF',ink:'#332744'},motif:'✨',particles:['✦','✧','★'],font:'"Trebuchet MS",Nunito,system-ui,sans-serif',radius:'22px',shadow:'0 14px 34px rgba(51,39,68,.16)',header:'linear-gradient(105deg,#FCFAFF,#F0E9F8 55%,#9CCBD1)',hero:'radial-gradient(circle at 88% 18%,#E9CA7A 0 5%,transparent 5.5%),linear-gradient(135deg,#F0E9F8,#FCFAFF 55%,#9CCBD1)',motion:'confetti-twist'},
    spring: {p:{pink:'#F2AFC4',purple:'#A995C9',turq:'#8FC9A8',yellow:'#F5D56F',coral:'#F19B78',lpink:'#FCEAF0',white:'#FCFFF9',ink:'#3D4B3D'},motif:'🌼',particles:['🦋','🌸','✿'],specialMotion:'twinkle',font:'Nunito,"Trebuchet MS",system-ui,sans-serif',radius:'26px',shadow:'0 10px 26px rgba(61,75,61,.10)',header:'linear-gradient(105deg,#FCFFF9,#FCEAF0 55%,#8FC9A8)',hero:'radial-gradient(circle at 88% 18%,#F5D56F 0 5%,transparent 5.5%),linear-gradient(135deg,#FCEAF0,#FCFFF9 55%,#8FC9A8)',motion:'butterfly-loop'},
    summer: {p:{pink:'#F28E9C',purple:'#8C80C9',turq:'#55C6C4',yellow:'#FFD45E',coral:'#F47C54',lpink:'#FFE8E5',white:'#FFFEF8',ink:'#35445A'},motif:'☀️',particles:['☀','◦','✧'],specialMotion:'twinkle',font:'"Trebuchet MS",Nunito,system-ui,sans-serif',radius:'30px',shadow:'0 12px 30px rgba(53,68,90,.12)',header:'linear-gradient(105deg,#FFFEF8,#FFE8E5 52%,#55C6C4)',hero:'radial-gradient(circle at 88% 18%,#FFD45E 0 7%,transparent 7.5%),linear-gradient(135deg,#FFE8E5,#FFFEF8 55%,#55C6C4)',motion:'bubble-rise'},
    fall: {p:{pink:'#D98969',purple:'#96708E',turq:'#9AA77A',yellow:'#E9B95E',coral:'#C96C45',lpink:'#F4E3D7',white:'#FFFCF6',ink:'#4C382D'},motif:'🍁',particles:['🍁','🍂','✧'],specialMotion:'drift',font:'Georgia,"Trebuchet MS",serif',radius:'20px',shadow:'0 10px 26px rgba(76,56,45,.12)',header:'linear-gradient(105deg,#FFFCF6,#F4E3D7 60%,#E9B95E)',hero:'radial-gradient(ellipse at 88% 18%,#E9B95E 0 6%,transparent 6.5%),linear-gradient(135deg,#F4E3D7,#FFFCF6 55%,#9AA77A)',motion:'leaf-spiral'},
    winter: {p:{pink:'#A9CBE8',purple:'#9A91C6',turq:'#8FCBD0',yellow:'#E8DDAA',coral:'#86AFCF',lpink:'#EAF3FA',white:'#FBFDFF',ink:'#34465C'},motif:'❄️',particles:['❄','❅','✧'],font:'Nunito,"Trebuchet MS",system-ui,sans-serif',radius:'22px',shadow:'0 10px 28px rgba(52,70,92,.12)',header:'linear-gradient(105deg,#FBFDFF,#EAF3FA 60%,#8FCBD0)',hero:'radial-gradient(circle at 88% 18%,#E8DDAA 0 5%,transparent 5.5%),linear-gradient(135deg,#EAF3FA,#FBFDFF 55%,#8FCBD0)',motion:'snowflake-drift'}
  };

  var DEFAULTS = {enabled:true,speed:1,intensity:0.65,size:1,frequency:1,position:'upper',paused:false};
  var VALID_POSITIONS = ['top','upper','full','edges','bottom'];
  var reducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function cleanSettings(value) {
    value = value && typeof value === 'object' && !Array.isArray(value) ? value : {};
    function number(name,min,max,fallback) {
      var n = Number(value[name]);
      return Number.isFinite(n) && n >= min && n <= max ? n : fallback;
    }
    return {
      enabled: typeof value.enabled === 'boolean' ? value.enabled : DEFAULTS.enabled,
      speed: number('speed',0.5,2,DEFAULTS.speed),
      intensity: number('intensity',0.1,1,DEFAULTS.intensity),
      size: number('size',0.5,1.5,DEFAULTS.size),
      frequency: number('frequency',0.25,2,DEFAULTS.frequency),
      position: VALID_POSITIONS.indexOf(value.position) >= 0 ? value.position : DEFAULTS.position,
      paused: typeof value.paused === 'boolean' ? value.paused : DEFAULTS.paused
    };
  }

  function themeStyles(theme) {
    var p = theme.p;
    var art = theme.id && Object.prototype.hasOwnProperty.call(themes,theme.id) ? 'url(\"' + themeAssetBase + theme.id + '.svg\")' : 'none';
    return ':root{' +
      '--pink:' + p.pink + ';--purple:' + p.purple + ';--turq:' + p.turq + ';--yellow:' + p.yellow +
      ';--coral:' + p.coral + ';--lpink:' + p.lpink + ';--white:' + p.white + ';--ink:' + p.ink +
      ';--lcm-theme-radius:' + theme.radius + ';--lcm-theme-shadow:' + theme.shadow + ';--lcm-theme-font:' + theme.font + '}' +
      'body{font-family:var(--lcm-theme-font)!important;isolation:isolate}' +
      'body>*:not(#lcm-seasonal-decorations){position:relative;z-index:1}' +
      'body header{position:relative;z-index:2;background:' + theme.header + ';border-color:' + p.purple + '66}' +
      'body .hero{position:relative;isolation:isolate;background:' + theme.hero + ';overflow:hidden}' +
      'body .hero:before{content:"";position:absolute;right:0;bottom:0;width:min(52%,440px);height:100%;background-image:' + art + ';background-repeat:no-repeat;background-position:right bottom;background-size:contain;opacity:.82;pointer-events:none;z-index:0}' +
      'body .hero:after{content:"' + theme.motif + '";position:absolute;right:clamp(12px,5vw,64px);top:16px;font-size:clamp(3rem,9vw,6.5rem);opacity:.2;pointer-events:none;z-index:0}' +
      'body .hero .w{position:relative;z-index:1}' +
      'body .band{background:linear-gradient(110deg,' + p.lpink + ',' + p.white + ' 62%,' + p.turq + ')}' +
      'body .c{border-color:' + p.purple + '66;border-radius:var(--lcm-theme-radius);box-shadow:var(--lcm-theme-shadow)}' +
      'body nav ul a[aria-current=page]{box-shadow:inset 0 -4px 0 ' + p.coral + '}' +
      'body .btn.p,body .rn{background:' + p.coral + ';color:' + p.ink + ';border-color:' + p.coral + '}' +
      'body footer{background:' + p.ink + '}' +
      'body .hero .w{filter:drop-shadow(0 3px 5px ' + p.purple + '22)}';
  }

  function addChristmasLights(doc) {
    doc = doc || document;
    var header = doc.querySelector('header');
    if (!header || header.querySelector('.lcm-christmas-lights')) return;
    var lights = doc.createElement('div');
    lights.className = 'lcm-christmas-lights';
    lights.setAttribute('aria-hidden','true');
    lights.setAttribute('data-lcm-decoration','true');
    for (var i=0;i<18;i++) {
      var bulb = doc.createElement('i');
      bulb.style.setProperty('--bulb-index',String(i));
      lights.appendChild(bulb);
    }
    header.appendChild(lights);
  }

  function addParticles(doc, theme, settings, reducedMotionForDoc) {
    doc = doc || document;
    var old = doc.getElementById('lcm-seasonal-decorations');
    if (old) old.remove();
    if (!settings.enabled || settings.paused || reducedMotionForDoc || settings.intensity <= 0) return;

    var layer = doc.createElement('div');
    layer.id = 'lcm-seasonal-decorations';
    layer.setAttribute('aria-hidden','true');
    layer.setAttribute('data-lcm-decoration','true');
    var count = Math.max(4,Math.min(28,Math.round(8 * settings.intensity * settings.frequency)));
    for (var i=0;i<count;i++) {
      var particle = doc.createElement('span');
      var particles = Array.isArray(theme.particles) && theme.particles.length ? theme.particles : [theme.motif || '✧'];
      var particleMotion = theme.specialMotion && i % 3 === 0 ? theme.specialMotion : (theme.motion || 'float');
      particle.className = 'lcm-seasonal-particle lcm-motion-' + particleMotion;
      particle.textContent = particles[i % particles.length];
      var x = (i * 37 + 11) % 97;
      var y = (i * 29 + 7) % 92;
      if (settings.position === 'top') y = (i * 5) % 18;
      if (settings.position === 'upper') y = (i * 11) % 36;
      if (settings.position === 'edges') x = i % 2 ? 2 + (i % 8) : 88 + (i % 8);
      if (settings.position === 'bottom') y = 74 + (i % 24);
      particle.style.left = x + '%';
      particle.style.top = y + '%';
      particle.style.fontSize = (12 + (i % 4) * 5) * settings.size + 'px';
      particle.style.setProperty('--lcm-drift',((i % 2 ? 1 : -1) * (12 + (i % 5) * 5)) + 'px');
      particle.style.animationDuration = ((7 + (i % 6) * 2) / settings.speed) + 's';
      particle.style.animationDelay = (-1 * (i % 9)) + 's';
      particle.style.opacity = String(0.22 + settings.intensity * 0.48);
      layer.appendChild(particle);
    }
    doc.body.appendChild(layer);
  }

  function addEffectStyles(doc) {
    doc = doc || document;
    if (doc.getElementById('lcm-seasonal-effect-css')) return;
    var style = doc.createElement('style');
    style.id = 'lcm-seasonal-effect-css';
    style.textContent =
      '#lcm-seasonal-decorations{position:fixed;inset:0;overflow:hidden;pointer-events:none;z-index:0;contain:layout paint}' +
      '.lcm-seasonal-particle{position:absolute;display:block;line-height:1;will-change:transform,opacity;text-shadow:0 2px 8px rgba(40,30,50,.12);animation-iteration-count:infinite;animation-timing-function:linear}' +
      '.lcm-motion-float{animation-name:lcm-seasonal-float}' +
      '.lcm-motion-drift{animation-name:lcm-seasonal-drift}' +
      '.lcm-motion-twinkle{animation-name:lcm-seasonal-twinkle;animation-timing-function:ease-in-out}' +
      '.lcm-motion-burst{animation-name:lcm-seasonal-burst;animation-timing-function:ease-out}' +
      '.lcm-motion-fall{animation-name:lcm-seasonal-fall}' +
      '.lcm-motion-rise{animation-name:lcm-seasonal-rise}' +
      '.lcm-motion-glow{animation-name:lcm-seasonal-glow;animation-timing-function:ease-in-out}' +
      '.lcm-motion-heart-float{animation-name:lcm-heart-float}' +
      '.lcm-motion-shamrock-spin{animation-name:lcm-shamrock-spin}' +
      '.lcm-motion-egg-bob{animation-name:lcm-egg-bob}' +
      '.lcm-motion-petal-drift{animation-name:lcm-petal-drift}' +
      '.lcm-motion-star-pulse{animation-name:lcm-star-pulse}' +
      '.lcm-motion-firework-burst{animation-name:lcm-firework-burst}' +
      '.lcm-motion-ghost-glow{animation-name:lcm-ghost-glow}' +
      '.lcm-motion-leaf-tumble{animation-name:lcm-leaf-tumble}' +
      '.lcm-motion-snowfall{animation-name:lcm-snowfall}' +
      '.lcm-motion-confetti-twist{animation-name:lcm-confetti-twist}' +
      '.lcm-motion-butterfly-loop{animation-name:lcm-butterfly-loop}' +
      '.lcm-motion-bubble-rise{animation-name:lcm-bubble-rise}' +
      '.lcm-motion-leaf-spiral{animation-name:lcm-leaf-spiral}' +
      '.lcm-motion-snowflake-drift{animation-name:lcm-snowflake-drift}' +
      '@keyframes lcm-seasonal-float{0%{transform:translate3d(0,-8vh,0) rotate(0);opacity:0}12%{opacity:.8}100%{transform:translate3d(var(--lcm-drift),108vh,0) rotate(260deg);opacity:0}}' +
      '@keyframes lcm-seasonal-drift{0%{transform:translate3d(0,-5vh,0) rotate(-15deg);opacity:0}15%{opacity:.75}100%{transform:translate3d(var(--lcm-drift),108vh,0) rotate(100deg);opacity:0}}' +
      '@keyframes lcm-seasonal-fall{0%{transform:translate3d(0,-8vh,0) rotate(0);opacity:0}10%{opacity:.75}100%{transform:translate3d(var(--lcm-drift),108vh,0) rotate(420deg);opacity:0}}' +
      '@keyframes lcm-seasonal-rise{0%{transform:translate3d(0,10vh,0) scale(.7);opacity:0}18%{opacity:.75}100%{transform:translate3d(var(--lcm-drift),-100vh,0) scale(1.2);opacity:0}}' +
      '@keyframes lcm-seasonal-twinkle{0%,100%{transform:scale(.65) rotate(0);opacity:.15}50%{transform:scale(1.15) rotate(30deg);opacity:.9}}' +
      '@keyframes lcm-seasonal-burst{0%{transform:scale(.15);opacity:0}25%{transform:scale(1.25);opacity:.95}100%{transform:scale(.6);opacity:0}}' +
      '@keyframes lcm-seasonal-glow{0%,100%{transform:scale(.8);opacity:.2;filter:drop-shadow(0 0 0 transparent)}50%{transform:scale(1.18);opacity:.95;filter:drop-shadow(0 0 10px currentColor)}}' +
      '@keyframes lcm-heart-float{0%{transform:translate3d(0,12px,0) rotate(-12deg);opacity:0}18%{opacity:.9}55%{transform:translate3d(18px,-45px,0) rotate(12deg)}100%{transform:translate3d(-12px,-130px,0) rotate(-8deg);opacity:0}}' +
      '@keyframes lcm-shamrock-spin{0%{transform:translate3d(0,-10vh,0) rotate(0);opacity:0}15%{opacity:.8}100%{transform:translate3d(var(--lcm-drift),110vh,0) rotate(540deg);opacity:0}}' +
      '@keyframes lcm-egg-bob{0%{transform:translate3d(0,-8vh,0) rotate(-8deg) scale(.8);opacity:0}18%{opacity:.85}50%{transform:translate3d(12px,48vh,0) rotate(8deg) scale(1.08)}100%{transform:translate3d(var(--lcm-drift),108vh,0) rotate(-6deg);opacity:0}}' +
      '@keyframes lcm-petal-drift{0%{transform:translate3d(0,-8vh,0) rotate(0);opacity:0}15%{opacity:.8}100%{transform:translate3d(var(--lcm-drift),108vh,0) rotate(300deg);opacity:0}}' +
      '@keyframes lcm-star-pulse{0%,100%{transform:scale(.45) rotate(0);opacity:.18}50%{transform:scale(1.3) rotate(45deg);opacity:.95}}' +
      '@keyframes lcm-firework-burst{0%{transform:scale(.05) rotate(0);opacity:0}20%{transform:scale(1.35) rotate(35deg);opacity:1}65%{transform:scale(.9) rotate(90deg);opacity:.75}100%{transform:scale(1.8) rotate(160deg);opacity:0}}' +
      '@keyframes lcm-ghost-glow{0%{transform:translate3d(0,14px,0) scale(.8);opacity:0;filter:drop-shadow(0 0 0 transparent)}35%{opacity:.85;filter:drop-shadow(0 0 10px currentColor)}100%{transform:translate3d(var(--lcm-drift),-100px,0) scale(1.15);opacity:0}}' +
      '@keyframes lcm-leaf-tumble{0%{transform:translate3d(0,-8vh,0) rotate(0);opacity:0}15%{opacity:.8}100%{transform:translate3d(var(--lcm-drift),108vh,0) rotate(720deg);opacity:0}}' +
      '@keyframes lcm-snowfall{0%{transform:translate3d(0,-8vh,0) rotate(0);opacity:0}12%{opacity:.85}100%{transform:translate3d(var(--lcm-drift),108vh,0) rotate(180deg);opacity:0}}' +
      '@keyframes lcm-confetti-twist{0%{transform:translate3d(0,-10vh,0) rotate(0) scale(.6);opacity:0}12%{opacity:.9}100%{transform:translate3d(var(--lcm-drift),110vh,0) rotate(900deg) scale(1.1);opacity:0}}' +
      '@keyframes lcm-butterfly-loop{0%{transform:translate3d(-12px,8vh,0) rotate(-18deg) scale(.8);opacity:0}20%{opacity:.9}50%{transform:translate3d(38px,42vh,0) rotate(18deg) scale(1.15)}100%{transform:translate3d(var(--lcm-drift),-12vh,0) rotate(-10deg) scale(.9);opacity:0}}' +
      '@keyframes lcm-bubble-rise{0%{transform:translate3d(0,108vh,0) scale(.65);opacity:0}15%{opacity:.7}55%{transform:translate3d(var(--lcm-drift),40vh,0) scale(1.1)}100%{transform:translate3d(0,-12vh,0) scale(1.3);opacity:0}}' +
      '@keyframes lcm-leaf-spiral{0%{transform:translate3d(0,-8vh,0) rotate(0) scale(.8);opacity:0}15%{opacity:.85}100%{transform:translate3d(var(--lcm-drift),108vh,0) rotate(1080deg) scale(1.05);opacity:0}}' +
      '@keyframes lcm-snowflake-drift{0%{transform:translate3d(0,-8vh,0) rotate(0);opacity:0}15%{opacity:.8}100%{transform:translate3d(calc(var(--lcm-drift) * -1),108vh,0) rotate(240deg);opacity:0}}' +
      '.lcm-christmas-lights{position:absolute;z-index:7;top:0;left:0;right:0;height:18px;display:flex;justify-content:space-around;align-items:flex-start;pointer-events:none;border-top:2px solid #315c49}' +
      '.lcm-christmas-lights i{width:8px;height:11px;border-radius:50% 50% 45% 45%;background:#e45b68;box-shadow:0 0 9px currentColor;animation:lcm-seasonal-twinkle 1.8s ease-in-out infinite;animation-delay:calc(var(--bulb-index)*-.17s)}' +
      '.lcm-christmas-lights i:nth-child(3n){background:#e8c76a}.lcm-christmas-lights i:nth-child(3n+1){background:#7cc59b}' +
      '@media(prefers-reduced-motion:reduce){#lcm-seasonal-decorations,.lcm-christmas-lights{display:none!important}.lcm-seasonal-particle{animation:none!important}}';
    doc.head.appendChild(style);
  }

  function clearFromDocument(doc) {
    doc = doc || document;
    ['lcm-seasonal-visual-theme','lcm-seasonal-decorations'].forEach(function(id){var el=doc.getElementById(id);if(el)el.remove();});
    var lights=doc.querySelector('.lcm-christmas-lights');if(lights)lights.remove();
    if(doc.documentElement)doc.documentElement.removeAttribute('data-lcm-seasonal-theme');
  }

  function applyToDocument(doc, themeOrId, rawSettings) {
    doc = doc || document;
    var id = typeof themeOrId === 'string' ? themeOrId : themeOrId && themeOrId.id;
    var theme = typeof themeOrId === 'string' ? themes[id] : themeOrId;
    if (!theme || !theme.p || !doc.head || !doc.body) return;
    var p = theme.p;
    var completeTheme = Object.assign({
      id:id,
      radius:'24px', shadow:'0 10px 26px rgba(58,43,72,.10)',
      font:'Nunito,"Trebuchet MS",system-ui,sans-serif',
      header:'linear-gradient(105deg,' + p.white + ',' + p.lpink + ')',
      hero:'linear-gradient(135deg,' + p.lpink + ',' + p.white + ' 55%,' + p.turq + ')',
      motion:'float', particles:[theme.motif || '✧']
    }, theme);
    var settings = cleanSettings(rawSettings);
    var reduced = !!(doc.defaultView && doc.defaultView.matchMedia && doc.defaultView.matchMedia('(prefers-reduced-motion: reduce)').matches);
    clearFromDocument(doc);
    doc.documentElement.setAttribute('data-lcm-seasonal-theme',id || 'custom');
    var style = doc.createElement('style');
    style.id = 'lcm-seasonal-visual-theme';
    style.textContent = themeStyles(completeTheme);
    doc.head.appendChild(style);
    addEffectStyles(doc);
    if (id === 'christmas' && settings.enabled && !settings.paused && !reduced) addChristmasLights(doc);
    addParticles(doc,completeTheme,settings,reduced);
  }

  window.LCM_SEASONAL_THEME_PRESETS = themes;
  window.LCMSeasonalTheme = { applyToDocument:applyToDocument, clearFromDocument:clearFromDocument, defaults:Object.assign({},DEFAULTS) };
  if (previewOnly) return;
  if (!url || !key || !/^https:\/\/[a-z0-9-]+\.supabase\.co$/i.test(url)) return;

  fetch(url + '/rest/v1/rpc/get_public_site_theme_settings', {
    method: 'POST',
    headers: {'apikey':key,'Content-Type':'application/json'},
    body: '{}',
    cache: 'no-store',
    credentials: 'omit'
  }).then(function (response) {
    if (!response.ok) throw new Error('Theme setting unavailable');
    return response.json();
  }).then(function (result) {
    if (!result || typeof result !== 'object' || typeof result.theme_id !== 'string') return;
    if (result.theme_id === 'none') clearFromDocument(document);
    else if (Object.prototype.hasOwnProperty.call(themes,result.theme_id)) applyToDocument(document,result.theme_id,result.effect_settings);
  }).catch(function () {
    /* Fail closed to the protected everyday design if the setting cannot be read. */
  });
}());
