/* Visual-only seasonal theme loader. Business logic and page content are untouched. */
(function () {
  'use strict';
  var config = window.LCM_CONFIG || {};
  var url = config.supabaseUrl;
  var key = config.supabaseAnonKey;
  if (!url || !key || !/^https:\/\/[a-z0-9-]+\.supabase\.co$/i.test(url)) return;

  var themes = {
    'valentines-day': {pink:'#F28EAD',purple:'#A75C91',turq:'#F2B7C7',yellow:'#FFD5DF',coral:'#E65D83',lpink:'#FFE5EC',white:'#FFF9FB',ink:'#54243B',motif:'💗'},
    'st-patricks-day': {pink:'#75C69A',purple:'#397B59',turq:'#A8DEC0',yellow:'#F5D36C',coral:'#36A66A',lpink:'#DFF5E8',white:'#FAFFF9',ink:'#214A35',motif:'🍀'},
    easter: {pink:'#F5B6CE',purple:'#B9A0DC',turq:'#A9DCCB',yellow:'#F7DF8B',coral:'#F3A78F',lpink:'#FBE8F0',white:'#FFFCF7',ink:'#51405F',motif:'🐣'},
    'mothers-day': {pink:'#E9A7BD',purple:'#A78BBE',turq:'#A9C9B1',yellow:'#F1D58A',coral:'#D98F9D',lpink:'#F8E6EC',white:'#FFFCFA',ink:'#514052',motif:'🌷'},
    'fathers-day': {pink:'#8BB8E2',purple:'#657CA8',turq:'#72C8C3',yellow:'#F5D16B',coral:'#E99A70',lpink:'#E6F0FA',white:'#F9FCFF',ink:'#263A55',motif:'⭐'},
    'fourth-of-july': {pink:'#E98A91',purple:'#455F9B',turq:'#83BCE8',yellow:'#F6D36C',coral:'#D94C59',lpink:'#FBE8E9',white:'#FBFDFF',ink:'#243653',motif:'🇺🇸'},
    halloween: {pink:'#F29A55',purple:'#7250A1',turq:'#8CC6A4',yellow:'#F6C85F',coral:'#E87532',lpink:'#FCEBDD',white:'#FFFAF5',ink:'#39264E',motif:'🎃'},
    thanksgiving: {pink:'#D98B67',purple:'#8E6177',turq:'#A4A66A',yellow:'#E8B95C',coral:'#C96B45',lpink:'#F5E5D9',white:'#FFFBF5',ink:'#51382D',motif:'🍂'},
    christmas: {pink:'#C65D70',purple:'#416F61',turq:'#8CBDA4',yellow:'#E8C76A',coral:'#B83F50',lpink:'#F5E4E6',white:'#FCFFFC',ink:'#263E36',motif:'🎄'},
    'new-years': {pink:'#C6A4E8',purple:'#6E5794',turq:'#9CCBD1',yellow:'#E9CA7A',coral:'#B68AD8',lpink:'#F0E9F8',white:'#FCFAFF',ink:'#332744',motif:'✨'},
    spring: {pink:'#F2AFC4',purple:'#A995C9',turq:'#8FC9A8',yellow:'#F5D56F',coral:'#F19B78',lpink:'#FCEAF0',white:'#FCFFF9',ink:'#3D4B3D',motif:'🌼'},
    summer: {pink:'#F28E9C',purple:'#8C80C9',turq:'#55C6C4',yellow:'#FFD45E',coral:'#F47C54',lpink:'#FFE8E5',white:'#FFFEF8',ink:'#35445A',motif:'☀️'},
    fall: {pink:'#D98969',purple:'#96708E',turq:'#9AA77A',yellow:'#E9B95E',coral:'#C96C45',lpink:'#F4E3D7',white:'#FFFCF6',ink:'#4C382D',motif:'🍁'},
    winter: {pink:'#A9CBE8',purple:'#9A91C6',turq:'#8FCBD0',yellow:'#E8DDAA',coral:'#86AFCF',lpink:'#EAF3FA',white:'#FBFDFF',ink:'#34465C',motif:'❄️'}
  };

  function applyTheme(id) {
    var theme = themes[id];
    if (!theme) return;
    var root = document.documentElement;
    Object.keys(theme).forEach(function (name) {
      if (name !== 'motif') root.style.setProperty('--' + name, theme[name]);
    });
    var style = document.createElement('style');
    style.id = 'lcm-seasonal-visual-theme';
    style.textContent =
      'body header{background:linear-gradient(100deg,' + theme.white + ',' + theme.lpink + ');border-color:' + theme.purple + '55}' +
      'body .hero{background:linear-gradient(135deg,' + theme.lpink + ',' + theme.white + ' 56%,' + theme.turq + ')}' +
      'body .hero:after{content:"' + theme.motif + '";position:absolute;right:clamp(12px,5vw,64px);top:16px;font-size:clamp(3rem,9vw,6.5rem);opacity:.2;pointer-events:none}' +
      'body .band{background:linear-gradient(110deg,' + theme.lpink + ',' + theme.white + ')}' +
      'body .c{border-color:' + theme.purple + '66;box-shadow:0 5px 18px ' + theme.ink + '12}' +
      'body nav ul a[aria-current=page]{box-shadow:inset 0 -4px 0 ' + theme.coral + '}' +
      'body .btn.p,body .rn{background:' + theme.coral + ';color:' + theme.ink + '}' +
      'body footer{background:' + theme.ink + '}';
    document.head.appendChild(style);
    root.setAttribute('data-lcm-seasonal-theme', id);
  }

  fetch(url + '/rest/v1/rpc/get_public_site_theme', {
    method: 'POST',
    headers: {'apikey': key, 'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'},
    body: '{}',
    cache: 'no-store',
    credentials: 'omit'
  }).then(function (response) {
    if (!response.ok) throw new Error('Theme setting unavailable');
    return response.json();
  }).then(function (id) {
    if (typeof id === 'string' && Object.prototype.hasOwnProperty.call(themes, id)) applyTheme(id);
  }).catch(function () {
    /* Fail closed to the protected everyday design if the setting cannot be read. */
  });
}());
