/* Film engine: picks the shot, draws it, then the lyrics on top of the picture (lyrics.js). Wide 1920x1080 or tall 1080x1920. */
let J,shots;const imgs={};
const canvasOf=(w,h)=>{const o=document.createElement('canvas');o.width=w;o.height=h;return o;};
const stage=canvasOf(W,H);let screen_;
async function init(d){J=d;shots=d.shots;LK=LOOKS[d.format||'wide'];const k=document.getElementById('k');k.width=LK.w;k.height=LK.h;
  await Promise.all(['700 60px BD','800 60px BD','400 60px GL'].map(f=>document.fonts.load(f,'দোলabc')));
  for(const s of shots)if(s.image&&!imgs[s.image]){const i=new Image();i.src=s.image;await i.decode();imgs[s.image]=i;}
  await livingInit(d.pictures);soundInit(d.sound);await logoInit(d.logo);screen_=c=k.getContext('2d');c.imageSmoothingQuality='high';lyricLayout();return shots.length;}
/* A finished film as the background (movie.py): the renderer hands over the frame that belongs to each moment. */
let MV=null,MVL=.4;async function movieFrame(d){const i=new Image();i.src=d;await i.decode();MV=i;const o=canvasOf(16,9),q=o.getContext('2d');q.drawImage(i,0,0,16,9);const p=q.getImageData(0,0,16,9).data;let s=0;for(let k=0;k<p.length;k+=4)s+=.3*p[k]+.59*p[k+1]+.11*p[k+2];MVL=s/(p.length/4)/255;}
const at_=t=>{let i=0;while(i<shots.length-1&&t>=shots[i+1].start)i++;return i;};
/* cinema dissolve: shots melt into each other over 1.2 s, less when a shot is short. No wipes, nothing flying. */
const melt=i=>i<1?0:clamp(.3*min(shots[i].end-shots[i].start,shots[i-1].end-shots[i-1].start),.4,1.2);
function between(t,f){const i=at_(t),v=f(shots[i],t),d=melt(i);return i&&t-shots[i].start<d?lerp(f(shots[i-1],t),v,ease((t-shots[i].start)/d)):v;}
const brightness=t=>J.movie?MVL:between(t,s=>s.picture&&LV.pics[s.picture]?(LV.pics[s.picture].lum??.5):s.mood==='night'?.2:.55);
function big(txt,x,y,fs,font,f,k,st='rgba(58,24,6,.92)',lw=20){c.save();c.translate(x,y);c.scale(k,k);c.font=font.replace('$',fs);c.textAlign='center';c.lineJoin='round';c.strokeStyle=st;c.lineWidth=lw;c.strokeText(txt,0,0);c.fillStyle=f;c.fillText(txt,0,0);c.restore();}
function title(t){const e=J.titleEnd,E='rgba(58,24,6,.92)',G=()=>lin(0,-170,0,30,'#fff6c8','#ffc23a','#ff7a2e'),A=(a,x)=>{c.globalAlpha=clamp(a*ease(x));return c.globalAlpha>.004;}; // titles fade in, they never bounce
  if(t<e+.6&&t>.6*min(1,e/7)){const T=t/min(1,e/7);/* a short opening brings its lines in faster */const a=clamp((e+.6-t)/.6);if(A(a,(T-.6)/1.4))big(J.title,960,400+24*(1-ease((T-.6)/1.6)),210,'400 $px GL',G(),1,E);if(A(a,(T-1.6)/1.2))big(J.subtitle,960,560,64,'800 $px BD','#fff',1,E,14);if(J.facts&&A(a,(T-2.4)/1.2))big(J.facts,960,650,40,'700 $px BD','#ffe9b8',1,E,10);if(J.credit&&A(a,(T-3.2)/1.2))big(J.credit,960,716,36,'700 $px BD','#fffaf0',1,E,10);}
  const q=t-(J.duration-J.outro);if(q>0){if(A(1,q))big(J.thanks,960,430,130,'400 $px GL',G(),1,E);if(A(1,(q-.7)/1.2))big(J.brand,960,560,58,'800 $px BD','#fff',1,E,14);if(J.cta&&A(1,(q-1.4)/1.2))big(J.cta,960,650,42,'700 $px BD','#ffe9b8',1,E,10);}c.globalAlpha=1;}
function shot(s,t){c.save();c.setTransform(1,0,0,1,0,0);const l=t-s.start,u=clamp(l/(s.end-s.start));const D={fx:s.fx,mood:s.mood,v:s.v||0,size:s.size,b:(t-J.first)/J.beat,l,img:s.image&&imgs[s.image]};if(s.picture&&LV.pics[s.picture])living(s.picture,s.scene,t,u,D);else throw Error('no picture for this shot. This style is made of pictures only, nothing is drawn');c.restore();}
const TINT={warm:'rgba(255,168,84,.30)',cool:'rgba(96,150,255,.26)',rose:'rgba(255,120,150,.24)',film:'rgba(210,180,130,.34)'};
function onScreen(s,t,a){ // one shot on the output: the whole picture, or for a phone the part around the faces
  const o=screen_;c=stage.getContext('2d');shot(s,t);c=o;c.globalAlpha=a;if(LK===LOOKS.wide)c.drawImage(stage,0,0);else{const w=H*LK.w/LK.h;c.drawImage(stage,clamp(centre(s,t)-w/2,0,W-w),0,w,H,0,0,LK.w,LK.h);}c.globalAlpha=1;}
