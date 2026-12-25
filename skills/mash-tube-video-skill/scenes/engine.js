/* Karaoke engine: picks the shot, draws it, then the lyric panel with a letter-accurate colour sweep. */
let J,shots,pages;const imgs={};
const other=(()=>{const o=document.createElement('canvas');o.width=W;o.height=H;return o;})();
async function init(d){J=d;shots=d.shots;const S=d.style||{};
  await Promise.all(['700 60px BD','400 60px GL'].map(f=>document.fonts.load(f,'দোলabc')));
  for(const s of shots)if(s.image&&!imgs[s.image]){const i=new Image();i.src=s.image;await i.decode();imgs[s.image]=i;}
  await livingInit(d.pictures);
  c=document.getElementById('k').getContext('2d');layout();return shots.length;}
function layout(){ // two lines on screen, like a studio karaoke track; the pair stays put while it is sung
  const L=J.lines;pages=[];const m=document.createElement('canvas').getContext('2d');const fam=(J.style&&J.style.font)||'BD';
  L.forEach((l,i)=>{let fs=92;m.font=`800 ${fs}px ${fam}`;const w=m.measureText(l.text).width;if(w>1560)fs=fs*1560/w;m.font=`800 ${fs}px ${fam}`;l.fs=fs;l.w=m.measureText(l.text).width;
    let pos=0;l.words.forEach((q,k)=>{pos=l.text.indexOf(q.text,pos);q.x0=m.measureText(l.text.slice(0,pos)).width;pos+=q.text.length;q.x1=m.measureText(l.text.slice(0,pos)).width;});l.row=0;});
  let i=0;while(i<L.length){const p=[L[i]];if(i+1<L.length&&L[i+1].start-L[i].end<3)p.push(L[i+1]);p.forEach((l,k)=>l.row=k);const prev=pages[pages.length-1];const lead=J.beat*4;
    const a=prev?max(prev.b,p[0].start-lead):max(0,p[0].start-lead);pages.push({a,s:p[0].start,b:p[p.length-1].end+.25,L:p,gap:!prev||p[0].start-prev.e>3,e:p[p.length-1].end});
    if(prev&&prev.b>p[0].start-.12)prev.b=p[0].start-.12;pages[pages.length-1].a=prev?max(prev.b,p[0].start-lead):a;i+=p.length;}
  for(let k=1;k<pages.length;k++)if(!pages[k].gap){pages[k].a=max(pages[k-1].e-.02,pages[k].s-.9);pages[k-1].b=pages[k].a;}}
function sweepX(l,t){let x=0;for(const w of l.words){if(t>=w.end){x=w.x1;continue;}if(t>=w.start){x=lerp(w.x0,w.x1,(t-w.start)/max(.05,w.end-w.start));}break;}return x;}
const roman=l=>l.roman||'';
function panel(t){const P=pages.find(p=>t>=p.a&&t<p.b);const near=pages.some(p=>t>p.a-.4&&t<p.b+.4);let k=0;for(const p of pages){k=max(k,min(ease((t-p.a+.4)/.4),ease((p.b+.4-t)/.4)));}
  if(k>0){const y=764+330*(1-k);c.save();c.shadowColor='rgba(0,0,0,.45)';c.shadowBlur=36;c.fillStyle='rgba(255,250,238,.95)';c.beginPath();c.roundRect(110,y,1700,290,30);c.fill();c.restore();
    c.strokeStyle='#c8102e';c.lineWidth=5;c.beginPath();c.roundRect(122,y+12,1676,266,22);c.stroke();c.setLineDash([16,12]);c.strokeStyle='#e0962a';c.lineWidth=4;c.beginPath();c.roundRect(133,y+23,1654,244,16);c.stroke();c.setLineDash([]);
    for(const[qx,qy]of[[122,y+12],[1798,y+12],[122,y+278],[1798,y+278]]){flower(qx,qy,30,ROSE,'#ffd24a',8,.2);ell(qx,qy,8,8,'#fff');}
    if(P)for(const l of P.L){const one=P.L.length<2;const by=y+(one?176:l.row?242:122);const x0=W/2-l.w/2;const pop=ease((t-P.a)/.22);c.save();c.globalAlpha=pop;c.translate(0,14*(1-pop));const fam=(J.style&&J.style.font)||'BD';c.font=`800 ${l.fs}px ${fam}`;c.textBaseline='alphabetic';c.textAlign='left';const x=sweepX(l,t);
      const done=t>l.end;c.fillStyle='#1d1416';c.fillText(l.text,x0,by);
      if(x>0){c.save();c.beginPath();c.rect(x0-30,by-150,x+30,210);c.clip();c.lineJoin='round';c.strokeStyle='#fff';c.lineWidth=10;c.strokeText(l.text,x0,by);c.fillStyle=lin(0,by-80,0,by+10,'#ff3344','#c00e26');c.fillText(l.text,x0,by);c.restore();
        if(!done){const w=l.words.find(q=>t>=q.start&&t<q.end);if(w){const bx=x0+x,yy=by-l.fs*.86-16*abs(sin((t-w.start)*7));ell(bx,yy,10,10,'#f7a21b');ell(bx-3,yy-3,3,3,'#fff8d8');}}}
      c.restore();}
    if(P&&P.gap&&t<P.s&&t>P.s-J.beat*4){const n=(P.s-t)/J.beat;for(let i=0;i<4;i++){const on=n<4-i;at(850+i*74,y-40,()=>{ell(0,0,25,25,'rgba(30,10,20,.55)');flower(0,0,on?25:12,on?ROSE:WHITE,'#ffd24a',6,t);});}}
  }else{const nx=pages.find(p=>p.a>t);if(nx&&nx.a-t>1.2&&t>J.titleEnd){const a=min(1,(nx.a-t-1.2)*2,(t-J.titleEnd)*2);c.globalAlpha=clamp(a);c.fillStyle='rgba(20,8,20,.62)';c.beginPath();c.roundRect(660,922,600,84,42);c.fill();c.font='700 44px BD';c.textAlign='center';c.fillStyle='#ffe9b8';c.fillText(J.interlude||'♪ বাজনা ♪',960,968+10);const prev=[...pages].reverse().find(p=>p.b<t);const s0=prev?prev.b:J.titleEnd;c.fillStyle='rgba(255,255,255,.25)';c.fillRect(710,992,500,5);c.fillStyle='#ff4b5a';c.fillRect(710,992,500*clamp((t-s0)/(nx.a-s0)),5);c.globalAlpha=1;}}}
