/* Living pictures: a still becomes a shot. Background moves in depth, people sway, breathe, nod and blink. MASHWOOD CREATIONS */
const LV={gl:null,pics:{},cv:null};
const VS='attribute vec2 a;varying vec2 v;void main(){v=vec2(a.x*.5+.5,.5-a.y*.5);gl_Position=vec4(a,0.,1.);}';
const FS=`precision highp float;varying vec2 v;uniform sampler2D B,F,D;uniform float t,two,wind,breath,blink,sway;uniform vec2 cam,piv,foc;uniform float zoom;
uniform vec4 face[3];uniform vec4 eye[6];uniform float nf,nod;uniform vec3 skin[3];const float A=1.7777778;
vec2 rot(vec2 p,vec2 c,float a){vec2 q=(p-c)*vec2(A,1.);float s=sin(a),k=cos(a);return vec2(q.x*k-q.y*s,q.x*s+q.y*k)/vec2(A,1.)+c;}
void main(){vec2 u=(v-.5)/zoom+foc;
 vec2 b=u;for(int i=0;i<4;i++){float d=texture2D(D,b).r;b=u-cam*(.25+d*.9);}
 b=(b-.5)*.965+.5;vec3 q=texture2D(B,b).rgb;float g=smoothstep(.02,.16,max(q.g-q.b,q.r-q.b))*(1.-smoothstep(.25,.75,texture2D(D,b).r));
 b+=wind*g*vec2(sin(t*1.7+b.y*23.+b.x*9.),.6*sin(t*2.1+b.x*31.))*.0022;vec3 col=texture2D(B,b).rgb;
 if(two>.5){vec2 f=(u-.5)/1.02+.5-cam*1.55;f=rot(f,piv,sway);float low=smoothstep(piv.y-.75,piv.y,f.y);f.y=piv.y-(piv.y-f.y)/(1.+breath*.006);f.x+=.0011*sin(t*2.2+f.y*17.)*low;
  for(int i=0;i<3;i++){if(float(i)>=nf)break;vec4 h=face[i];vec2 o=(f-h.xy)*vec2(A,1.);float w=1.-smoothstep(h.z*.8,h.z*2.1,length(o));f=mix(f,rot(f,h.xy+vec2(0.,h.z*1.1),nod*h.w),w);}
  vec4 p=texture2D(F,f);float in_=step(0.,f.x)*step(f.x,1.)*step(0.,f.y)*step(f.y,1.);
  if(blink>.01)for(int i=0;i<6;i++){vec4 e=eye[i];if(e.z<=0.)continue;float r=e.w;vec2 o=(f-e.xy)*vec2(A,1.);float s=sin(-r),k=cos(-r);o=vec2(o.x*k-o.y*s,o.x*s+o.y*k)/e.z;
    float ar=o.x*o.x/1.1+o.y*o.y/.30;if(ar<1.){float top=-.44*sqrt(max(0.,1.-o.x*o.x/1.1)),bot=.34*sqrt(max(0.,1.-o.x*o.x/1.1)),lid=mix(top,bot*.95,blink);
      if(o.y<lid){vec3 sk=i<2?skin[0]:i<4?skin[1]:skin[2];sk*=.90+.08*(o.y-top);float edge=smoothstep(1.,.60,ar);
        vec3 lc=mix(sk,vec3(.10,.05,.05),smoothstep(.12,.02,lid-o.y)*.92);p.rgb=mix(p.rgb,lc,edge);}}}
  float a=p.a*in_;col=mix(col,p.rgb,a);}
 gl_FragColor=vec4(col,1.);}`;
