/* Lyrics straight on the picture, never in a box. Three lines: the last one leaving, the active one large and filling with gold word by word, the next one waiting. MASHWOOD CREATIONS */
const LOOKS={wide:{w:1920,h:1080,y:[712,864,976],fs:132,max:1700,small:.47,badge:[64,78],spec:[1046,46,120],bar:1064,dots:640},
             tall:{w:1080,h:1920,y:[1226,1374,1496],fs:124,max:960,small:.52,badge:[70,214],spec:[1606,56,130],bar:0,dots:1120}};
let LK=LOOKS.wide,blocks=[],cut2=null;const sprites=new Map();
const FAM=()=>(J.style&&J.style.font)||'BD';
function halve(L,m,big){ // a long line on a tall screen becomes two, at the comma or near the middle, timed by its own words
  const out=[];for(const l of L){m.font=`800 ${big}px ${FAM()}`;const w=m.measureText(l.text).width;if(LK!==LOOKS.tall||w<LK.max*1.4||l.words.length<4){out.push({...l,words:l.words.map(q=>({...q}))});continue;}
    let k=0,best=9;l.words.forEach((q,i)=>{if(i<1)return;const d=abs(m.measureText(l.words.slice(0,i).map(x=>x.text).join(' ')).width/w-.5)-(/[,;।]$/.test(l.words[i-1].text)?.15:0);if(d<best){best=d;k=i;}});
    for(const p of[l.words.slice(0,k),l.words.slice(k)])out.push({text:p.map(q=>q.text).join(' '),start:p[0].start,end:p[p.length-1].end,words:p.map(q=>({...q}))});}return out;}
function lyricLayout(){const m=document.createElement('canvas').getContext('2d');const L=halve(J.lines,m,LK.fs);blocks=[];sprites.clear();
  for(const l of L){let fs=LK.fs;m.font=`800 ${fs}px ${FAM()}`;const w=m.measureText(l.text).width;if(w>LK.max)fs*=LK.max/w;m.font=`800 ${fs}px ${FAM()}`;l.fs=fs;l.w=m.measureText(l.text).width;
    let pos=0;for(const q of l.words){pos=max(0,l.text.indexOf(q.text,pos));q.x0=m.measureText(l.text.slice(0,pos)).width;pos+=q.text.length;q.x1=m.measureText(l.text.slice(0,pos)).width;}
    const b=blocks[blocks.length-1];if(b&&l.start-b.e<3.2)b.L.push(l),b.e=l.end;else blocks.push({L:[l],s:l.start,e:l.end});}
  blocks.forEach((b,i)=>{const p=blocks[i-1];b.a=max(p?p.b+.2:0,b.s-J.beat*4-.3,i?0:J.titleEnd-.4);b.a=min(b.a,b.s-.25);b.b=b.e+1.1;
    b.turn=b.L.slice(1).map((l,k)=>{const q=b.L[k];return clamp(l.start-.30,q.end-.08,l.start-.12);});});}
function sprite(l){let s=sprites.get(l);if(s)return s;const pad=64,h=l.fs*1.9+2*pad,by=pad+l.fs*1.22,mk=f=>{const o=document.createElement('canvas');o.width=Math.ceil(l.w+2*pad);o.height=Math.ceil(h);const g=o.getContext('2d');g.font=`800 ${l.fs}px ${FAM()}`;g.textBaseline='alphabetic';g.lineJoin='round';f(g);return o;};
  s={pad,by,white:mk(g=>{g.shadowColor='rgba(0,0,0,.95)';g.shadowBlur=30;g.strokeStyle='rgba(16,8,4,.62)';g.lineWidth=l.fs*.075;g.strokeText(l.text,pad,by);g.shadowBlur=12;g.shadowOffsetY=4;g.strokeText(l.text,pad,by);g.shadowColor='transparent';g.fillStyle='#fffaf0';g.fillText(l.text,pad,by);}),
    gold:mk(g=>{g.shadowColor='rgba(255,176,62,.85)';g.shadowBlur=26;g.strokeStyle='rgba(74,34,4,.85)';g.lineWidth=l.fs*.075;g.strokeText(l.text,pad,by);g.shadowColor='transparent';const q=g.createLinearGradient(0,by-l.fs*.85,0,by+l.fs*.2);q.addColorStop(0,'#fff3bf');q.addColorStop(.5,'#ffd54f');q.addColorStop(1,'#f79a1f');g.fillStyle=q;g.fillText(l.text,pad,by);})};
  if(sprites.size>10)sprites.delete(sprites.keys().next().value);sprites.set(l,s);return s;}
