// Kiyone's face albedo. All coordinates are millimetres on the head rest mesh.
// The Bézier eyelid is also the guide for the 3D lash on the rig.
// Run with Node and @napi-rs/canvas. The texture itself is bundled with the game.
const {createCanvas} = require('@napi-rs/canvas');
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
function glint(x,y,w,h,c){
  shape(c,[x,y-h],[x+.1*w,y-.12*h,x+.18*w,y-.09*h,x+w,y],
          [x+.18*w,y+.09*h,x+.1*w,y+.12*h,x,y+h],
          [x-.1*w,y+.12*h,x-.18*w,y+.09*h,x-w,y],
          [x-.18*w,y-.09*h,x-.1*w,y-.12*h,x,y-h]);
}
g.fillStyle=grad(-62,108,[0,'#f1b399'],[.41,'#ffe0c7'],[.74,'#ffe2cb'],[1,'#ffd7bf']);
g.fillRect(-101,-90,202,202);
haze(0,45,70,66,'#fff0d9',.62);
const {cx,cy,rx,ry,iris,rise,brow,lip,smile,nose,soft,blush,lash}=f;
// More modelling of the nose and lips at the natural end of the range.
const nuance=Math.max(0,Math.min(1,(soft-.39)/.48));
function eye(side){
 g.save();g.scale(side,1);
 haze(49,cy+23.2,30,17,'#fc7b89',blush,-.13);
 haze(53,cy+20,18.5,7.9,'#ff8d93',blush*.48,-.12);
 haze(57,cy-4,19,20,'#df806c',.22);
 haze(34,cy-ry,27,10,'#c37667',.24);
 haze(35,cy+ry+1.1,20,6.7,'#ed907e',.29);
 // Restrained strokes on the cheeks and catchlight in the lower lid.
 if(nuance<.8)for(let i=-2;i<=2;i++){
  const x=47+3.53*i,y=cy+22-i*.28;
  oval('#cc71812e',x,y,.37,1.69-.23*Math.abs(i),.51);
 }
 oval('#fff7e5d0',39,cy+ry+3.4,1.39,.6,-.14);
 // A tapered warm brow, raised slightly at the tail.
 g.save();g.translate(cx,cy-brow);
 const lift=rise*.78;
 g.scale(1.,.925+nuance*.18);
 g.globalAlpha=.97-.06*nuance;
 shape('#634344',[-17.5,-1.6],[-11.9,-4.26,2,-6.7-lift,12,-3.57-lift],
      [17,-2.4-lift,20,.48,21.6,1.75],[13,-2.6-lift,5,-3.5-lift,-12.5,-.55],
      [-15.89,.09,-17.32,-.11,-17.5,-1.6]);
 shape('#8f5e58',[-16.6,-1.67],[-9,-4.48,5,-6.14-lift,12,-3.44-lift],[2,-5.14-lift,-8.2,-3.63,-16.6,-1.67]);
 g.restore();
 g.translate(cx,cy);
 // Open *slightly* lower at the inner corner.
 function curve(){
   g.beginPath();g.moveTo(-rx,.29*ry+rise);
   g.bezierCurveTo(-.8*rx,-1.08*ry+rise,-.08*rx,-1.25*ry,.45*rx,-ry-.44*rise);
   g.bezierCurveTo(.85*rx,-.8*ry-.76*rise,rx,-.42*ry-rise,rx,-rise);
   g.bezierCurveTo(.94*rx,.77*ry-rise,.63*rx,1.07*ry-.53*rise,.04*rx,1.055*ry);
   g.bezierCurveTo(-.48*rx,1.06*ry+.47*rise,-.81*rx,.78*ry+rise,-rx,.29*ry+rise);g.closePath();
 }
 g.save();
 curve();g.clip();
 const sclera=grad(-ry,ry,[0,'#ada0aa'],[.23,'#e2d8e1'],[.255,'#fff6f2'],[.86,'#fffefa'],[1,'#fff2e8']);
 g.fillStyle=sclera;g.fillRect(-rx-2,-ry-9,2*rx+4,2*ry+18);
 haze(rx,2,2.4*iris,ry*2,'#fb897f',.14);
 g.save();
 // The optical centres converge slightly. Highlights stay on the key-light side.
 g.translate(-1.85,-.092*ry);g.scale(iris,ry*1.027);
 oval('#291522',0,0,1.062,1.078);
 const glass=grad(-1,1,[0,'#170f20'],[.33,'#593849'],[.54,'#8b4851'],[.8,f.eyeTint],[1,f.flare]);
 oval(glass,0,0,.938,.957);g.clip();
 haze(.15,.79,.92,.42,'#ffb556',.76);
 // Faceted honey-coloured iris. The pale crescent follows its lower edge.
 for(let i=-9;i<=9;i++){
  let a=i*.144+.057;
  g.save();g.rotate(a);
  const tip=.589+.148*Math.cos(i*4.6);
  shape(i%2===0?'#ffe18d5a':'#f08b4e8a',[-.049,.96],[-.031,tip],[.039,.93]);
  g.restore();
 }
 shape('#ffe2a084',[-.68,.549],[-.23,.895,.23,.875,.717,.398],[.538,.837,-.27,1.16,-.68,.549]);
 oval('#281725',-.008,-.132,.453,.568);
 oval('#190e1b',-.008,-.195,.311,.426);
 haze(.098,.488,.286,.18,'#ffae4b',.69);
 g.scale(side,1);
 shape('#aea1c77c',[-1,-.32],[-.439,-.83,.47,-.71,1,-.38],[1,-.24],[.52,-.42,-.48,-.48,-1,-.08]);
 haze(-.472,-.41,.41,.36,'#fffdf0',.42);
 oval('#fffdfa',-.435,-.405,.208,.178,-.43);
 oval('#ffffff',-.18,-.18,.072,.064);
 oval('#fff1c4',.56,.465,.084,.081);
 oval('#ffefbb',.253,.714,.117,.042,-.4);
 glint(-.51,.415,.092,.123,'#ffe39d');
 g.restore();
 // Shadow cast by the overhanging lid.
 shape('#4a1e3620',[-rx,-ry*1.55],[rx,-ry*1.55],[rx,-rise+.27*ry],
     [.15*rx,-.84*ry,-.64*rx,-.73*ry,-rx,.62*ry+rise]);
 g.restore();
 const ink=nuance>.7?'#41202a':'#291523', m=lash;
 const y=-ry-rise*.44;
 shape(ink,[-rx,.31*ry+rise],[-.8*rx,-1.08*ry+rise,-.08*rx,-1.25*ry,.45*rx,y],
    [.85*rx,-.8*ry-.76*rise,rx,-.42*ry-rise,rx,-rise],
    [rx-.15,.47*ry-rise,rx-1.36,.61*ry-rise],
    [rx+1.96,.27*ry-rise,rx+2.53,-.46*ry-rise],
    [rx+4.34-1.42*nuance,-.54*ry-rise,rx+5.25-2.4*nuance,-.86*ry-rise],
    [rx+3.42,-.683*ry-rise,rx+1.24,-.66*ry-rise,rx-.52,-.83*ry-rise],
    [.5*rx,-ry-m*1.25-.5*rise,.16*rx,-ry-m*1.49,-.04*rx,-ry-m*1.18],
    [-.88*rx,-ry-m*.34+rise,-rx,-.08*ry+rise,-rx,.31*ry+rise]);
 if(nuance>.75) {
   for(let i=0;i<6;i++){
     let t=i/5, x=rx*(.245+.692*t),h=-ry*(1.17-.52*t*t)-rise*.7;
     shape('#32141dbf',[x-1.6,h+.23],[x+.63,h-.58,x+1.35+3*t,h-3.2-1.25*t],
           [x+1.4+2.67*t,h+.21,x+.22,h+1.52]);
   }
   haze(5,-ry-1.42,rx*1.3,ry*.45,'#81483a',.16);
 }else shape(ink,[rx-7,-ry-.41*rise],[rx-2,-ry-1-rise,rx+1.34,-ry-3.19-rise],[rx, -ry+1-rise,rx-4,-ry+1.1-rise]);
 shape(ink,[rx-2,-ry*.3-rise],[rx+2,-ry*.22-rise,rx+4,-ry*.44-rise],[rx+2.2,.16*ry-rise,rx-1,.2*ry-rise]);
 shape('#713641',[-rx,.28*ry+rise],[-.88*rx,.57*ry+rise,-.54*rx,ry+.54*rise,-rx*.32,ry+.28*rise],[-rx*.62,ry+.94*rise,-rx,.62*ry+rise,-rx,.28*ry+rise]);
 shape('#572230',[.16*rx,ry+.38],[.89*rx,ry-.86*rise,rx,.45*ry-rise,rx,-rise],
       [1.086*rx,.79*ry-rise,.65*rx,1.12*ry-.46*rise,.16*rx,ry+.38]);
 shape('#ac615b54',[-rx+1,-ry-1+rise],[-rx+.9,-ry-3+rise,-.35*rx,-ry-9,rx*.32,-ry-6.18],
     [-.42*rx,-ry-7.2,-.77*rx,-ry-2+rise,-rx+1,-ry-1+rise]);
 g.restore();
}
eye(-1);eye(1);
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
fs.writeFileSync(path.join(__dirname,'Kiyone-Skin.jpg'),tex.toBuffer('image/jpeg',98));
