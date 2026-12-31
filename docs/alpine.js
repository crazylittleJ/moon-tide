// The sky is painted at two aspect ratios. Islands live in camera space
// beyond the playable ridge, so none can touch the gameplay colliders.
const Alpine = (() => {
  'use strict';
  const { sin, cos, min, max, atan, tan, PI } = Math;

  // Wind-blown snow. Work in metres along the original curved trail so
  // the bands of reflected light and grains stay fixed as the rider moves.
  const powder = `
    uniform sampler2D snowInk;
    float wind(vec2 p) {
      return texture2D(snowInk,(p+.5)/256.).r;
    }
    vec3 snowfield(vec2 lane, float distanceZ) {
      float x=lane.x,z=lane.y;
      float nearSnow=1.-smoothstep(1.,17.,distanceZ);
      float curve=x+.32*sin(.35*x+.31*z)+.44*sin(.47*x-.24*z);
      float dune=wind(vec2(curve*.91,z*.17));
      float u=curve+.14*dune;
      float stripe=wind(vec2(u*4.6,z*.67));
      float brush=wind(vec2(u*19.+stripe*.6,z*2.2));
      float powder=wind(vec2(u*61.,z*6.));
      float roll=wind(vec2(x*.33-z*.114,z*.14));
      float tooth=.33*stripe+.38*brush+.29*powder;
      float sun=wind(vec2(u*1.41-z*.18,z*.28));
      // Cool banks, lavender half-light and a warm skimming reflection.
      float side=smoothstep(-3.7,4.3,x);
      vec3 base=mix(vec3(.505,.498,.753),vec3(.826,.792,.967),
                    .17+.26*roll+.29*dune+.19*stripe+.17*side);
      float gold=.29*roll+.13*side+.44*sun+.10*dune+.26*(tooth-.5);
      base=mix(base,vec3(1.,.769,.815),.105+.47*smoothstep(.37,.80,gold));
      base=mix(base,vec3(1.,.863,.787),smoothstep(.64,.822,gold)*.89);
      // Dry-brush edges. Reduce high frequencies before they alias.
      base+=.094*(brush-.45)*nearSnow+.068*(stripe-.48)+.057*(powder-.5)*nearSnow;
      base+=vec3(.14,.092,.06)*smoothstep(.686,.89,tooth)*nearSnow;
      base+=.033*(wind(lane*65.)-.5)*nearSnow;
      float bank=smoothstep(5.46,7.5,abs(x)+.34*(dune-.5));
      base-=bank*vec3(.15,.144,.088);
      base+=smoothstep(5.53,6.24,abs(x))*(1.-bank)*vec3(.129,.106,.078);
      return base;
    }
  `;

  // Mipmap the grain so the narrowest strokes fade cleanly at a distance.
  function makeInk(scene, rand) {
    const B=BABYLON, bytes=new Uint8Array(256*256*4);
    for(let i=0;i<bytes.length;i+=4){
      bytes[i]=Math.floor(rand()*256);
      bytes[i+3]=255;
    }
    const ink=B.RawTexture.CreateRGBATexture(bytes,256,256,scene,true,false,B.Texture.TRILINEAR_SAMPLINGMODE);
    ink.wrapU=ink.wrapV=B.Texture.WRAP_ADDRESSMODE;
    return ink;
  }

  function island(scene, seed, sun, trees, haze) {
    const B=BABYLON, mesh=new B.Mesh('Cloud island '+seed,scene);
    const data=new B.VertexData();
    const vertices=[],colors=[],indices=[];
    // Local deterministic stream for the crags and firs.
    const rand=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);
    function face(rgb,...pts) {
      const start=vertices.length/3;
      for(const [x,y,z] of pts) {
        vertices.push(x,y,z);
        colors.push((rgb>>16)/255,((rgb>>8)&255)/255,(rgb&255)/255,1);
      }
      for(let k=2;k<pts.length;k++)indices.push(start,start+k-1,start+k);
    }
    const point=(a,r,y)=>[cos(a)*r,y,sin(a)*r*.73];
    const between=(a,b,t)=>a.map((v,i)=>v+(b[i]-v)*t);
    const N=19, rim=[],cap=[],ledge=[],foot=[rand()*.12-.06,-.88,.04];
    for(let i=0;i<N;i++){
      const angle=2*PI*i/N,r=.87+.14*rand();
      cap.push(point(angle,r*.91,.018+rand()*.03));
      rim.push(point(angle,r,-.029-rand()*.051));
      ledge.push(point(angle+.066,r*(.66+.18*rand()),-.16-rand()*.18));
    }
    for(let i=0;i<N;i++){
      const j=(i+1)%N, warm=cos((i+.5)*2*PI/N)*sun;
      const rock=warm>.77 ? [0xad7591,0x895978,0xf6aca2] :
        warm>.18 ? [0x585284,0x504472,0x706397] : [0x433966,0x514675,0x39365e];
      face(rock[i%3],rim[i],rim[j],ledge[j],ledge[i]);
      face(rock[j%3],ledge[i],ledge[j],foot);
      // Splintered plates below the snow cornice.
      const tip=between(ledge[i],foot,rand()*.63+.15);
      tip[0]*=1.085;tip[2]*=1.085;
      face(warm>.9?0xffceab:0x423660,ledge[i],between(ledge[i],ledge[j],.33),tip);
      face(warm>.72?0xffdbb9:0xb4a7d7,cap[i],cap[j],rim[j],rim[i]);
      face(warm>.51?0xfff3df:warm>-.08?0xffdfdd:0xe1d5ef,[0,.074,0],cap[i],cap[j]);
      if(i%2){
        const drop=between(rim[i],rim[j],.5);
        drop[1]-=.024+.072*rand();drop[2]*=1.02;
        face(warm>.51?0xffcfac:0xafa0ce,between(rim[i],rim[j],.3),rim[j],drop);
      }
    }
    for(const [x,z,h] of trees){
      const frond=(i,r,y)=>{
        const a=i*PI/4;
        return [x+cos(a)*r*h,.044+h*y,z+sin(a)*r*h];
      };
      face(0x9389b3,[x-.048,.08,z],[x+.048,.08,z],[x-sun*h*.65,.079,z+.1]);
      for(let layer=0;layer<3;layer++){
        const w=.229-layer*.045,b=layer*.258;
        for(let i=0;i<8;i++){
          const lit=cos((i+.5)*PI/4)*sun;
          const a=frond(i,w,b+.05*(i%2)),c=frond(i+1,w,b+.05*((i+1)%2));
          const end=frond(i,0,b+.51);
          face(lit>.58?0x694465:0x29264a,a,c,end);
          a[1]+=.108*h;c[1]+=.108*h;end[1]+=.023*h;
          face(lit>.52?0xffd4a7:lit>-.16?0xc6bada:0x8b82bc,a,c,end);
        }
      }
    }
    Object.assign(data,{positions:vertices,colors,indices});
    data.applyToMesh(mesh);
    mesh.isPickable=false;
    const mat=mesh.material=new B.ShaderMaterial('Crag paint',scene,{
      vertexSource:`precision highp float;
        attribute vec3 position; attribute vec4 color;
        uniform mat4 worldViewProjection; varying vec4 tint;
        void main(){tint=color;gl_Position=worldViewProjection*vec4(position,1.);}`,
      fragmentSource:`precision highp float;
        varying vec4 tint; uniform float haze;
        void main(){gl_FragColor=vec4(mix(tint.rgb,vec3(1.,.74,.79),haze),1.);}`
    },{attributes:['position','color'],uniforms:['worldViewProjection','haze']});
    mat.backFaceCulling=false;
    mat.setFloat('haze',haze);
    return mesh;
  }

  function create(scene,camera,sky) {
    const group=[
      island(scene,31,1,[[-.53,.14,.29],[-.36,-.12,.37],[.01,.12,.53],[.27,.09,.32],[.53,-.18,.4]],.025),
      island(scene,93,1,[[-.5,0,.41],[.01,.1,.55],[.49,-.04,.33]],.21),
      island(scene,17,-1,[[-.46,.01,.48],[-.23,-.16,.36],[.12,.1,.54],[.5,.04,.39]],.094)
    ];
    for(const mesh of group)mesh.parent=camera;
    const layout=[[.262,.205,.048],[.38,.157,.018],[.838,.256,.032]];
    const tall=[[.187,.228,.088],[.349,.169,.037],[.852,.304,.059]];
    let aspect,portrait;
    function resize() {
      aspect=innerWidth/innerHeight;
      portrait=matchMedia('(max-aspect-ratio: 4/5)').matches;
    }
    resize();
    function update(t,d,px,heading,lift) {
      const azimuth=heading*.047+px*.00054;
      sky.style.transform='translate3d('+azimuth*innerWidth*.56+'px,'+(-lift*innerHeight*.002)+'px,0)';
      const depth=107,half=depth*tan(camera.fov/2);
      for(const [i,mesh] of group.entries()){
        const [u,v,size]=(portrait?tall:layout)[i];
        const drift=sin(.012*d+i*2.41)*.012;
        const x=((u+azimuth*(i===1?.94:1.5)+drift)*2-1)*aspect*half;
        const y=(1-2*(v+.006*sin(t*.48+i*1.74)+lift*.003))*half;
        const scale=min(10.2,2*size*half*aspect)*(1+.047*sin(.008*d+i));
        mesh.position.set(x,y,-depth);
        mesh.scaling.setAll(scale);
        mesh.rotation.set(atan(y/depth)+.13,-atan(x/depth)+.15*sin(.013*d+i),.016*sin(t*.39+i));
      }
    }
    return {resize,update};
  }
  return {create,powder,makeInk};
})();
