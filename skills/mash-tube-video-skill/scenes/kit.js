/* MASH tube video skill: drawing kit. Everything on screen is drawn by code, frame by frame. MASHWOOD CREATIONS */
const W=1920,H=1080,TAU=Math.PI*2;
let c;                                   // current 2d context
const sin=Math.sin,cos=Math.cos,PI=Math.PI,abs=Math.abs,min=Math.min,max=Math.max,floor=Math.floor;
const clamp=(x,a=0,b=1)=>x<a?a:x>b?b:x, lerp=(a,b,u)=>a+(b-a)*u;
const ease=u=>{u=clamp(u);return u*u*(3-2*u)}, out=u=>1-Math.pow(1-clamp(u),3), back=u=>{u=clamp(u)-1;return u*u*(2.7*u+1.7)+1};
const R=(i,s=1)=>{let x=sin(i*127.1+s*311.7)*43758.5453;return x-floor(x)};
const layers={};
function cached(key,w,h,fn){ if(!layers[key]){const o=document.createElement('canvas');o.width=w;o.height=h;const p=c;c=o.getContext('2d');fn(w,h);c=p;layers[key]=o;} return layers[key]; }
function at(x,y,fn,s=1,r=0,sy){c.save();c.translate(x,y);if(r)c.rotate(r);if(s!==1||sy)c.scale(s,sy||s);fn();c.restore();}
function lin(x0,y0,x1,y1,...st){const g=c.createLinearGradient(x0,y0,x1,y1);st.forEach((s,i)=>Array.isArray(s)?g.addColorStop(s[0],s[1]):g.addColorStop(i/(st.length-1),s));return g;}
function rad(x,y,r,...st){const g=c.createRadialGradient(x,y,0,x,y,r);st.forEach((s,i)=>Array.isArray(s)?g.addColorStop(s[0],s[1]):g.addColorStop(i/(st.length-1),s));return g;}
function ell(x,y,a,b,f,r=0){c.beginPath();c.ellipse(x,y,abs(a),abs(b),r,0,TAU);if(f)c.fillStyle=f;c.fill();}
function path(f,d,st,lw){const p=typeof d==='string'?new Path2D(d):d;if(f){c.fillStyle=f;c.fill(p);}if(st){c.strokeStyle=st;c.lineWidth=lw||3;c.lineCap='round';c.lineJoin='round';c.stroke(p);}}
function limb(pts,w0,w1,f){ // tapered smooth limb through 3 points
  const [a,b,d]=pts,n=16;const L=[],Q=[];for(let i=0;i<=n;i++){const u=i/n,v=1-u;const cx=2*b[0]-(a[0]+d[0])/2,cy=2*b[1]-(a[1]+d[1])/2;
    const x=v*v*a[0]+2*u*v*cx+u*u*d[0],y=v*v*a[1]+2*u*v*cy+u*u*d[1];const dx=2*v*(cx-a[0])+2*u*(d[0]-cx),dy=2*v*(cy-a[1])+2*u*(d[1]-cy),m=Math.hypot(dx,dy)||1,w=lerp(w0,w1,u)/2;
    L.push([x-dy/m*w,y+dx/m*w]);Q.unshift([x+dy/m*w,y-dx/m*w]);}
  c.beginPath();L.concat(Q).forEach((p,i)=>i?c.lineTo(...p):c.moveTo(...p));c.closePath();c.fillStyle=f;c.fill();ell(d[0],d[1],w1/2,w1/2,f);ell(a[0],a[1],w0/2,w0/2,f);}
const GOLD=['#fff3b0','#f7c948','#c8871b'],SKIN='#c98858',SKIN2='#a9683d',HAIR='#1a1113';
const MOOD={
 morning:{sky:['#8fd3e8','#d8f0dc','#fff1c4'],far:'#8dbfa5',mid:'#4f9a63',near:'#2f7a45',ground:['#7dbb55','#3f8a43'],water:['#9fe0e6','#3f9fb4'],sun:'#fff6cf',glow:'rgba(255,240,180,.55)',dark:0},
 day:{sky:['#ffb45e','#ffd48a','#fff0c2'],far:'#d79a63',mid:'#8c9a45',near:'#4f7a35',ground:['#c9b04c','#6f8a35'],water:['#ffd79a','#d98a52'],sun:'#fff7d8',glow:'rgba(255,220,140,.6)',dark:0},
 dusk:{sky:['#3b1d5a','#b23a63','#ff9a56'],far:'#7a2f5f',mid:'#4a2352',near:'#2c1840',ground:['#5a2f55','#2a1638'],water:['#ff9f6a','#5a2a63'],sun:'#ffd59a',glow:'rgba(255,150,90,.5)',dark:.25},
 night:{sky:['#081236','#16306b','#3c5c9c'],far:'#22407c',mid:'#152c5c',near:'#0c1c40',ground:['#1d3b5c','#0c1c36'],water:['#5b86c4','#10244f'],sun:'#fffbe2',glow:'rgba(200,220,255,.4)',dark:.45}};

