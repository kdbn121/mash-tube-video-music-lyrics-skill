/* Film engine: picks the shot, draws it, then the lyrics on top of the picture (lyrics.js). Wide 1920x1080 or tall 1080x1920. */
let J,shots;const imgs={};
const canvasOf=(w,h)=>{const o=document.createElement('canvas');o.width=w;o.height=h;return o;};
const other=canvasOf(W,H),stage=canvasOf(W,H);let screen_;
async function init(d){J=d;shots=d.shots;LK=LOOKS[d.format||'wide'];const k=document.getElementById('k');k.width=LK.w;k.height=LK.h;
  await Promise.all(['700 60px BD','800 60px BD','400 60px GL'].map(f=>document.fonts.load(f,'দোলabc')));
  for(const s of shots)if(s.image&&!imgs[s.image]){const i=new Image();i.src=s.image;await i.decode();imgs[s.image]=i;}
  await livingInit(d.pictures);soundInit(d.sound);screen_=c=k.getContext('2d');c.imageSmoothingQuality='high';lyricLayout();return shots.length;}
const at_=t=>{let i=0;while(i<shots.length-1&&t>=shots[i+1].start)i++;return i;};
const DISS=.24; // seconds two shots share
function between(t,f){const i=at_(t),v=f(shots[i],t);return i&&t-shots[i].start<DISS?lerp(f(shots[i-1],t),v,ease((t-shots[i].start)/DISS)):v;}
const brightness=t=>between(t,s=>s.picture&&LV.pics[s.picture]?(LV.pics[s.picture].lum??.5):s.mood==='night'?.2:.55);
function big(txt,x,y,fs,font,f,k,st='rgba(58,24,6,.92)',lw=20){c.save();c.translate(x,y);c.scale(k,k);c.font=font.replace('$',fs);c.textAlign='center';c.lineJoin='round';c.strokeStyle=st;c.lineWidth=lw;c.strokeText(txt,0,0);c.fillStyle=f;c.fillText(txt,0,0);c.restore();}
function title(t){const e=J.titleEnd;if(t<e+.6){const a=clamp((e+.6-t)/.6);c.globalAlpha=a;const k=back((t-.6)/.9);if(t>.6){c.save();c.translate(0,-60*(1-a));big(J.title,960,400+8*sin(t*2),210,'400 $px GL',lin(0,-170,0,30,'#fff6c8','#ffc23a','#ff7a2e'),max(.01,k));if(t>1.6)big(J.subtitle,960,560,64,'800 $px BD','#fff',back((t-1.6)/.7),'rgba(58,24,6,.9)',14);if(t>2.4&&J.facts)big(J.facts,960,650,40,'700 $px BD','#ffe9b8',back((t-2.4)/.7),'rgba(58,24,6,.9)',10);c.restore();}c.globalAlpha=1;}
  const end=J.duration-J.outro;if(t>end){const u=clamp((t-end)/1);big(J.thanks,960,430,130,'400 $px GL',lin(0,-110,0,20,'#fff6c8','#ffc23a'),max(.01,back(u)));big(J.brand,960,560,58,'800 $px BD','#fff',max(.01,back((t-end-.7)/1)),'rgba(58,24,6,.9)',14);if(J.cta)big(J.cta,960,650,42,'700 $px BD','#ffe9b8',max(.01,back((t-end-1.3)/1)),'rgba(58,24,6,.9)',10);}}
function shot(s,t,canvas){const p=c;if(canvas)c=canvas.getContext('2d');c.save();c.setTransform(1,0,0,1,0,0);const l=t-s.start,u=clamp(l/(s.end-s.start));const D={mood:s.mood,v:s.v||0,size:s.size,b:(t-J.first)/J.beat,l,img:s.image&&imgs[s.image]};if(s.picture&&LV.pics[s.picture])living(s.picture,s.scene,t,u,D);else SC[s.scene](t,u,D);c.restore();if(canvas)c=p;}
function cutTo(i,t){ // a new part of the song opens with flowers; inside a part shots melt into each other
  const s=shots[i],l=t-s.start;shot(shots[i-1],t);shot(s,t,other);const k=ease(l/DISS);
  if(!s.turn){c.globalAlpha=k;c.drawImage(other,0,0);c.globalAlpha=1;return;}
  c.save();c.beginPath();c.arc(960,480,max(1,k*1250),0,TAU);c.clip();c.drawImage(other,0,0);c.restore();for(let q=0;q<22;q++){const a=q*TAU/22+t;flower(960+cos(a)*k*1250,480+sin(a)*k*1250,40,q%2?ROSE:MARI,'#ffd24a',6,t*4);}}
const TINT={warm:'rgba(255,168,84,.30)',cool:'rgba(96,150,255,.26)',rose:'rgba(255,120,150,.24)',film:'rgba(210,180,130,.34)'};
function picture(t){const i=at_(t);c.setTransform(1,0,0,1,0,0);if(i&&t-shots[i].start<DISS)cutTo(i,t);else shot(shots[i],t);
  if(TINT[J.look]){c.save();c.globalCompositeOperation='soft-light';c.fillStyle=TINT[J.look];c.fillRect(0,0,W,H);c.restore();}
  c.drawImage(cached('vig',W,H,()=>{c.fillStyle=(()=>{const g=c.createRadialGradient(960,480,560,960,540,1260);g.addColorStop(0,'rgba(20,0,20,0)');g.addColorStop(1,'rgba(20,0,20,.5)');return g;})();c.fillRect(0,0,W,H);}),0,0);}
