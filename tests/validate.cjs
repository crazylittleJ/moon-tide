// npm install gltf-validator@2.0.0-dev.3.10
const fs=require('node:fs'), validator=require('gltf-validator');
const crypto=require('node:crypto'),assert=require('node:assert/strict');
(async function(){
  const path=process.argv[2]||'docs/assets/Kiyone-Board.glb', buf=fs.readFileSync(path);
  const report=await validator.validateBytes(buf,{maxIssues:100});
  const doc=JSON.parse(buf.subarray(20,20+buf.readUInt32LE(12)).toString());
  const meshes=doc.meshes.map(m=>({name:m.name,primitives:m.primitives.length,
    triangles:m.primitives.reduce((s,p)=>{
      assert.equal(p.mode??4,4);
      assert.ok(p.attributes.JOINTS_0!==undefined && p.attributes.WEIGHTS_0!==undefined);
      return s+doc.accessors[p.indices].count/3;
    },0)}));
  const clip=doc.animations.find(a=>a.name==='Glide');
  const times=clip.samplers.map(s=>doc.accessors[s.input]);
  const duration=Math.max(...times.map(a=>a.max[0]));
  assert.equal(duration,2);
  assert.equal(Math.min(...times.map(a=>a.min[0])),0);
  assert.ok(!doc.buffers.some(b=>b.uri));
  assert.equal(doc.images.length,1);
  const portrait=doc.materials.findIndex(m=>m.name==='Complexion');
  const texture=doc.materials[portrait].pbrMetallicRoughness.baseColorTexture;
  const image=doc.images[doc.textures[texture.index].source];
  assert.ok(image.uri===undefined && Number.isInteger(image.bufferView));
  assert.equal(image.mimeType,'image/jpeg');
  const face=doc.meshes.flatMap(m=>m.primitives).find(p=>p.material===portrait);
  assert.ok(Number.isInteger(face.attributes.TEXCOORD_0));
  console.log(JSON.stringify({
    sha256:crypto.createHash("sha256").update(buf).digest("hex"),bytes:buf.length,
    validator:validator.version(),issues:report.issues,meshes,
    triangles:meshes.reduce((s,m)=>s+m.triangles,0),
    materials:doc.materials.map(m=>m.name),bones:doc.skins[0].joints.map(i=>doc.nodes[i].name),
    clips:doc.animations.map(a=>a.name),duration
  },null,2));
  assert.equal(report.issues.numErrors+report.issues.numWarnings,0);
})().catch(e=>{console.error(e);process.exitCode=1});