/* ---------- places ---------- */
function sky(m,t,o={}){const M=MOOD[m];c.fillStyle=lin(0,0,0,820,...M.sky);c.fillRect(-300,-300,W+600,H+600);
  const sx=o.x??1480,sy=o.y??210;c.fillStyle=rad(sx,sy,620,M.glow,'rgba(255,255,255,0)');c.fillRect(-300,-300,W+600,H+600);
  if(m==='night'){for(let i=0;i<150;i++){const a=.35+.65*abs(sin(t*1.3+i*2.1));c.globalAlpha=a*(.4+.6*R(i,3));const r=1+2.4*R(i,4);ell(R(i)*2300-190,R(i,2)*640-60,r,r,'#fff');}c.globalAlpha=1;moon(sx,sy,o.r||92);}
  else ell(sx,sy,o.r||72,o.r||72,M.sun);
  if(!o.noCloud)for(let i=0;i<5;i++){const x=((R(i,7)*2500+t*(10+8*R(i,5)))%2700)-350;c.globalAlpha=m==='night'?.16:.62;c.drawImage(cloud(i,m),x,40+R(i,8)*260,420+R(i,9)*220,150+R(i,9)*70);}c.globalAlpha=1;}
function moon(x,y,r){c.save();c.shadowColor='rgba(255,250,215,.9)';c.shadowBlur=90;ell(x,y,r,r,'#fff8d6');c.restore();c.fillStyle=lin(x-r,y-r,x+r,y+r,'#fffdf0','#f3e2a2');c.beginPath();c.arc(x,y,r,0,TAU);c.fill();c.globalAlpha=.22;ell(x-r*.3,y-r*.2,r*.2,r*.17,'#b99a50');ell(x+r*.28,y+r*.25,r*.27,r*.22,'#b99a50');ell(x+r*.2,y-r*.45,r*.11,r*.1,'#b99a50');c.globalAlpha=1;}
function cloud(i,m){return cached('cl'+i+m,480,180,()=>{const col=m==='dusk'?'#ffb8a0':m==='night'?'#b8ccf5':'#ffffff';for(let k=0;k<9;k++)ell(80+k*40,110-28*sin(k/8*PI)-R(k,i)*16,46+22*R(k,i+2),30+18*R(k,i+4),col);c.fillStyle=col;c.beginPath();c.roundRect(60,96,360,48,20);c.fill();});}
function hills(m,y,seed,col,amp,px){c.fillStyle=col;c.beginPath();c.moveTo(-400,H+200);for(let x=-400;x<=W+400;x+=24)c.lineTo(x,y-amp*(.5+.5*sin((x+px)*.0031+seed))-amp*.35*sin((x+px)*.0087+seed*2)-6*R(floor((x+4000)/24),seed));c.lineTo(W+400,H+200);c.fill();}
function treeline(m,y,px,s=1){const M=MOOD[m];const L=cached('tl'+m,2600,300,()=>{for(const o of[-2600,0,2600]){for(let i=0;i<45;i++){const x=o+i*57.8+R(i)*30,h=70+R(i,2)*90;ell(x,300-h*.6,48+R(i,3)*30,h*.7,M.mid);}for(let i=0;i<9;i++)palm(o+130+i*288+R(i,6)*120,300,.34+.13*R(i,7),M.near,0,i);}});const x0=-340-(((px%2600)+2600)%2600);c.drawImage(L,x0,y-300*s,2600,300*s);c.drawImage(L,x0+2600,y-300*s,2600,300*s);}
function palm(x,y,s,col,sw,seed=0){at(x,y,()=>{const b=30*sin(seed*3+1);path(null,`M0 0 Q ${b} -260 ${b*1.6+sw} -520`,col,24);at(b*1.6+sw,-520,()=>{for(let i=0;i<11;i++){const a=-PI/2+(i-5)*.42+sw*.002;const L=230+30*R(i,seed);const ex=cos(a)*L,ey=sin(a)*L*.7+abs(i-5)*26;c.beginPath();c.moveTo(0,0);c.quadraticCurveTo(ex*.5,ey*.5-70,ex,ey+20);c.quadraticCurveTo(ex*.45,ey*.5-24,0,10);c.fillStyle=col;c.fill();}for(let i=0;i<4;i++)ell(-18+i*12,14+4*(i%2),13,15,col==='x'?'#7a4':col);});},s);}
function ground(m,y,px=0){const M=MOOD[m];c.fillStyle=lin(0,y,0,H,...M.ground);c.beginPath();c.moveTo(-300,H+200);for(let x=-300;x<=W+300;x+=40)c.lineTo(x,y+9*sin((x+px)*.006));c.lineTo(W+300,H+200);c.fill();const G=cached('gr'+m,2600,120,()=>{for(let i=0;i<620;i++){const x=R(i)*2600,h=16+R(i,2)*42;path(null,`M${x} 120 q ${-6+12*R(i,3)} ${-h*.6} ${-12+24*R(i,4)} ${-h}`,i%3?M.near:M.mid,3);}});c.drawImage(G,-340-((px)%300),y-86);}
function water(m,y,t,h=H-y+200){const M=MOOD[m];c.fillStyle=lin(0,y,0,y+h*.8,...M.water);c.fillRect(-300,y,W+600,h);for(let i=0;i<70;i++){const d=R(i,2),yy=y+8+d*d*(h-30),w=(40+150*R(i,3))*(.4+d),x=((R(i)*2600+t*(12+36*d)*(i%2?1:-1))%2600+2600)%2600-340;c.globalAlpha=(.14+.3*R(i,4))*(.55+.45*sin(t*2+i));c.fillStyle='#fff';c.beginPath();c.ellipse(x,yy,w,1.6+3*d,0,0,TAU);c.fill();}c.globalAlpha=1;}
function glint(m,x,y,t){for(let i=0;i<24;i++){const d=i/24;c.globalAlpha=.55*(1-d*.6)*(.5+.5*sin(t*3+i*1.7));const w=(30+90*d)*(.7+.3*sin(t*2+i));ell(x+10*sin(t*1.6+i),y+8+i*13,w,3.4,MOOD[m].sun);}c.globalAlpha=1;}
function hut(x,y,s,m,o={}){const L=cached('hut'+m+(o.k||0),620,480,()=>{const nt=m==='night'||m==='dusk';const wall=nt?['#8a5a52','#4d2f45']:['#e7b27a','#b9783f'];c.fillStyle=lin(0,230,0,460,...wall);c.fillRect(110,220,400,230);c.fillStyle=nt?'#3a2036':'#8a5128';c.fillRect(90,440,440,24);
  c.fillStyle=nt?'#2a1428':'#5d3018';c.fillRect(270,290,84,155);c.fillStyle=nt?'#ffcf6a':'#7a4522';c.beginPath();c.roundRect(150,290,74,74,6);c.fill();c.beginPath();c.roundRect(400,290,74,74,6);c.fill();c.strokeStyle=nt?'#5b2f2f':'#4e2914';c.lineWidth=6;for(const q of[150,400]){c.strokeRect(q,290,74,74);c.beginPath();c.moveTo(q+37,290);c.lineTo(q+37,364);c.moveTo(q,327);c.lineTo(q+74,327);c.stroke();}
  c.fillStyle=lin(0,40,0,240,...(nt?['#a0705a','#55334a']:['#e8bd62','#a8742f']));c.beginPath();c.moveTo(30,250);c.quadraticCurveTo(110,90,310,44);c.quadraticCurveTo(510,90,590,250);c.quadraticCurveTo(310,205,30,250);c.fill();c.strokeStyle='rgba(70,35,10,.28)';c.lineWidth=3;for(let i=0;i<34;i++){const a=i/33;c.beginPath();c.moveTo(310+(a-.5)*60,54);c.quadraticCurveTo(310+(a-.5)*330,130,40+a*540,246-34*sin(a*PI));c.stroke();}
  c.fillStyle=nt?'#e9c7a0':'#fff6e2';for(let i=0;i<9;i++){at(132+i*46,425,()=>{for(let k=0;k<6;k++)ell(cos(k*PI/3)*8,sin(k*PI/3)*8,5,5);ell(0,0,4,4,nt?'#d64a4a':'#c92a2a');c.fillStyle=nt?'#e9c7a0':'#fff6e2';});}});c.drawImage(L,x-310*s,y-462*s,620*s,480*s);}