function centre(s,t){const u=clamp((t-s.start)/(s.end-s.start));return s.picture&&LV.pics[s.picture]?faceX(s.picture,s.scene,u,s):960;}
function backdrop(t){c=screen_;if(LK===LOOKS.wide){picture(t);return;}
  c=stage.getContext('2d');picture(t);c=screen_;c.setTransform(1,0,0,1,0,0);const w=W*H/LK.h*(LK.w/W)*1,cw=H*LK.w/LK.h,x=clamp(between(t,(s,t)=>centre(s,t))-cw/2,0,W-cw);c.drawImage(stage,x,0,cw,H,0,0,LK.w,LK.h);}
function frame(t){backdrop(t);const A=J.clip?J.clip[0]:0,B=J.clip?J.clip[1]:J.duration;light(t);shade(t);
  const show=LK===LOOKS.tall?1:min(clamp((t-1)/1.5),clamp((B-t-.8)/1));spectrum(t,show);progress(t);lyrics(t);if(LK===LOOKS.wide){interlude(t);title(t);}badge(t);
  const f=max(1-(t-A)/.6,(t-(B-1.2))/1.2);if(f>0){c.globalAlpha=clamp(f);c.fillStyle='#000';c.fillRect(0,0,LK.w,LK.h);c.globalAlpha=1;}}
function interlude(t){if(blocks.some(b=>t>=b.a&&t<b.b))return;const n=blocks.find(b=>b.a>t),p=[...blocks].reverse().find(b=>b.b<=t);if(!n||!p&&t<J.titleEnd+1)return;const a0=p?p.b:J.titleEnd;if(t<a0+.4||n.a-a0<4)return;const a=min(ease((t-a0-.4)/.8),ease((n.a-t)/.6));if(a<=0)return;c.save();c.globalAlpha=a*.92;c.font='700 44px BD';c.textAlign='center';c.shadowColor='rgba(0,0,0,.9)';c.shadowBlur=18;c.fillStyle='#ffe9b8';c.fillText(J.interlude||'♪ বাজনা ♪',960,900);c.restore();}
function shotJpeg(t,q=.92){frame(t);return document.getElementById('k').toDataURL('image/jpeg',q);}
/* how clearly the active line stands out from what is behind it (WCAG ratio, 3 is enough for large text) */
function contrast(t){backdrop(t);light(t);shade(t);const y=round_(LK.y[1]-LK.fs*.8),h=round_(LK.fs*.95),d=c.getImageData(round_(LK.w*.14),y,round_(LK.w*.72),h).data,L=[],f=v=>{v/=255;return v<=.04045?v/12.92:Math.pow((v+.055)/1.055,2.4);};for(let i=0;i<d.length;i+=4*37)L.push(.2126*f(d[i])+.7152*f(d[i+1])+.0722*f(d[i+2]));L.sort((a,b)=>a-b);const w=L[floor(L.length*.9)];return{white:+(1.01/(w+.05)).toFixed(2),gold:+(.75/(w+.05)).toFixed(2)};}
/* draw every cut and every shot once, small and fast, so a broken scene is found before the long render */
function dry(){let n=0;for(const s of shots)for(const t of[s.start+DISS/2,(s.start+s.end)/2]){if(J.clip&&(t<J.clip[0]||t>J.clip[1]))continue;try{frame(t);n++;}catch(e){throw Error(`scene ${s.scene} at ${t.toFixed(2)} s: ${e.message}`);}}return n;}
const round_=Math.round;
function linesInfo(){return blocks.flatMap(b=>b.L.map(l=>({text:l.text,start:l.start,end:l.end,size:round_(l.fs)})));}
/* cover picture for YouTube, 1280x720 */
function thumb(t){const o=canvasOf(1280,720);c=screen_;LK=LOOKS.wide;picture(t);const g=c.createLinearGradient(0,430,0,1080);g.addColorStop(0,'rgba(10,6,14,0)');g.addColorStop(.6,'rgba(10,6,14,.74)');g.addColorStop(1,'rgba(10,6,14,.9)');c.fillStyle=g;c.fillRect(0,0,W,H);
  let fs=290;c.font=`400 ${fs}px GL`;fs*=min(1,1720/c.measureText(J.title).width);c.save();c.shadowColor='rgba(0,0,0,.9)';c.shadowBlur=40;big(J.title,960,890,fs,'400 $px GL',lin(0,-fs*.8,0,fs*.15,'#fff6c8','#ffcf4a','#ff9a2e'),1,'rgba(48,18,4,.95)',30);c.restore();
  c.font='800 66px BD';c.textAlign='center';c.lineJoin='round';c.strokeStyle='rgba(20,8,4,.9)';c.lineWidth=14;c.strokeText(J.thumbText||J.subtitle,960,1010);c.fillStyle='#fffaf0';c.fillText(J.thumbText||J.subtitle,960,1010);const q=o.getContext('2d');q.imageSmoothingQuality='high';q.drawImage(document.getElementById('k'),0,0,1280,720);return o.toDataURL('image/jpeg',.93);}