async function livingInit(pics){if(!pics||!Object.keys(pics).length)return;const cv=LV.cv=document.createElement('canvas');cv.width=W;cv.height=H;const g=LV.gl=cv.getContext('webgl',{preserveDrawingBuffer:true,antialias:false});if(!g)throw Error('This browser has no WebGL');
 const P=LV.p=g.createProgram();for(const[t,s]of[[g.VERTEX_SHADER,VS],[g.FRAGMENT_SHADER,FS]]){const x=g.createShader(t);g.shaderSource(x,s);g.compileShader(x);if(!g.getShaderParameter(x,g.COMPILE_STATUS))throw Error(g.getShaderInfoLog(x));g.attachShader(P,x);}g.linkProgram(P);g.useProgram(P);
 g.bindBuffer(g.ARRAY_BUFFER,g.createBuffer());g.bufferData(g.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),g.STATIC_DRAW);const a=g.getAttribLocation(P,'a');g.enableVertexAttribArray(a);g.vertexAttribPointer(a,2,g.FLOAT,false,0,0);LV.u=n=>g.getUniformLocation(P,n);g.uniform1i(LV.u('B'),0);g.uniform1i(LV.u('F'),1);g.uniform1i(LV.u('D'),2);g.viewport(0,0,W,H);
 const lum=i=>{const o=document.createElement('canvas');o.width=48;o.height=27;const q=o.getContext('2d');q.drawImage(i,0,0,48,27);const d=q.getImageData(0,15,48,12).data;let s=0;for(let k=0;k<d.length;k+=4)s+=.2126*d[k]+.7152*d[k+1]+.0722*d[k+2];return s/(d.length/4)/255;};
 const tex=async(s,p)=>{const i=new Image();i.src=s;await i.decode();if(p)p.lum=lum(i);const x=g.createTexture();g.bindTexture(g.TEXTURE_2D,x);g.texImage2D(g.TEXTURE_2D,0,g.RGBA,g.RGBA,g.UNSIGNED_BYTE,i);for(const[k,q]of[[g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE],[g.TEXTURE_MIN_FILTER,g.LINEAR],[g.TEXTURE_MAG_FILTER,g.LINEAR]])g.texParameteri(g.TEXTURE_2D,k,q);return x;};
 for(const k in pics){const p=pics[k];LV.pics[k]={...p,tb:await tex(p.bg,p),td:await tex(p.d),tf:p.fg?await tex(p.fg):null,bg:0,d:0,fg:0,lum:p.lum};}}
/* how each scene moves: sway (degrees), nod, camera path, effects on top */
const MOVE={swing:{sway:2.6,piv:[.39,.05],cam:[1.3,.2],fx:['petalsRed','motes']},comb:{nod:1,cam:[1,.3],zoom:.06,fx:['motes','spark']},haat:{nod:1.2,bob:1,cam:[1.7,.1],fx:['motes','petalsGold']},maan:{nod:.8,cam:[1.2,.1],zoom:.05,fx:['petalsRed','hearts']},khopa:{sway:.6,cam:[1.1,.2],zoom:.07,fx:['petalsPink','spark']},dopati:{nod:1,cam:[1.4,.2],fx:['butterfly','petalsPink']},
 ribbon:{sway:.7,nod:1,cam:[1.5,.1],fx:['petalsRed','motes']},dalim:{cam:[1.6,.5],zoom:.07,fx:['bees','motes']},bird:{nod:.4,cam:[1.4,.2],fx:['notes','petalsPink']},anklet:{sway:1.1,bob:1.4,cam:[1,.2],zoom:.05,fx:['spark','petalsRed']},gold:{nod:.9,cam:[1,.2],zoom:.08,fx:['spark','motes']},nolok:{nod:.7,cam:[.8,.2],zoom:.10,fx:['spark','motes']},
 moon:{nod:.5,cam:[1.2,.4],fx:['stars','fireflies']},lonely:{sway:1.3,cam:[1,.3],fx:['rain']},smile:{nod:1.4,cam:[1,.2],zoom:.08,fx:['petalsPink','hearts']},sit:{nod:.9,cam:[1.2,.2],zoom:.05,fx:['fireflies','hearts']},churi:{nod:1,cam:[1.2,.1],zoom:.06,fx:['spark','motes']},dance:{sway:1.5,bob:1.6,cam:[1.4,.2],fx:['petalsGold','fireflies']},river:{sway:1,cam:[1.9,.2],fx:['birds','motes']},title:{cam:[1.6,.4],zoom:.05,fx:['birds','petalsGold']}};