function banyan(m,kind){return cached('ban'+m+kind,1500,900,()=>{const nt=m==='night'||m==='dusk';const bk=nt?['#3b2438','#1f1226']:['#7b4d2c','#4c2c18'];c.fillStyle=lin(0,300,300,900,...bk);
  c.beginPath();c.moveTo(60,900);c.quadraticCurveTo(170,700,150,470);c.quadraticCurveTo(140,320,60,240);c.lineTo(130,210);c.quadraticCurveTo(230,300,300,225);c.quadraticCurveTo(700,120,1330,190);c.lineTo(1340,212);c.quadraticCurveTo(760,190,370,310);c.quadraticCurveTo(300,470,330,650);c.quadraticCurveTo(345,800,440,900);c.fill();
  c.strokeStyle='rgba(0,0,0,.18)';c.lineWidth=5;for(let i=0;i<8;i++){c.beginPath();c.moveTo(120+i*36,890);c.quadraticCurveTo(190+i*12,650,180+i*16,430);c.stroke();}
  const lf=nt?['#23315a','#2f4272','#1a2347']:['#3f8a3c','#5ca746','#2d6e35'];const fl=kind==='red'?['#e8321f','#ff5a36','#c4171c']:['#ffd34d','#ffb42e','#fff0a0'];
  for(let i=0;i<1500;i++){const u=R(i),x=u*1500,y=30+R(i,2)*210+60*sin(u*7)-50*sin(u*PI);if(x>1330&&R(i,9)<(x-1330)/130||x>1455)continue;ell(x,y,10+17*R(i,3),6+8*R(i,4),lf[i%3],R(i,5)*3);}
  for(let i=0;i<620;i++){const u=R(i,11),x=u*1500,y=30+R(i,12)*225+60*sin(u*7)-50*sin(u*PI);if(x>1330&&R(i,9)<(x-1330)/130||x>1455)continue;ell(x,y,7+9*R(i,13),6+7*R(i,14),fl[i%3],R(i,5)*3);}});}