function brand(t){c.textAlign='right';c.font='700 30px BD';c.fillStyle='rgba(0,0,0,.45)';c.fillText(J.brand,1868,56);c.fillStyle='rgba(255,255,255,.92)';c.fillText(J.brand,1866,54);}
function big(txt,x,y,fs,font,f,k,st='#5a0d20',lw=22){c.save();c.translate(x,y);c.scale(k,k);c.font=font.replace('$',fs);c.textAlign='center';c.lineJoin='round';c.strokeStyle=st;c.lineWidth=lw;c.strokeText(txt,0,0);c.fillStyle=f;c.fillText(txt,0,0);c.restore();}
function title(t){const e=J.titleEnd;if(t<e+.6){const a=clamp((e+.6-t)/.6);c.globalAlpha=a;const k=back((t-.6)/.9);if(t>.6){c.save();c.translate(0,-60*(1-a));big(J.title,960,400+8*sin(t*2),210,'400 $px GL',lin(0,-170,0,30,'#fff6c8','#ffc23a','#ff7a2e'),max(.01,k));if(t>1.6)big(J.subtitle,960,560,64,'800 $px BD','#fff',back((t-1.6)/.7),'#5a0d20',14);if(t>2.4&&J.facts)big(J.facts,960,650,40,'700 $px BD','#ffe9b8',back((t-2.4)/.7),'#5a0d20',10);c.restore();}c.globalAlpha=1;}
  const end=J.duration-J.outro;if(t>end){const u=clamp((t-end)/1);big(J.thanks,960,430,130,'400 $px GL',lin(0,-110,0,20,'#fff6c8','#ffc23a'),max(.01,back(u)));big(J.brand,960,560,58,'800 $px BD','#fff',max(.01,back((t-end-.7)/1)),'#5a0d20',14);}}
function shot(s,t,canvas){const p=c;if(canvas)c=canvas.getContext('2d');c.save();c.setTransform(1,0,0,1,0,0);const l=t-s.start,u=clamp(l/(s.end-s.start));const D={mood:s.mood,v:s.v||0,b:(t-J.first)/J.beat,l,img:s.image&&imgs[s.image]};if(s.picture&&LV.pics[s.picture])living(s.picture,s.scene,t,u,D);else SC[s.scene](t,u,D);c.restore();if(canvas)c=p;}
function frame(t){let i=0;while(i<shots.length-1&&t>=shots[i+1].start)i++;const s=shots[i],l=t-s.start,x=.34;c.setTransform(1,0,0,1,0,0);
  if(i>0&&l<x){shot(shots[i-1],t);shot(s,t,other);const k=ease(l/x);c.save();const m=i%3;c.beginPath();if(m===0){c.arc(960,480,k*1250,0,TAU);}else if(m===1){const e=k*2500-300;c.moveTo(-10,-10);c.lineTo(e+300,-10);c.lineTo(e,H+10);c.lineTo(-10,H+10);}else{const e=W-(k*2500-300);c.moveTo(W+10,-10);c.lineTo(e-300,-10);c.lineTo(e,H+10);c.lineTo(W+10,H+10);}c.closePath();c.clip();c.drawImage(other,0,0);c.restore();
    if(m){const e=m===1?k*2500-300:W-(k*2500-300);for(let q=0;q<14;q++){const yy=q*84,ex=e+(m===1?1:-1)*(300-yy*.277);flower(ex+20*R(q),yy,34+20*R(q,2),q%2?ROSE:MARI,'#ffd24a',6,t*4+q);}}else for(let q=0;q<22;q++){const a=q*TAU/22+t;flower(960+cos(a)*k*1250,480+sin(a)*k*1250,40,q%2?ROSE:MARI,'#ffd24a',6,t*4);}}
  else shot(s,t);
  c.drawImage(cached('vig',W,H,()=>{c.fillStyle=(()=>{const g=c.createRadialGradient(960,480,560,960,540,1260);g.addColorStop(0,'rgba(20,0,20,0)');g.addColorStop(1,'rgba(20,0,20,.5)');return g;})();c.fillRect(0,0,W,H);}),0,0);
  panel(t);title(t);brand(t);
  const f=max(1-t/.6,(t-(J.duration-1.2))/1.2);if(f>0){c.globalAlpha=clamp(f);c.fillStyle='#000';c.fillRect(0,0,W,H);c.globalAlpha=1;}}
function shotJpeg(t,q=.92){frame(t);return document.getElementById('k').toDataURL('image/jpeg',q);}