const FX={petalsRed:(t)=>petals(t,20,['#e8321f','#ff6a4a','#c4171c'],{wind:55}),petalsGold:(t)=>petals(t,16,['#ffd34d','#ff9a2e'],{wind:45}),petalsPink:(t)=>petals(t,18,['#ff8ab8','#fff','#ffc0d8'],{wind:40}),
 motes:(t)=>{for(let i=0;i<34;i++){const x=(R(i)*2100+t*(8+14*R(i,2)))%2100-90,y=(R(i,3)*1080-t*(6+10*R(i,4))%1080+1080)%1080,r=5+13*R(i,5);c.globalAlpha=(.18+.35*R(i,6))*(.5+.5*sin(t*1.1+i));c.fillStyle=rad(x,y,r,'rgba(255,240,190,.95)','rgba(255,220,140,0)');c.fillRect(x-r,y-r,2*r,2*r);}c.globalAlpha=1;},
 spark:(t)=>sparkles(t,9,380,60,1160,640,24),hearts:(t,u)=>{if(u>.45)hearts(t,7,960,560,700);},stars:(t)=>{for(let i=0;i<16;i++)sparkle(R(i,31)*W,R(i,32)*360,7+8*R(i,33),.25+.75*abs(sin(t*1.4+i*1.9)),'#fff');},fireflies:(t)=>fireflies(t,18),
 rain:(t)=>{c.strokeStyle='rgba(200,222,255,.34)';c.lineWidth=2.2;for(let i=0;i<130;i++){const y=(R(i,2)*1200+t*1150*(1+.3*R(i,3)))%1240-80,x=((R(i)*2200-t*150)%2200+2200)%2200-100;c.beginPath();c.moveTo(x,y);c.lineTo(x-10,y+36);c.stroke();}},
 butterfly:(t)=>{for(let i=0;i<4;i++)butterfly([230,520,1420,1700][i]+90*sin(t*.8+i*2),210+110*sin(t*1.2+i*2.3),.62,t,i);},bees:(t)=>{for(let i=0;i<5;i++){const a=t*(1+.2*R(i))+i*1.7;bee([420,820,1180,1520,980][i]+130*sin(a),[300,420,260,460,560][i]+60*sin(a*2),.62,t+i,cos(a)>0?1:-1);}},
 notes:(t)=>{for(let i=0;i<6;i++){const p=(t*.4+i/6)%1;note(620+p*560,330-150*sin(p*2.4),.9,sin(p*PI)*.9,i,'#fff3c4');}},birds:(t)=>{for(let i=0;i<6;i++){const x=(i*360+t*52)%2300-200,y=120+R(i)*150+18*sin(t+i),f=11*sin(t*6+i);path(null,`M${x-20} ${y-f} Q ${x-8} ${y-9} ${x} ${y} Q ${x+8} ${y-9} ${x+20} ${y-f}`,'rgba(50,30,40,.75)',3.4);}}};
/* framing: wide shows the place, medium the people, close the faces, hero slowly moves in. Faces stay above the lyrics. */
const SIZE={wide:1,medium:1.14,close:1.30,hero:1.36};
function framing(p,m,u,D){const f=(p.faces||[]).slice(0,3),tall=LK===LOOKS.tall,base=1.035+(m.zoom||.03)*((D.v||0)%3===2?1-u:u);let k=tall?1:SIZE[D.size]||1;if(D.size==='hero')k=lerp(1.02,tall?1.1:SIZE.hero,ease(u));
 if(!f.length)return{z:base*(1+(k-1)*.45),x:.5,y:.5};const xs=f.map(h=>h.c[0]),ys=f.map(h=>h.c[1]),r=max(...f.map(h=>h.r)),wd=max(...xs)-min(...xs)+2.6*r,ht=max(...ys)-min(...ys)+3.4*r*1.78;k=max(1,min(k,.78/wd,.62/ht));
 const z=base*k,q=clamp((k-1)/.12),X=(max(...xs)+min(...xs))/2,Y=(max(...ys)+min(...ys))/2,lim=.5-.5/z;return{z,x:clamp(lerp(.5,X,q),.5-lim,.5+lim),y:clamp(lerp(.5,Y+.13/z,q),.5-lim,.5+lim)};}