function kash(x,y,s,t,n=14,seed=0,col='#fffaf0'){for(let i=0;i<n;i++){const px=x+(i-n/2)*26*s+R(i,seed)*20,h=(150+120*R(i,seed+1))*s,b=sin(t*1.5+px*.006)*28*s+14*s;path(null,`M${px} ${y} Q ${px} ${y-h*.6} ${px+b} ${y-h}`,'#7d9a55',3*s);at(px+b,y-h,()=>{for(let k=0;k<7;k++)ell(0-k*1.5,k*9-6,4+k*1.3,9,k%2?col:'#f1e3cf',.3);},s,b*.012);}}
function boat(x,y,s,t,o={}){at(x,y+5*sin(t*1.4),()=>{const d=o.dark?'#22132c':'#5b2f1a';if(o.hood!==0){c.fillStyle=lin(0,-120,0,0,o.dark?'#3b2440':'#d9a550',o.dark?'#22132c':'#8d5a25');c.beginPath();c.moveTo(-95,-8);c.quadraticCurveTo(-90,-120,10,-122);c.quadraticCurveTo(105,-118,108,-8);c.fill();c.strokeStyle='rgba(50,20,5,.35)';c.lineWidth=4;for(let i=0;i<8;i++){c.beginPath();c.moveTo(-80+i*24,-10);c.quadraticCurveTo(-70+i*22,-90,-40+i*14,-118);c.stroke();}}
  if(o.on)o.on();c.fillStyle=lin(0,-20,0,60,d,'#2b130a');c.beginPath();c.moveTo(-330,-62);c.quadraticCurveTo(-190,6,0,4);c.quadraticCurveTo(190,6,340,-74);c.quadraticCurveTo(230,58,0,60);c.quadraticCurveTo(-230,58,-330,-62);c.fill();path(null,'M-318 -52 Q -180 18 0 18 Q 180 18 326 -62','#e8b64c',5);for(let i=0;i<13;i++)ell(-190+i*32,34-abs(i-6)*1.4,5,5,i%2?'#d7352b':'#f3d38a');},s,.018*sin(t*1.1));}
