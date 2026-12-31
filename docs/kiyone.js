// Kiyone's three-tone palette. All weights and poses stay on the original GLB meshes.
(() => {
  'use strict';
  const vertexSource = `
    precision highp float;
    attribute vec3 position;
    attribute vec3 normal;
    uniform mat4 world, view, projection;
    uniform float hair;
    uniform vec3 head;
    varying vec3 vNormal, vEye, vContour;
    #include<bonesDeclaration>
    void main(void) {
      mat4 finalWorld = world;
      #include<bonesVertex>
      mat4 eye = view * finalWorld;
      vec4 p = eye * vec4(position, 1.0);
      mat3 basis = mat3(eye);
      // The blink bone scales the eyelids. Correct its normal as well.
      vec3 scaled = normal / max(vec3(.00001),vec3(dot(basis[0],basis[0]),
                         dot(basis[1],basis[1]),dot(basis[2],basis[2])));
      vec3 N = normalize(basis * scaled);
      // A second, smooth contour across the whole bob. It catches sunset
      // around the head without turning every overlapping lock into gold.
      vec3 roll = position - head;
      roll.y = max(roll.y,roll.y*.19);
      vContour = mix(N,basis*roll,hair);
      vNormal = mix(N,basis*roll*2.7,hair*.31);
      vEye = -p.xyz;
      gl_Position = projection * p;
    }
  `;
  const fragmentSource = `
    precision highp float;
    varying vec3 vNormal, vEye, vContour;
    uniform vec3 paint;
    uniform float soft, metal, trim, dusk, silk, skin;

    void main(void) {
      // Camera-relative lights keep the eyes readable through a full orbit.
      vec3 n = normalize(vNormal);
      vec3 v = normalize(vEye);
      vec3 contour = normalize(vContour);
      float facing = abs(dot(contour,v));
      float light = dot(n, normalize(vec3(-.43,.71,.51)));
      float diffuse = smoothstep(-.18,-.045,light);
      float highlight = smoothstep(.60,.73,light);
      vec3 shadow = paint * vec3(.73,.66,.81) + vec3(.022,.015,.047);
      vec3 mid = paint * vec3(1.0,.99,1.0) + vec3(.024,.021,.048);
      vec3 sun = paint * vec3(1.07,1.055,1.) + vec3(.067,.054,.072);
      vec3 cel = mix(mix(shadow,mid,diffuse),sun,highlight);
      // Cool reflected snow on the lower planes of clothing.
      cel += vec3(.027,.023,.047)*smoothstep(.37,.86,-n.y);
      cel += vec3(.031,.021,.017)*light;
      // Warm skin and small facial details get a gentler shade transition.
      cel = mix(cel,paint+vec3(.023,.033,.037),soft);
      // Broader transitions across the curved cheeks. A warm penumbra
      // separates the nose and jaw from the cool uplight off the snow.
      if(skin>.5){
        float key=dot(n,normalize(vec3(-.52,.58,.56)));
        float lightSide=smoothstep(-.28,.012,key);
        float glint=smoothstep(.64,.88,key);
        vec3 warm=paint*vec3(.955,.833,.881)+vec3(.007,.021,.038);
        vec3 cream=paint+vec3(.013,.025,.026);
        cel=mix(warm,cream,lightSide) + vec3(.041,.045,.049)*key;
        cel+=vec3(.017,.035,.049)*glint;
        cel-=vec3(.018,.058,.042)*(1.-smoothstep(.08,.74,facing));
        cel+=vec3(.014,.042,.074)*smoothstep(.42,.92,-n.y);
      }
      // Hard specular flashes on gold thread and hardware.
      vec3 h = normalize(vec3(-.32,.58,.31)+v);
      cel += metal * vec3(.22,.25,.30) * smoothstep(.87,.91,dot(h,n));
      cel += silk * vec3(.085,.069,.062) * smoothstep(.91,.96,dot(h,n));

      // A thin illuminated contour fades into ink at the silhouette.
      // This stays in the same pass as the colour, including on mobile.
      float sunset = smoothstep(-.12,.83,dot(contour,vec3(.69,.72,0.)));
      float sky = smoothstep(.25,.97,dot(contour,vec3(-.88,.48,0.)));
      float edge = 1.0-smoothstep(.215,.32,facing);
      float bounce = 1.0-smoothstep(.15,.54,facing);
      float ink = 1.0-smoothstep(.045,.13,facing);
      cel += trim*bounce*vec3(.17,.16,.22)*sky;
      cel += trim*bounce*vec3(.20,.094,.060)*sunset;
      cel = mix(cel,vec3(1.,.76,.51),edge*sunset*trim*dusk);
      cel = mix(cel,vec3(.10,.055,.133)+paint*.14,ink*trim);
      gl_FragColor = vec4(cel,1.);
    }
  `;
  window.applyKiyoneCel = (scene, meshes, studio) => {
    const B = window.BABYLON, byMaterial = new Map();
    // The two stances have different head centres in bind space.
    const bob = meshes.find(m => m.material?.name === 'Hair');
    const head = bob ? bob.getBoundingInfo().boundingBox.center.clone() : B.Vector3.Zero();
    for (const mesh of meshes) {
      const src = mesh.material;
      if (!src || !src.albedoColor || src.albedoTexture || !mesh.skeleton) continue;
      if (!byMaterial.has(src)) {
        const toon = new B.ShaderMaterial(src.name + ' • Cel', scene,
          {vertexSource, fragmentSource}, {
            attributes: ['position','normal'],
            uniforms: ['world','view','projection','paint','soft','metal','trim','dusk','silk','skin','hair','head']
          });
        const skin = /Skin|Blush/.test(src.name);
        const detail = /Eye|Iris|Honey|Ice|Lash|Brow/.test(src.name);
        const black = /Onyx/.test(src.name);
        const hair = bob && /Hair|Indigo|Espresso|Glaze/.test(src.name);
        toon.setVector3('head', head);
        toon.setFloat('hair', hair ? 1 : 0);
        toon.setColor3('paint', src.albedoColor.toGammaSpace(true));
        toon.setFloat('skin', skin ? 1 : 0);
        toon.setFloat('soft', detail ? .78 : skin ? .64 : black ? .14 : 0);
        toon.setFloat('metal', !detail && /Brass|Steel|Gold/.test(src.name) ? 1 : 0);
        toon.setFloat('silk', /Cherry|Wine|Ribbon/.test(src.name) ? 1 : 0);
        toon.setFloat('trim', detail ? .10 : skin ? .52 : black ? .41 : hair ? .76 : 1);
        toon.setFloat('dusk', studio ? .70 : .95);
        byMaterial.set(src, toon);
      }
      mesh.material = byMaterial.get(src);
    }
  };
})();