function backdrop(t){c=screen_;c.setTransform(1,0,0,1,0,0);const i=at_(t);if(J.movie){if(MV){const k=max(LK.w/MV.width,LK.h/MV.height),w=MV.width*k,h=MV.height*k;c.drawImage(MV,(LK.w-w)/2,(LK.h-h)/2,w,h);}else{c.fillStyle='#000';c.fillRect(0,0,LK.w,LK.h);}return;}const l=t-shots[i].start,d=melt(i);if(i&&l<d){onScreen(shots[i-1],t,1);onScreen(shots[i],t,ease(l/d));}else onScreen(shots[i],t,1);
  if(TINT[J.look]){c.save();c.globalCompositeOperation='soft-light';c.fillStyle=TINT[J.look];c.fillRect(0,0,LK.w,LK.h);c.restore();}
  c.drawImage(cached('vig'+LK.w,LK.w,LK.h,()=>{const g=c.createRadialGradient(LK.w/2,LK.h*.45,LK.h*.5,LK.w/2,LK.h/2,Math.hypot(LK.w,LK.h)*.57);g.addColorStop(0,'rgba(8,6,14,0)');g.addColorStop(.55,'rgba(8,6,14,.12)');g.addColorStop(1,'rgba(8,6,14,.62)');c.fillStyle=g;c.fillRect(0,0,LK.w,LK.h);}),0,0);}
function centre(s,t){const u=clamp((t-s.start)/(s.end-s.start));return s.picture&&LV.pics[s.picture]?faceX(s.picture,s.scene,u,s):960;}
function frame(t){backdrop(t);const A=J.clip?J.clip[0]:0,B=J.clip?J.clip[1]:J.duration;light(t);shade(t);
  const show=LK===LOOKS.tall?1:min(clamp((t-1)/1.5),clamp((B-t-.8)/1));spectrum(t,show);lyrics(t);if(LK===LOOKS.wide){interlude(t);title(t);}badge(t);
  const f=max(1-(t-A)/.6,(t-(B-1.2))/1.2);if(f>0){c.globalAlpha=clamp(f);c.fillStyle='#000';c.fillRect(0,0,LK.w,LK.h);c.globalAlpha=1;}}
function interlude(t){if(blocks.some(b=>t>=b.a&&t<b.b))return;const n=blocks.find(b=>b.a>t),p=[...blocks].reverse().find(b=>b.b<=t);if(!n||!p&&t<J.titleEnd+1)return;const a0=p?p.b:J.titleEnd;if(t<a0+.4||n.a-a0<4)return;const a=min(ease((t-a0-.4)/.8),ease((n.a-t)/.6));if(a<=0)return;c.save();c.globalAlpha=a*.92;c.font='700 44px BD';c.textAlign='center';c.shadowColor='rgba(0,0,0,.9)';c.shadowBlur=18;c.fillStyle='#ffe9b8';c.fillText(J.interlude||'♪ মিউজিক ♪',960,900);c.restore();}
function shotJpeg(t,q=.92){frame(t);return document.getElementById('k').toDataURL('image/jpeg',q);}
/* how clearly the active line stands out from what is behind it (WCAG ratio, 3 is enough for large text) */
function contrast(t){backdrop(t);light(t);shade(t);const y=round_(LK.y[0]-LK.fs*.8),h=round_(LK.fs*.95),d=c.getImageData(round_(LK.w*.14),y,round_(LK.w*.72),h).data,L=[],f=v=>{v/=255;return v<=.04045?v/12.92:Math.pow((v+.055)/1.055,2.4);};for(let i=0;i<d.length;i+=4*37)L.push(.2126*f(d[i])+.7152*f(d[i+1])+.0722*f(d[i+2]));L.sort((a,b)=>a-b);const w=L[floor(L.length*.9)];return{white:+(1.01/(w+.05)).toFixed(2),gold:+(.75/(w+.05)).toFixed(2)};}
/* draw every cut and every shot once, small and fast, so a broken scene is found before the long render */
function dry(){let n=0;if(J.movie)return 0;for(const s of shots)for(const t of[s.start+.2,(s.start+s.end)/2]){if(J.clip&&(t<J.clip[0]||t>J.clip[1]))continue;try{frame(t);n++;}catch(e){throw Error(`scene ${s.scene} at ${t.toFixed(2)} s: ${e.message}`);}}return n;}
const round_=Math.round;
function linesInfo(){return blocks.flatMap(b=>b.L.map(l=>({text:l.text,start:l.start,end:l.end,size:round_(l.fs)})));}
/* cover picture for YouTube, 1280x720 */
function thumb(t){const o=canvasOf(1280,720);c=screen_;LK=LOOKS.wide;backdrop(t);const g=c.createLinearGradient(0,430,0,1080);g.addColorStop(0,'rgba(10,6,14,0)');g.addColorStop(.6,'rgba(10,6,14,.74)');g.addColorStop(1,'rgba(10,6,14,.9)');c.fillStyle=g;c.fillRect(0,0,W,H);
  let fs=290;c.font=`400 ${fs}px GL`;fs*=min(1,1720/c.measureText(J.title).width);c.save();c.shadowColor='rgba(0,0,0,.9)';c.shadowBlur=40;big(J.title,960,890,fs,'400 $px GL',lin(0,-fs*.8,0,fs*.15,'#fff6c8','#ffcf4a','#ff9a2e'),1,'rgba(48,18,4,.95)',30);c.restore();
  c.font='800 66px BD';c.textAlign='center';c.lineJoin='round';c.strokeStyle='rgba(20,8,4,.9)';c.lineWidth=14;c.strokeText(J.thumbText||J.subtitle,960,1010);c.fillStyle='#fffaf0';c.fillText(J.thumbText||J.subtitle,960,1010);const q=o.getContext('2d');q.imageSmoothingQuality='high';q.drawImage(document.getElementById('k'),0,0,1280,720);return o.toDataURL('image/jpeg',.93);}