function string(x0,y0,x1,y1,sag,n,t,fn){for(let i=0;i<=n;i++){const u=i/n,x=lerp(x0,x1,u),y=lerp(y0,y1,u)+sag*4*u*(1-u);fn(x,y,i,u);}c.beginPath();c.moveTo(x0,y0);c.quadraticCurveTo((x0+x1)/2,(y0+y1)/2+sag*2,x1,y1);c.strokeStyle='rgba(40,20,20,.55)';c.lineWidth=3;c.stroke();}
function bunting(x0,y0,x1,y1,sag,n,t){const C=['#d7263d','#f7b32b','#1b998b','#f46036','#2e5fa8'];string(x0,y0,x1,y1,sag,n,t,(x,y,i)=>at(x,y,()=>{c.fillStyle=C[i%5];c.beginPath();c.moveTo(-18,0);c.lineTo(18,0);c.lineTo(0,38);c.fill();},1,.18*sin(t*3+i*.8)));}
function lights(x0,y0,x1,y1,sag,n,t){string(x0,y0,x1,y1,sag,n,t,(x,y,i)=>{const a=.6+.4*sin(t*4+i*2.4);c.globalAlpha=a*.6;c.fillStyle=rad(x,y+10,34,'rgba(255,210,110,.9)','rgba(255,180,60,0)');c.fillRect(x-36,y-26,72,72);c.globalAlpha=1;ell(x,y+10,6,8,'#ffe9a8');});}
function lantern(x,y,s,t,i=0,col='#d7263d'){at(x,y,()=>{c.fillStyle=rad(0,60,150,'rgba(255,190,90,.55)','rgba(255,170,60,0)');c.fillRect(-150,-90,300,300);path(null,'M0 -40 L0 14','#40202a',3);c.fillStyle=lin(-40,0,40,0,col,'#ffb35c',col);c.beginPath();c.ellipse(0,58,44,48,0,0,TAU);c.fill();c.strokeStyle='rgba(90,10,10,.4)';c.lineWidth=2;for(let k=-2;k<3;k++){c.beginPath();c.ellipse(0,58,abs(k)*18+1,48,0,0,TAU);c.stroke();}c.fillStyle='#f0c04a';c.fillRect(-20,8,40,8);c.fillRect(-20,100,40,8);for(let k=0;k<5;k++)path(null,`M${-12+k*6} 108 q ${4*sin(t*3+k)} 16 0 32`,'#f0c04a',2);},s,.12*sin(t*1.7+i));}