function sweepX(l,t){let x=0;for(const w of l.words){if(t>=w.end){x=w.x1;continue;}if(t>=w.start)x=lerp(w.x0,w.x1,(t-w.start)/max(.05,w.end-w.start));break;}return x;}
function putLine(l,d,t,a){ // d: 0 active, 1 waiting below, -1 leaving above
  const k=clamp(abs(d)),sc=lerp(1,LK.small*min(1.25,LK.fs/l.fs),k),y=d<0?lerp(LK.y[1],LK.y[0],-d):lerp(LK.y[1],LK.y[2],d);let al=d<0?lerp(1,.44,k):lerp(1,.62,k);if(abs(d)>1)al*=clamp(2-abs(d)*1);if(al*a<.01)return;
  const s=sprite(l),X=LK.w/2-(l.w/2+s.pad)*sc,Y=y+(d<-1?-(abs(d)-1)*50:d>1?(d-1)*14:0)-s.by*sc;c.save();c.translate(X,Y);c.scale(sc,sc);c.globalAlpha=al*a;c.drawImage(s.white,0,0);
  const x=sweepX(l,t);if(x>0){const w=s.gold.width,h=s.gold.height;if(!cut2)cut2=document.createElement('canvas');if(cut2.width<w||cut2.height<h){cut2.width=max(w,cut2.width);cut2.height=max(h,cut2.height);}const g=cut2.getContext('2d');g.globalCompositeOperation='source-over';g.clearRect(0,0,cut2.width,cut2.height);g.drawImage(s.gold,0,0);
    if(x<l.w-1){const e=s.pad+x,q=g.createLinearGradient(e-16,0,e+16,0);q.addColorStop(0,'#000');q.addColorStop(1,'rgba(0,0,0,0)');g.globalCompositeOperation='destination-in';g.fillStyle=q;g.fillRect(0,0,cut2.width,cut2.height);}
    c.globalAlpha=al*a*(d<-.5?.9:1);c.drawImage(cut2,0,0,w,h,0,0,w,h);}
  const w=abs(d)<.3&&l.words.find(q=>t>=q.start&&t<q.end);if(w){const bx=s.pad+x,b=s.by-l.fs*1.02-12*abs(sin((t-w.start)*5));c.globalAlpha=a;c.shadowColor='rgba(0,0,0,.8)';c.shadowBlur=10;c.fillStyle='#ffd54f';c.beginPath();c.arc(bx,b,9,0,TAU);c.fill();}
  c.restore();}
const lyricOn=t=>{let k=0;for(const b of blocks)k=max(k,min(ease((t-b.a)/.5),ease((b.b-t)/.7)));return k;};
function shade(t){ // no panel: the picture itself gets a little darker towards the bottom, more on bright pictures
  const k=max(lyricOn(t),.35),lum=typeof brightness==='function'?brightness(t):.5,a=k*lerp(.34,.74,clamp((lum-.12)/.5)),H2=LK.h,y0=LK.y[0]-LK.fs*2.1;
  const g=c.createLinearGradient(0,y0,0,H2);g.addColorStop(0,'rgba(10,6,14,0)');g.addColorStop(.30,`rgba(10,6,14,${a*.52})`);g.addColorStop(.55,`rgba(10,6,14,${a})`);g.addColorStop(1,`rgba(10,6,14,${a*.92})`);c.fillStyle=g;c.fillRect(0,y0,LK.w,H2-y0);}
