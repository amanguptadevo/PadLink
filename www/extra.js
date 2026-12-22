const touched={};
const pedal=(k,label,x)=>{const f=(e,v)=>{const r=e.getBoundingClientRect();touched[k]=Math.max(0,Math.min(1,(r.bottom-v.clientY)/r.height))};
 control(k,label,x,66,15,52,f,f,()=>touched[k]=0)};
pedal('brake','Brake',76);pedal('gas','Gas',91);
const ALL=[...$('pad').children];
const LAYOUTS={full:null,simple:['b0','b5','b6','b7','b14'],racing:['gas','brake','L','b0','b1','b14'],
 shooter:['L','R','b0','b1','b2','b3','b8','b9','b10','b11','b12','b13','b14'],
 fighting:['L','b0','b1','b2','b3','b8','b9','b10','b11','b14','mbtn'],platform:['L','b0','b1','b2','b14']};
const ACTIONS=['Jump','Use','Reload','Switch','Up','Down','Left','Right','Skill','Throw','Aim','Shoot','Sprint','Crouch','Pause','Home','Map'];
let styles=load(P('style'),{}),picked=null,locked=false,tilt=0;
function refresh(){
 const set=LAYOUTS[$('layout').value];
 ALL.forEach(e=>{
  const [z,o]=styles[e.id]||[1,1];
  e.style.display=(set?set.includes(e.id):!['gas','brake'].includes(e.id))?'':'none';
  e.style.transform=`translate(-50%,-50%) scale(${z})`;e.style.opacity=o;
  const i=+e.id.slice(1);if(e.id[0]==='b'&&ACTIONS[i])e.textContent=$('labels').checked?ACTIONS[i]:BTN[i][0];
  e.style.fontSize=$('labels').checked&&e.id[0]==='b'?'3vh':'';
 });
 document.body.dataset.theme=$('theme').value;
}
for(const id of ['theme','layout','labels','steer','lock']){
 const e=$(id),p=e.type==='checkbox'?'checked':'value',k=id==='theme'?id:P(id);
 e[p]=load(k,e[p]);e.onchange=()=>{save(k,e[p]);locked=false;refresh()};
}
$('pad').addEventListener('pointerdown',e=>{
 if(e.target.closest('#L'))locked=false;
 if(!edit)return;
 picked=e.target.closest('.c')?.id;if(!picked)return;
 const [z,o]=styles[picked]||[1,1];$('bsize').value=z*100;$('bfade').value=o*100;$('tools').hidden=false;
},true);
$('bsize').oninput=$('bfade').oninput=()=>{if(!picked)return;styles[picked]=[$('bsize').value/100,$('bfade').value/100];save(P('style'),styles);refresh()};
$('open').addEventListener('click',()=>$('tools').hidden=true);
$('reset').addEventListener('click',()=>save(P('style'),{}));
addEventListener('devicemotion',v=>{const s=screen.orientation?.angle===270?-1:1;tilt=Math.max(-1,Math.min(1,(v.accelerationIncludingGravity?.y||0)*s/4))});
window.hook=m=>{
 if($('steer').checked)m.lx=tilt;
 if($('lock').checked){if(m.ly>.97)locked=true;else if(m.ly<-.3)locked=false;if(locked){m.ly=1;m.b|=4096}}
 m.lt=touched.brake||0;m.rt=touched.gas||0;return m;
};
const DEF='space,e,r,f,up,down,left,right,q,g,mouse_right,mouse_left,shiftleft,ctrlleft,esc,win,tab'.split(',');
names.forEach((n,i)=>$('kbtn').add(new Option(n,i)));
for(const k of [...'abcdefghijklmnopqrstuvwxyz0123456789','space','enter','tab','esc','shiftleft','ctrlleft','altleft','up','down','left','right','mouse_left','mouse_right'])$('kkey').add(new Option(k,k));
const keyList=()=>$('keys').value?$('keys').value.split(','):[...DEF];
const showKey=()=>$('kkey').value=keyList()[$('kbtn').value];
$('kbtn').onchange=showKey;
$('kkey').onchange=()=>{const a=keyList();a[$('kbtn').value]=$('kkey').value;$('keys').value=a.join(',');save(P('keys'),$('keys').value);sendKeys()};
showKey();
function saved(){
 $('pcs').replaceChildren(...load('pcs',[]).map(pc=>{const b=document.createElement('button');b.textContent=pc.name+' ('+pc.ip+')';
  b.onclick=()=>{$('ip').value=pc.ip;$('pin').value=pc.pin;save('ip',pc.ip);save('pin',pc.pin);connect()};return b}));
}
window.onMsg=d=>{
 if(!d.p)return;
 const ip=$('ip').value;
 save('pcs',[{name:d.name,ip,pin:$('pin').value},...load('pcs',[]).filter(x=>x.ip!==ip)].slice(0,5));saved();
 $('apps').replaceChildren(...d.apps.map(n=>{const b=document.createElement('button');b.textContent=n;b.onclick=()=>send({ev:'app',name:n});return b}));
};
document.querySelectorAll('[data-m]').forEach(b=>b.onclick=()=>send({ev:'media',k:b.dataset.m}));
$('find').onclick=()=>{
 const nets=[...new Set([$('ip').value.replace(/\.\d+$/,''),'192.168.0','192.168.1','192.168.43'])].filter(n=>n.split('.').length===3);
 $('found').textContent='Searching…';let found=false;
 nets.forEach(n=>{for(let i=1;i<255;i++){const s=new WebSocket(`ws://${n}.${i}:8080`),t=setTimeout(()=>s.close(),4000);
  s.onopen=()=>s.send('{"find":1}');
  s.onmessage=m=>{const d=JSON.parse(m.data);if(d.name){found=true;$('ip').value=n+'.'+i;save('ip',$('ip').value);$('found').textContent='Found '+d.name+'. Enter its code, then Connect.'}clearTimeout(t);s.close()}}});
 setTimeout(()=>{if(!found)$('found').textContent='No PC found. Use the QR code.'},4500);
};
new MutationObserver(()=>{const m=$('status').textContent.match(/(\d+) ms/);$('meter').style.background=!m?'#777':+m[1]<40?'#3c6':+m[1]<100?'#fc3':'#f55'}).observe($('status'),{childList:true});
saved();refresh();
if(!load('seen',0)){
 const steps=['Start PadLink on your PC and press Start.','Open Settings, then Connect, and scan the QR code.','Under Game profile, pick a layout for your game.','Use Move buttons to drag, resize or fade a button.'];
 let i=0;const g=$('guide'),show=()=>$('gtext').textContent=steps[i];g.hidden=false;show();
 $('gnext').onclick=()=>{if(++i<steps.length)show();else{g.hidden=true;save('seen',1)}};
}