/* ---------- flowers and small life ---------- */
function flower(x,y,r,col,core='#ffd24a',n=5,rot=0){at(x,y,()=>{for(let i=0;i<n;i++){c.save();c.rotate(i*TAU/n);c.fillStyle=lin(0,0,0,-r,col[1],col[0]);c.beginPath();c.moveTo(0,0);c.bezierCurveTo(-r*.75,-r*.35,-r*.5,-r*1.1,0,-r);c.bezierCurveTo(r*.5,-r*1.1,r*.75,-r*.35,0,0);c.fill();c.restore();}ell(0,0,r*.2,r*.2,core);},1,rot);}
const PINK=['#ff6fa3','#c41f63'],ROSE=['#ff4b4b','#a80f22'],LILAC=['#d58bff','#7e35b8'],WHITE=['#ffffff','#f2d7e2'],MARI=['#ffb01f','#e36a00'];
function leaf(x,y,L,a,col='#3f8a3c'){at(x,y,()=>{c.fillStyle=lin(0,0,L,0,col,'#7dbb55');c.beginPath();c.moveTo(0,0);c.quadraticCurveTo(L*.45,-L*.24,L,0);c.quadraticCurveTo(L*.45,L*.24,0,0);c.fill();path(null,`M4 0 L${L*.9} 0`,'rgba(20,60,20,.4)',2);},1,a);}
function petals(t,n,cols,o={}){for(let i=0;i<n;i++){const sp=50+70*R(i,2),y=((R(i)*1300+t*sp)%1300)-110,x=((R(i,3)*2200+t*(o.wind??40)*(1+R(i,5))+60*sin(t*1.2+i))%2200+2200)%2200-140;const s=9+13*R(i,6);at(x,y,()=>{c.globalAlpha=.9;ell(0,0,s,s*.55*abs(cos(t*2+i))+2,cols[i%cols.length]);},1,t*(1+R(i,7))+i);}c.globalAlpha=1;}
function sparkle(x,y,r,a,col='#fff7c9'){c.globalAlpha=clamp(a);at(x,y,()=>{c.fillStyle=col;c.beginPath();for(let i=0;i<8;i++){const q=i%2?r*.16:r;c.lineTo(cos(i*PI/4)*q,sin(i*PI/4)*q);}c.fill();});c.globalAlpha=1;}
function sparkles(t,n,x,y,w,h,r=22){for(let i=0;i<n;i++){const p=(t*.9+R(i,4))%1,k=floor(t*.9+R(i,4));sparkle(x+R(i+k*7,1)*w,y+R(i+k*7,2)*h,r*(.5+R(i,3))*sin(p*PI),sin(p*PI));}}
function fireflies(t,n){for(let i=0;i<n;i++){const x=R(i)*W+90*sin(t*.5+i),y=380+R(i,2)*480+60*cos(t*.7+i*2),a=.3+.7*max(0,sin(t*1.7+i*1.9));c.globalAlpha=a;c.fillStyle=rad(x,y,26,'rgba(230,255,140,.95)','rgba(200,255,90,0)');c.fillRect(x-26,y-26,52,52);}c.globalAlpha=1;}
function heart(x,y,r,col,a=1){c.globalAlpha=a;at(x,y,()=>path(col,'M0 30 C -60 -10 -34 -52 0 -22 C 34 -52 60 -10 0 30Z'),r/30);c.globalAlpha=1;}
function hearts(t,n,x,y,spread=200){for(let i=0;i<n;i++){const p=(t*.32+R(i))%1;heart(x+(R(i,2)-.5)*spread+22*sin(t*2+i*2),y-p*360,12+16*R(i,3),['#ff4b6b','#ff8aa0','#ffd0d8'][i%3],sin(p*PI)*.95);}}
function note(x,y,s,a,k,col='#fff3c4'){c.globalAlpha=a;at(x,y,()=>{ell(0,0,13,10,col,-.4);path(null,k%2?'M11 -2 L11 -56 Q 36 -46 30 -22':'M11 -2 L11 -54 L46 -62 L46 -12',col,6);if(!(k%2))ell(35,-10,13,10,col,-.4);},s,.15*sin(k));c.globalAlpha=1;}
function bee(x,y,s,t,dir=1){at(x,y,()=>{c.globalAlpha=.6;const f=abs(sin(t*50));ell(-4,-22,12,20*f+6,'#eaf7ff',-.5);ell(12,-22,12,20*f+6,'#eaf7ff',.4);c.globalAlpha=1;ell(0,0,27,18,'#f8b818');c.fillStyle='#33200f';for(const q of[-10,2,14]){c.beginPath();c.ellipse(q,0,4,16-abs(q-2)*.35,0,0,TAU);c.fill();}ell(25,-2,11,11,'#33200f');ell(28,-5,3.4,3.4,'#fff');path(null,'M30 -11 q 8 -10 14 -8 M27 -12 q 2 -12 8 -14','#33200f',2.4);},s*dir,0,s);}
function bird(x,y,s,t,open){at(x,y,()=>{ // bou kotha kao, the Indian cuckoo
  path('#4b5a6e','M-190 66 L-60 6 L-40 40 L-176 92Z');for(let i=0;i<4;i++)path(null,`M${-170+i*26} ${64-i*11} l10 20`,'#e8edf2',5);
  c.fillStyle=lin(0,-50,0,80,'#7d90a8','#5c6e86');c.beginPath();c.moveTo(-90,24);c.quadraticCurveTo(-40,-66,60,-66);c.quadraticCurveTo(130,-60,122,0);c.quadraticCurveTo(90,92,0,82);c.quadraticCurveTo(-64,72,-90,24);c.fill();
  c.save();c.beginPath();c.moveTo(-40,60);c.quadraticCurveTo(50,20,118,6);c.quadraticCurveTo(90,92,0,82);c.closePath();c.fillStyle='#f6f1e6';c.fill();c.clip();for(let i=0;i<5;i++)path(null,`M${-46+i*4} ${46+i*11} Q 40 ${26+i*13} 130 ${4+i*14}`,'#59402e',5);c.restore();
  ell(88,-52,50,46,'#8da0b6');const wf=.12*sin(t*5);at(-6,-8,()=>path('#4b5a6e','M30 -34 Q -30 -30 -96 40 Q -20 62 44 16Z','#3a4757',3),1,wf);
  ell(104,-60,13,13,'#f6c945');ell(106,-60,7,7,'#111');ell(109,-63,2.6,2.6,'#fff');const o=open*14;path('#e8a13a',`M130 -56 L184 ${-52-o} L136 -46Z`);path('#c47d22',`M130 -48 L176 ${-44+o} L132 -36Z`);path(null,'M10 80 l-4 28 M36 80 l2 28','#e8a13a',7);},s);}