function lyrics(t){const b=blocks.find(b=>t>=b.a&&t<b.b);if(!b)return;const a=min(ease((t-b.a)/.5),ease((b.b-t)/.7));let p=0;b.turn.forEach((u,i)=>{if(t>=u)p=i+ease((t-u)/.38);});
  b.L.forEach((l,j)=>{const d=j-p;if(d>-2&&d<2&&abs(d)>=.5)putLine(l,d,t,a);});b.L.forEach((l,j)=>{if(abs(j-p)<.5)putLine(l,j-p,t,a);});
  if(t<b.s&&b.s-b.a>J.beat*2){const n=(b.s-t)/J.beat;for(let i=0;i<4;i++){const on=n<4-i,x=LK.w/2+(i-1.5)*64;c.globalAlpha=a*(on?1:.45);c.save();c.shadowColor='rgba(0,0,0,.8)';c.shadowBlur=14;ell(x,LK.dots,on?15:9,on?15:9,on?'#ffd54f':'#fffaf0');c.restore();}c.globalAlpha=1;}}
/* gold bars that follow the real sound of the song */
let SND=null;function soundInit(s){SND=null;if(!s)return;const b=atob(s.data),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);SND={n:s.bands,fps:s.fps,u,len:u.length/s.bands};}
function level(t,i){if(!SND)return 0;const f=clamp(t*SND.fps,0,SND.len-1.001),k=floor(f),r=f-k;return lerp(SND.u[k*SND.n+i],SND.u[min(SND.len-1,k+1)*SND.n+i],r)/255;}
const pulse=t=>{if(!SND)return .5+.5*pow01(cos((t-J.first)/J.beat*TAU));let s=0;for(let i=1;i<7;i++)s+=level(t,i);return s/6;};const pow01=x=>Math.pow(max(0,x),3);
function spectrum(t,a){if(!SND||a<.01)return;const N=SND.n,bw=LK===LOOKS.tall?9:12,gap=LK===LOOKS.tall?6:8,on=lyricOn(t),hh=lerp(LK.spec[2],LK.spec[1],on),x0=LK.w/2-N*(bw+gap),y=LK.spec[0];const g=c.createLinearGradient(0,y-hh,0,y);g.addColorStop(0,'#fff0b0');g.addColorStop(1,'#f2a33a');c.fillStyle=g;c.globalAlpha=a*lerp(.9,.62,on);c.beginPath();
  for(let i=0;i<2*N;i++){const v=level(t,i<N?N-1-i:i-N),h=4+Math.pow(v,1.4)*hh;c.roundRect(x0+i*(bw+gap),y-h,bw,h,min(4,h/2));}c.fill();c.globalAlpha=1;}
function progress(t){if(!LK.bar)return;const w=1500,x=(LK.w-w)/2;c.fillStyle='rgba(255,255,255,.26)';c.fillRect(x,LK.bar,w,3);c.fillStyle='#ffce80';c.fillRect(x,LK.bar,w*clamp(t/J.duration),3);}
function light(t){ // soft drifting light, two depths
  c.save();c.globalCompositeOperation='screen';for(let i=0;i<26;i++){const n=i%3===0,r=(n?26:10)+(n?30:12)*R(i,81),x=R(i,82)*LK.w+(18+20*R(i,83))*sin(t*(.25+.3*R(i,84))+i),y=((R(i,85)*(LK.h+160)-t*(n?26:13)*(1+R(i,86)))%(LK.h+160)+LK.h+160)%(LK.h+160)-80;c.globalAlpha=(n?.10:.20)*(.7+.3*sin(t*.9+i*2));c.fillStyle=rad(x,y,r,[0,'rgba(255,214,140,1)'],[.55,'rgba(255,190,110,.5)'],[1,'rgba(255,170,90,0)']);c.fillRect(x-r,y-r,2*r,2*r);}c.restore();}
function badge(t){const T=LK===LOOKS.tall,on=T?1:min(clamp((t-J.titleEnd-.4)/.6),clamp((J.duration-J.outro-t)/.6));if(on<=0)return;const[x,y]=T?[LK.w/2,LK.badge[1]]:LK.badge;c.save();c.globalAlpha=on*.95;c.textAlign=T?'center':'left';c.shadowColor='rgba(0,0,0,.85)';c.shadowBlur=14;c.font=`400 ${T?84:46}px GL`;c.fillStyle='#ffd978';c.fillText(J.title,x,y);c.font=`700 ${T?32:22}px BD`;c.fillStyle='rgba(255,250,240,.92)';c.fillText(J.brand,x+(T?0:2),y+(T?52:32));c.restore();}
