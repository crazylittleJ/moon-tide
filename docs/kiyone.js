// Kiyone • stylized proportions. One material pass per skinned surface.
// All lighting is evaluated on the posed normals, including the eye sockets.
(() => {
  'use strict';
  const vertexSource=`
    precision highp float;
    attribute vec3 position,normal;
    uniform mat4 world,view,projection;
    varying vec3 vNormal,vEye;
    varying float elevation;
    #ifdef PORTRAIT
    varying float fold;
    #endif
    #ifdef WOOL
    varying vec3 weave;
    #endif
    #ifdef UV_MAP
    attribute vec2 uv;
    varying vec2 mapCoord;
    #endif
    #include<bonesDeclaration>
    void main(){
      mat4 finalWorld=world;
      #include<bonesVertex>
      mat4 eye=view*finalWorld;
      vec4 p=eye*vec4(position,1.);
      mat3 basis=mat3(eye);
      vec3 scaled=normal/max(vec3(.0001),vec3(dot(basis[0],basis[0]),dot(basis[1],basis[1]),dot(basis[2],basis[2])));
      vNormal=normalize(basis*scaled);
      vEye=-p.xyz;
      elevation=position.y;
      #ifdef PORTRAIT
      fold=clamp(1.-length(basis[1])/max(.001,length(basis[0])),0.,1.);
      #endif
      #ifdef WOOL
      weave=position*vec3(310.,370.,290.);
      #endif
      #ifdef UV_MAP
      mapCoord=uv;
      #endif
      gl_Position=projection*p;
    }`;
  const fragmentSource=`
    precision highp float;
    varying vec3 vNormal,vEye;
    varying float elevation;
    #ifdef PORTRAIT
    varying float fold;
    #endif
    #ifdef WOOL
    varying vec3 weave;
    #endif
    uniform vec3 paint;
    uniform float metal,silk,skin,dusk,gloss;
    #ifdef UV_MAP
    varying vec2 mapCoord;
    #endif
    #ifdef PORTRAIT
    uniform sampler2D pigment;
    uniform float blink;
    #endif
    #ifdef HAIR
    float thread(float x){
      float i=floor(x); float a=smoothstep(0.,1.,fract(x));
      return mix(fract(sin(i*6.18)*4532.46),fract(sin((i+1.)*6.18)*4532.46),a)-.5;
    }
    #endif
    void main(){
      vec3 n=normalize(vNormal), v=normalize(vEye);
      vec3 key=normalize(vec3(-.54,.67,.65));
      vec3 h=normalize(v+key);
      float shade=dot(n,key);
      float facing=clamp(dot(n,v),0.,1.);
      float sun=max(0.,dot(n,normalize(vec3(.88,.47,-.32))));
      float snow=max(0.,dot(n,normalize(vec3(-.46,-.85,.18))));
      float crest=pow(1.-facing,2.);
      float shine=max(0.,dot(n,h));
      vec3 warm=vec3(1.,.67,.43),cool=vec3(.54,.67,.95);
      vec3 col=paint;
      #ifdef PORTRAIT
        // One UV set, measured in head millimetres, with the original
        // almond-shaped eyes surrounded by the painted Grace complexion.
        vec2 mm=mapCoord*200.-vec2(100.,89.);
        vec3 ink=texture2D(pigment,mapCoord).rgb;
        float diff=.5+.5*shade;
        float cel=.30+.45*smoothstep(-.27,.02,shade)+.25*smoothstep(.46,.86,shade);
        float lambert=mix(cel,diff,.87);
        vec3 tone=mix(vec3(.825,.673,.752),vec3(1.082,1.064,1.047),lambert);
        float fringe=smoothstep(-23.,-5.,-mm.y);
        vec3 skinColor=ink*tone*(1.-fringe*.086);
        skinColor+=.02444*pow(shine,25.)+.035*snow*cool;
        skinColor+=crest*sun*warm*.157;
        skinColor+=.012*vec3(1.,.54,.29)*smoothstep(.66,.88,ink.r);
        float x=abs(mm.x);
        float t=(x-35.)/22.;
        float eye=1.-smoothstep(.84,1.34,length(vec2(t,(mm.y+2.5*t)/12.3)));
        eye*=smoothstep(7.5,16.2,x)*smoothstep(-17.8,-12.6,mm.y);
        // Restore the portrait's original corneal highlight and lid shadow.
        vec2 iris=vec2((x-34.)/11.,mm.y/10.7);
        float pupil=1.-smoothstep(.72,1.,dot(iris,iris));
        float cornea=1.-smoothstep(.03,.27,length(iris+vec2(.105,.446)-v.xy*.22));
        float fill=.77*diff+.23*smoothstep(-.25,.22,shade);
        vec3 bounced=vec3(.79,.735,.775)+vec3(.305,.373,.404)*fill;
        float underBangs=1.-smoothstep(-24.5,-1.8,mm.y);
        vec3 painted=ink*bounced*(1.-.088*underBangs);
        painted=pow(painted,vec3(.88,.84,.83))*vec3(1.051,1.045,1.054);
        painted+=vec3(.042,.030,.024)*smoothstep(.18,.54,painted.r);
        painted+=.024*pow(shine,22.)+.045*snow*cool;
        painted+=crest*sun*warm*.20+pupil*(.24*cornea+.08*pow(shine,62.));
        painted+=vec3(.025,.021,.017)*smoothstep(.10,.6,painted.r);
        vec2 falloff=vec2((x-34.)/18.,(mm.y+10.)/5.);
        painted*=1.-.045*exp(-dot(falloff,falloff));
        painted+=vec3(.0,.016,.018)*smoothstep(.5,.81,painted.r);
        col=mix(skinColor,painted,eye);
        // Keep the lash visible when the Lids bone closes both eyes.
        if(blink>.08){
          float y=mix(mm.y,6.52,fold);
          float shape=smoothstep(10.,18.,x)*(1.-smoothstep(52.,64.,x));
          float dx=(x-36.)/20.7;
          float dy=y-7.+3.7*dx*dx;
          float rolling=mix(smoothstep(.76,.958,blink),smoothstep(.19,.64,blink),smoothstep(10.5,13.9,abs(mm.y)));
          float strength=shape*(1.-smoothstep(8.,16.,abs(y)))*rolling;
          vec3 cap=vec3(1.,.775,.662)*bounced;
          cap*=.875+.117*exp(-.023*dy*dy);
          cap+=vec3(.014,.022,.023)*smoothstep(-9.,1.,dy);
          float line=(1.-smoothstep(.52,1.26,abs(dy)))*smoothstep(.66,.95,blink);
          col=mix(col,cap,strength);
          col=mix(col,vec3(.138,.071,.09),line*shape);
        }
      #else
        // Three painted values for the cat, carrier, snow gear and clothing.
        float mid=smoothstep(-.235,-.145,shade);
        float high=smoothstep(.425,.515,shade);
        float ramp=.13+.49*mid+.34*high;
        float wrap=mix(ramp,clamp(.5+.56*shade,0.,1.),.12);
        col*=mix(vec3(.45,.435,.585),vec3(1.085,1.065,1.04),wrap);
        col+=snow*cool*.067+vec3(.015,.012,.022);
        col+=warm*sun*sun*.066;
        #ifdef WOOL
        // Bias twill fades away at distance to avoid shimmer on the slope.
        float tele=1.-smoothstep(.67,1.55,length(vEye));
        float fiber=sin(6.28*(weave.x+.61*weave.z+.56*weave.y));
        float crossFiber=sin(6.28*(weave.y+.23*weave.z-.45*weave.x));
        col+=tele*.009*(fiber+.4*crossFiber);
        col+=vec3(.046,.041,.055)*pow(shine,8.);
        col+=crest*vec3(.025,.028,.045)*(.5+wrap);
        #endif
        col+=metal*(vec3(.39,.33,.27)*.82*smoothstep(.926,.966,shine)+.15*crest);
        col+=silk*(vec3(.141,.085,.097)*(.45*pow(shine,19.)+.55*smoothstep(.906,.95,shine))+.035*crest);
        col+=gloss*vec3(.19,.21,.23)*pow(shine,65.);
        float underJaw=smoothstep(1.258,1.291,elevation)*(1.-smoothstep(1.322,1.376,elevation));
        vec3 tone=paint*(vec3(.89,.83,.84)+vec3(.15,.20,.20)*shade);
        tone+=.025*pow(shine,15.)+.027*cool*snow;
        tone*=.968-.27*underJaw;
        col=mix(col,tone,skin);
        #ifdef HAIR
          // U spans a lock. Mute the fine filaments at riding distance.
          float u=mapCoord.x+.012*sin(mapCoord.y*7.);
          float strand=.055*thread(u*21.)+.028*thread(u*67.);
          float band=dot(n,normalize(vec3(-.24,.67,.73)));
          float highlight=pow(max(0.,band),15.);
          float streak=band+.016*sin(14.*u+sin(mapCoord.y*31.))-.012*abs(u-.5);
          float lacquer=smoothstep(.907,.922,streak)*(1.-smoothstep(.955,.994,streak));
          col=paint*(.54+.47*wrap)+vec3(.013,.011,.025);
          col+=vec3(.118,.106,.112)*highlight*(.7+mapCoord.x*.35);
          col+=vec3(.95,.82,.74)*strand*(.43+highlight)*(1.-smoothstep(.68,1.9,length(vEye)));
          col+=.053*pow(shine,25.)+vec3(.043,.036,.042)*lacquer;
          col+=vec3(.049,.036,.057)*smoothstep(.52,.8,crest);
        #endif
        float brush=.6*crest+.4*smoothstep(.425,.53,crest);
        col+=brush*(warm*sun*(.39+.24*dusk)+cool*.090)*(1.-.76*skin);
        col*=1.-.29*(1.-skin)*(1.-smoothstep(.07,.168,facing));
        #ifdef LASH
          col=paint*(.69+.35*wrap);
        #endif
        col+=dusk*sun*sun*warm*.092;
      #endif
      gl_FragColor=vec4(col,1.);
    }`;
  window.applyKiyoneCel=(scene,meshes,studio)=>{
    const B=BABYLON, byMaterial=new Map();
    for(const mesh of meshes){
      const src=mesh.material;
      if(!src?.albedoColor || !mesh.skeleton) continue;
      if(!byMaterial.has(src)){
        const label=src.name,hair=/^Hair/.test(label),face=label==='Complexion';
        const named=hair||face;
        const mat=new B.ShaderMaterial(label+' • Moonlight',scene,{vertexSource,fragmentSource},{
          attributes:named?['position','normal','uv']:['position','normal'],
          uniforms:['world','view','projection','paint','metal','silk','dusk','skin','gloss','blink'],
          defines:named?['#define UV_MAP',face?'#define PORTRAIT':'#define HAIR']:label==='Lash'?['#define LASH']:
            /Wool|Twill|Hakama|PackInk/.test(label)?['#define WOOL']:[],
          samplers:face?['pigment']:[]
        });
        if(face){
          if(!src.albedoTexture) throw Error('Missing Kiyone pigment map');
          mat.setTexture('pigment',src.albedoTexture);
          const lids=mesh.skeleton.bones.find(b=>b.name==='Lids');
          scene.onBeforeRenderObservable.add(()=>{
            const squash=lids?.getTransformNode()?.scaling.y ?? 1;
            mat.setFloat('blink',1-Math.min(squash,1));
          });
        }
        mat.setColor3('paint',src.albedoColor.toGammaSpace(true));
        mat.setFloat('metal',/Brass|Pollen|Steel|PearlLight/.test(label)?1:0);
        mat.setFloat('silk',/PlumSilk|Vermilion|Ribbon|Wine|Cherry/.test(label)?1:0);
        mat.setFloat('gloss',/Iris|Ice|Pack|OnyxDark/.test(label)?1:0);
        mat.setFloat('skin',/Skin|Ear$/.test(label)?1:0);
        mat.setFloat('dusk',studio?0:1);
        byMaterial.set(src,mat);
      }
      mesh.material=byMaterial.get(src);
    }
  };
})();