/* ---------- people ---------- */
const SARI={red:['#e02b36','#9c1024','#ffd24a'],yellow:['#ffc52e','#d98400','#c3122b'],green:['#1f9d63','#0c5d3d','#ffd24a'],blue:['#2a62c9','#132f7a','#ffd24a'],white:['#fff8ec','#e5cfb8','#d3182c'],purple:['#9b36c4','#541378','#ffd24a']};
function eye(x,y,o,side){/* drawn people removed: MashMusic uses picture characters only */}
function face(o={}){/* drawn people removed: MashMusic uses picture characters only */}
function jhumka(x,y,t,s=1){/* drawn people removed: MashMusic uses picture characters only */}
function headF(t,o={}){/* drawn people removed: MashMusic uses picture characters only */}
function headM(t,o={}){/* drawn people removed: MashMusic uses picture characters only */}
function comb(s=1){at(0,0,()=>{const g=lin(-110,-60,110,60,'#ff5a4a','#c8102e','#ff7a5a');path(g,'M-120 0 C -120 -96 120 -96 120 0 L120 22 L-120 22Z');for(let i=0;i<15;i++){c.fillStyle=g;c.beginPath();c.roundRect(-118+i*16.4,16,8,98-abs(i-7)*2,4);c.fill();}path(null,'M-100 -6 C -96 -70 96 -70 100 -6','#ffd24a',5);for(let i=0;i<7;i++){const a=PI+(i+.5)*PI/7;ell(cos(a)*76,-4+sin(a)*42,8,8,'#ffd24a');ell(cos(a)*76,-4+sin(a)*42,4,4,'#fff');}flower(0,-22,24,['#ffe9a0','#f7b32b'],'#c8102e',6);},s);}
function bow(s=1,t=0){at(0,0,()=>{const g=lin(-90,0,90,0,'#ff4a55','#b30d22','#ff4a55');for(const q of[-1,1]){path(g,`M0 0 C ${q*40} -70 ${q*130} -60 ${q*110} 0 C ${q*130} 56 ${q*40} 56 0 0Z`);path(null,`M${q*16} 0 Q ${q*56} -14 ${q*92} -8`,'rgba(110,0,20,.5)',4);path(g,`M${q*4} 6 Q ${q*30} 80 ${q*(56+8*sin(t*2.4))} 150 l${-q*28} -4 Q ${q*14} 80 ${-q*4} 8Z`);}ell(0,0,20,24,'#d3182c');},s);}
function motif(n,x0,y0,x1,y1,col,r=5){for(let i=0;i<n;i++)ell(lerp(x0,x1,R(i,21)),lerp(y0,y1,R(i,22)),r,r,col);}
function necklace(y,w,n,big){/* drawn people removed: MashMusic uses picture characters only */}
function bangles(x,y,a,n=5,w=17,cols=['#d3182c','#ffd24a','#1f9d63']){/* drawn people removed: MashMusic uses picture characters only */}
function hand(x,y,a,s=1,alta=1){/* drawn people removed: MashMusic uses picture characters only */}
function bustF(t,o={}){/* drawn people removed: MashMusic uses picture characters only */}
function bustM(t,o={}){/* drawn people removed: MashMusic uses picture characters only */}
function sitGirl(t,o={}){/* drawn people removed: MashMusic uses picture characters only */}
function standGirl(t,o={}){/* drawn people removed: MashMusic uses picture characters only */}
function standMan(t,o={}){/* drawn people removed: MashMusic uses picture characters only */}
function backHead(t,o={}){/* drawn people removed: MashMusic uses picture characters only */}