function faceX(key,scene,u,s){const p=LV.pics[key],F=framing(p,MOVE[scene]||{},u,s),f=(p.faces||[]).slice(0,3);const x=f.length?(max(...f.map(h=>h.c[0]))+min(...f.map(h=>h.c[0])))/2:p.person?(p.person[0]+p.person[2])/2:.5;return((x-F.x)*F.z+.5)*W;}
function living(key,scene,t,u,D){const g=LV.gl,p=LV.pics[key],m=MOVE[scene]||{nod:.8,cam:[1.2,.2],fx:['motes']},q=n=>LV.u(n),dir=D.v%2?-1:1;const e=ease(u)*2-1,beat=D.b*PI;
 const tx=[p.tb,p.tf||p.tb,p.td];tx.forEach((x,i)=>{g.activeTexture(g.TEXTURE0+i);g.bindTexture(g.TEXTURE_2D,x);});
 g.uniform1f(q('t'),t);g.uniform1f(q('two'),p.layers===2?1:0);g.uniform1f(q('wind'),1);g.uniform2f(q('cam'),dir*e*.0085*m.cam[0],(.006*m.cam[1])*sin(t*.5)+(m.bob?-.0045*m.bob*abs(sin(beat)):0));
 const Z=framing(p,m,u,D);g.uniform1f(q('zoom'),Z.z+.006*pulse(t));g.uniform2f(q('foc'),Z.x,Z.y);g.uniform1f(q('sway'),(m.sway||.25)*PI/180*sin(beat/2));const pv=m.piv||[p.person?(p.person[0]+p.person[2])/2:.5,p.person?min(1.05,p.person[3]+.02):1];g.uniform2f(q('piv'),pv[0],pv[1]);
 g.uniform1f(q('breath'),sin(t*1.9));const f=(p.faces||[]).slice(0,3);g.uniform1f(q('nf'),f.length);const fa=new Float32Array(12),ey=new Float32Array(24),sk=new Float32Array(9);f.forEach((h,i)=>{fa.set([h.c[0],h.c[1],h.r*1.7778*.62,i%2?-1:1],i*4);sk.set(h.skin||[.75,.5,.35],i*3);if(h.blink)h.eyes.forEach((z,k)=>ey.set([z[0],z[1],h.gap*1.7778*.33,h.tilt],(i*2+k)*4));});
 g.uniform4fv(q('face'),fa);g.uniform4fv(q('eye'),ey);g.uniform3fv(q('skin'),sk);g.uniform1f(q('nod'),(m.nod||.5)*1.35*PI/180*sin(beat/2+.6));const bl=(t*.31+D.v*.37)%1;g.uniform1f(q('blink'),bl>.945?sin((bl-.945)/.055*PI):0);
 g.drawArrays(g.TRIANGLE_STRIP,0,4);c.drawImage(LV.cv,0,0);const zz=1.02*Z.z;
 for(const x of m.fx){if(!/petal|heart|spark|note|butter|bees/.test(x)||!f.length){FX[x](t,u);continue;}c.save();c.beginPath();c.rect(0,0,W,H);/* nothing floats over a face: it passes behind the head */
  for(const h of f){const X=((h.c[0]-Z.x)*zz+.5)*W,Y=((h.c[1]-Z.y)*zz+.5)*H,r=h.r*W*zz;c.moveTo(X+r*.72,Y);c.ellipse(X,Y,r*.72,r*.95,0,0,7);}c.clip('evenodd');FX[x](t,u);c.restore();}}
