// Kiyone • two-tone cel shading with ink outlines, shared by the course and the studio.
// Every cel material carries its own shade colour, threshold and softness in the GLB
// (material extras), so a colour changed in the model script changes here as well.
(() => {
  'use strict';
  const vertexSource=`
    precision highp float;
    attribute vec3 position,normal;
    attribute vec2 uv;
    uniform mat4 world,view,projection;
    uniform float pixel;
    varying vec3 vNormal,vEye;
    varying vec2 vUV;
    #include<bonesDeclaration>
    void main(){
      mat4 finalWorld=world;
      #include<bonesVertex>
      mat4 eye=view*finalWorld;
      vec3 local=position;
      #ifdef OUTLINE
      // The GLB holds a finished outline shell. Redraw its width in pixels:
      // never lost on the slope, never heavy in the close-up.
      float ink=uv.x*.01,px=pixel*length((eye*vec4(position,1.)).xyz);
      local+=normal*(1.-uv.y)*(clamp(ink,.95*px,3.1*px)-ink);
      #endif
      vec4 p=eye*vec4(local,1.);
      mat3 basis=mat3(eye);
      vec3 scaled=normal/max(vec3(.0001),vec3(dot(basis[0],basis[0]),dot(basis[1],basis[1]),dot(basis[2],basis[2])));
      vNormal=normalize(basis*scaled);
      vEye=-p.xyz;
      vUV=uv;
      gl_Position=projection*p;
    }`;
  const fragmentSource=`
    #extension GL_OES_standard_derivatives : enable
    precision highp float;
    varying vec3 vNormal,vEye;
    varying vec2 vUV;
    uniform vec3 paint,shade;
    uniform float threshold,softness,light,metal,dusk;
    #ifdef ATLAS
    uniform sampler2D atlas;
    uniform float decoded;
    // Babylon samples an sRGB texture as linear light wherever the browser can.
    vec3 display(vec3 c){
      return mix(c,mix(c*12.92,1.055*pow(max(c,vec3(.0001)),vec3(1./2.4))-.055,step(.0031308,c)),decoded);
    }
    #endif
    void main(){
      vec3 col=paint;
      float lit=1.;
      #ifdef ATLAS
      col*=display(texture2D(atlas,vUV).rgb);
      #endif
      #ifdef CEL
        vec3 n=normalize(vNormal),v=normalize(vEye);
        vec3 key=normalize(vec3(-.46,.62,.64));
        #ifdef ATLAS
        float bias=0.;
        #else
        float bias=vUV.x*2.-1.;
        #endif
        float tone=(.5+.5*dot(n,key))*light+bias;
        float blur=max(softness,fwidth(tone)*.75);
        lit=smoothstep(threshold-blur,threshold+blur,tone);
        #ifdef ATLAS
        // The fringe already casts a painted shadow on the face. Do not darken it twice.
        col=mix(min(col,max(col*shade,vec3(.965,.804,.733))),col,lit);
        #else
        col=mix(shade,col,lit);
        #endif
        col+=metal*lit*vec3(.20,.17,.10)*smoothstep(.90,.93,dot(n,normalize(v+key)));
        // A slim reflected edge: neutral in the studio, sunset gold on the slope.
        float edge=smoothstep(.56,.70,1.-abs(dot(n,v)));
        float sun=edge*smoothstep(.05,.40,dot(n,normalize(vec3(.62,.52,-.46))));
        col+=sun*mix(vec3(.065,.055,.052),vec3(.55,.33,.20),dusk)*mix(1.,.35,step(.6,paint.g));
      #endif
      // Twilight from the snow and the sky, a little stronger in the shaded tone.
      col=mix(col,col*vec3(.90,.845,1.0)+vec3(.012,.006,.032),dusk*(1.-.45*lit));
      gl_FragColor=vec4(col,1.);
    }`;
  const uniforms=['world','view','projection','pixel','paint','shade','threshold','softness','light','metal','dusk','decoded'];
  window.applyKiyoneCel=(scene,meshes,studio)=>{
    const B=BABYLON, byMaterial=new Map(), shells=[];
    for(const mesh of meshes){
      const src=mesh.material;
      if(!src?.albedoColor || !mesh.skeleton) continue;
      if(!byMaterial.has(src)){
        const label=src.name,outline=/^Outline/.test(label);
        const tone=src.metadata?.gltf?.extras;
        if(/^(Complexion|Paint)$/.test(label) && !src.albedoTexture) throw Error('Missing Kiyone atlas');
        const defines=[];
        if(outline) defines.push('#define OUTLINE');
        if(src.albedoTexture) defines.push('#define ATLAS');
        if(tone?.shade) defines.push('#define CEL');
        const mat=new B.ShaderMaterial(label+' • Moonlight',scene,{vertexSource,fragmentSource},{
          attributes:['position','normal','uv'],uniforms,defines,samplers:src.albedoTexture?['atlas']:[]
        });
        if(src.albedoTexture){
          mat.setTexture('atlas',src.albedoTexture);
          mat.setFloat('decoded',src.albedoTexture.gammaSpace?0:1);
        }
        mat.setColor3('paint',src.albedoColor.toGammaSpace(true));
        mat.setColor3('shade',tone?.shade?B.Color3.FromHexString(tone.shade):B.Color3.White());
        mat.setFloat('threshold',tone?.threshold??.5);
        mat.setFloat('softness',tone?.softness??.02);
        mat.setFloat('light',tone?.light??1);
        mat.setFloat('metal',/Brass|Pollen|Steel/.test(label)?1:0);
        mat.setFloat('dusk',studio?0:1);
        mat.setFloat('pixel',.001);
        if(outline) shells.push(mat);
        byMaterial.set(src,mat);
      }
      mesh.material=byMaterial.get(src);
    }
    // World size of one pixel at one metre, for the outline width.
    scene.onBeforeRenderObservable.add(()=>{
      const pixel=2*Math.tan(scene.activeCamera.fov/2)/scene.getEngine().getRenderHeight();
      for(const mat of shells) mat.setFloat('pixel',pixel);
    });
  };
})();
