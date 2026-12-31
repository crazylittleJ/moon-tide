// Kiyone's face albedo. All coordinates are millimetres on the head rest mesh.
// The eye region and the matching lash mesh use the original portrait coordinates.
// Run with Node and @napi-rs/canvas. The texture itself is bundled with the game.
const {createCanvas,loadImage} = require('@napi-rs/canvas');
const fs=require('node:fs'), path=require('node:path');
const f=require('./face.json');
const N=2000, tex=createCanvas(N,N), g=tex.getContext('2d');
g.scale(N/200,N/200);
g.translate(100,89);
function fill(col){g.fillStyle=col;g.fill()}
function shape(col,start,...curves){
  g.beginPath();g.moveTo(...start);
  for(const q of curves) q.length===6?g.bezierCurveTo(...q):q.length===4?g.quadraticCurveTo(...q):g.lineTo(...q);
  fill(col);
}
function oval(col,x,y,w,h,a=0){
  g.beginPath();g.ellipse(x,y,w,h,a,0,2*Math.PI);fill(col);
}
function stops(t,a){for(const [x,c] of a)t.addColorStop(x,c);return t}
function grad(y,Y,...a){return stops(g.createLinearGradient(0,y,0,Y),a)}
function haze(x,y,w,h,col,opacity,angle=0){
  g.save();g.translate(x,y);g.rotate(angle);g.scale(w,h);
  const v=stops(g.createRadialGradient(0,0,.04,0,0,1),[[0,col],[.5,col+'92'],[1,col+'00']]);
  g.globalAlpha=opacity;g.fillStyle=v;g.fillRect(-1,-1,2,2);g.restore();
}
g.fillStyle=grad(-62,108,[0,'#f1b399'],[.41,'#ffe0c7'],[.74,'#ffe2cb'],[1,'#ffd7bf']);
g.fillRect(-101,-90,202,202);
haze(0,45,70,66,'#fff0d9',.62);
const {browX,browY,browLift,lip,smile,nose,soft,blush}=f;
// More modelling of the nose and lips at the natural end of the range.
const nuance=Math.max(0,Math.min(1,(soft-.39)/.48));
function cheekAndBrow(side){
 g.save();g.scale(side,1);
 haze(49,26.7,30,17,'#fc7b89',blush,-.13);
 haze(53,23.5,18.5,7.9,'#ff8d93',blush*.48,-.12);
 haze(57,-.5,19,20,'#df806c',.22);
 g.translate(browX,browY);
 const lift=browLift;
 g.scale(1.,.925+nuance*.18);
 g.globalAlpha=.97-.06*nuance;
 shape('#634344',[-17.5,-1.6],[-11.9,-4.26,2,-6.7-lift,12,-3.57-lift],
      [17,-2.4-lift,20,.48,21.6,1.75],[13,-2.6-lift,5,-3.5-lift,-12.5,-.55],
      [-15.89,.09,-17.32,-.11,-17.5,-1.6]);
 shape('#8f5e58',[-16.6,-1.67],[-9,-4.48,5,-6.14-lift,12,-3.44-lift],[2,-5.14-lift,-8.2,-3.63,-16.6,-1.67]);
 g.restore();
}
cheekAndBrow(-1);cheekAndBrow(1);
if(nuance>.01){
 g.save();
 for (const side of [-1,1]){
   g.save();g.scale(side,1);
   haze(6,nose-6.5,5.68,13.24,'#c97f72',.22*nuance,-.12);
   haze(5,nose+2.53,3.94,2,'#c97864',.41*nuance);
   g.globalAlpha=nuance*.65;
   shape('#b26054',[2.51,nose+4.87],[3.24,nose+3.6,6.17,nose+2,6.99,nose+3.9],
         [5.45,nose+3.35,4.76,nose+4.46,2.51,nose+4.87]);
   g.restore();
 }
 haze(-1.2,nose-12,3.67,16.14,'#fff8dc',.51*nuance);
 haze(-.47,nose+4.2,6.7,2.2,'#d68871',.36*nuance);
 g.restore();
}
haze(.8,nose+1,10,5.1,'#ef8c76',.36);
haze(-1,nose-7,6,10,'#ffeadc',.53);
shape('#cb7366c4',[-.2,nose+1],[2,nose+2,3.05+soft*1.35,nose+.58],[2.72,nose+2.11,1.15,nose+3.16,-.2,nose+1]);
oval('#fff8e9',-1.28,nose-2.16,1.1+soft,.82,-.26);
g.translate(0,lip);
haze(0,.67,smile*1.32,6.1,'#ff8682',.36*soft);
haze(0,3.51,smile*.81,3.06,'#ec7975',.51*soft);
for(const s of [-1,1]) {
 g.save();g.scale(s,1);haze(smile*.97,-2.67,3.8,2.4,'#e78e75',.51);
 g.restore();
}
const w=smile;
if(nuance>.01){
 g.save();g.globalAlpha=nuance*.74;
 const lipwash=grad(-5.52,6.18,[0,'#c4625b88'],[.41,'#e77070db'],[.62,'#fd8f83e0'],[1,'#ef736d78']);
 shape(lipwash,[-w,-2.84],[-.6*w,-.87,-.38*w,-6.25,-.1*w,-4.37],
       [-.024*w,-4.1,.06*w,-4.35,.1*w,-4.37],[.33*w,-5.6,.68*w,-1.58,w,-2.89],
       [.58*w,.29,.61*w,5.69,.02*w,6.29],[-.43*w,6.14,-.59*w,.94,-w,-2.84]);
 g.restore();
}
shape('#e385755c',[-w,-2.85],[-.6*w,.21,-.4*w,-2.36,-.2*w,-1.65],[-.03*w,-.96,.06*w,-1.58,.2*w,-1.75],[.41*w,-2.42,.6*w,.33,w,-3.1],[.47*w,1.4,-.45*w,1.2,-w,-2.85]);
shape('#75313e',[-w,-3.62],[-.65*w,-.81,-.3*w,-1.01,0,-.71],[.4*w,-.92,.65*w,-.79,w,-3.82],[.92*w,-2.19,.43*w,.87,0,.85],[-.48*w,.94,-.928*w,-1.82,-w,-3.62]);
oval('#fff5deed',-1.62,3.76,w*.15,.62,.024);
if (nuance>.7) oval('#ffe8d3dd',2.49,3.36,.69,.41,.073);
// Project the original eyes into the new head's UV space. The upper and
// lower halves have slightly different scales in the source portrait.
function ramp(a,b,x){
  const u=Math.max(0,Math.min(1,(x-a)/(b-a)));
  return u*u*(3-2*u);
}
async function finish(){
  const image=await loadImage(path.join(__dirname,'Original-portrait.jpg'));
  if(image.width!==1254||image.height!==1254)throw Error('Original portrait must be 1254 x 1254');
  const eyes=createCanvas(N,N).getContext('2d');
  const step=N/200;
  eyes.scale(step,step);eyes.translate(100,89);
  eyes.imageSmoothingQuality='high';
  eyes.drawImage(image,0,0,1254,585,-627/5.34,-585/5.29,1254/5.34,585/5.29);
  eyes.drawImage(image,0,585,1254,669,-627/5.34,0,1254/5.34,669/5.04);
  const base=g.getImageData(0,0,N,N), layer=eyes.getImageData(0,0,N,N);
  for(let j=0;j<N;j++){
    const y=(j+.5)/step-89;
    if(y < -18 || y > 24)continue;
    for(let i=0;i<N;i++){
      const x=Math.abs((i+.5)/step-100);
      const t=(x-35)/22;
      const fade=ramp(7.5,16.2,x)*ramp(68,59,x)*ramp(-17.8,-12.6,y)*ramp(23,12.6,y);
      if(!fade)continue;
      const orbit=Math.hypot(t,(y+2.5*t)/12.3);
      const at=4*(j*N+i);
      // The cornea, liner and fine lashes remain full strength. Soften
      // only the skin highlights outside the original lid margins.
      const top=-10.6+.022*(x-34)**2+.056*Math.max(0,28-x)**2;
      const bottom=10-.019*(x-31)**2+.044*Math.max(0,23-x)**2;
      const distance=Math.max(top-y,y-bottom,16.5-x,x-55);
      const skin=ramp(92,181,layer.data[at])*ramp(-.1,7.5,distance);
      const weight=fade*ramp(1.62,.98,orbit)*(1-.57*skin);
      for(let c=0;c<3;c++){
        base.data[at+c]+=weight*(layer.data[at+c]-base.data[at+c]);
      }
    }
  }
  g.resetTransform();
  g.putImageData(base,0,0);
  fs.writeFileSync(path.join(__dirname,'Kiyone-Skin.jpg'),tex.toBuffer('image/jpeg',98));
}
finish().catch(e=>{console.error(e);process.exitCode=1});
