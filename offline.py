"""Pack game, studio, licenses, engine and both skinned models. No packages required."""
import base64, json, re, sys
from pathlib import Path
base=Path(__file__).resolve().parent
web=base/'docs'
vendor=web/'vendor'
def quote(value):
    return json.dumps(value,ensure_ascii=False).replace('<','\\u003c')
def read(f):return f.read_text(encoding="utf8")
def model(name):return base64.b64encode((web/'assets'/('Kiyone-'+name+'.glb')).read_bytes()).decode()
def unpack(name):
    page=read(web/name)
    styles=re.search('<style>(.*?)</style>',page,re.S)[1]
    body=page.split('<body>')[1].split('</body>')[0]
    code='\n'.join(re.findall('<script>(.*?)</script>',body,re.S))
    markup=re.sub('<script>.*?</script>','',body,flags=re.S)
    markup=markup.replace('href="studio.html"','href="#studio"').replace('href="index.html"','href="#game"')
    for art in ('alpenglow.webp','alpenglow-tall.webp'):
        data=base64.b64encode((web/'assets'/art).read_bytes()).decode()
        markup=markup.replace('assets/'+art,'data:image/webp;base64,'+data)
    code=code.replace('"assets/Kiyone-Board.glb"','unpackModel("Board")').replace('"assets/Kiyone-Skis.glb"','unpackModel("Skis")')
    assert '.glb"' not in code.replace('pluginExtension:".glb"','')
    return "document.getElementById('theme').textContent="+quote(styles)+";\ndocument.body.innerHTML="+quote(markup)+";\n"+code
page='''<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>小潔・月海滑行 ｜ D.E.A.</title><style id="theme"></style>
'''
for src in (vendor/'babylon.js',vendor/'babylon.glTFFileLoader.min.js',web/'kiyone.js',web/'alpine.js'):
    js=read(src)
    assert '</script' not in js.lower()
    page+='<script>\n'+js+'\n</script>\n'
notice='\n'.join(read(vendor/f) for f in ['NOTICE.txt','license.txt','loader-license.txt'])
page+='<script type="text/plain" id="third-party-notices">'+notice+'</script>\n'
page+='</head><body><script>\n'
page+='const models='+quote({n:model(n) for n in ['Board','Skis']})+';\n'
page+='''function unpackModel(id){return Uint8Array.from(atob(models[id]),ch=>ch.charCodeAt(0))}
window.addEventListener('hashchange',()=>location.reload());
window.packedSnow=true;
if(['','#studio','#studio-skis','#face','#jacket'].includes(location.hash)){
  document.title='小潔 ｜ 雪境試裝室';
  mountStudio()
}else{mountSlope()}
function mountStudio(){
'''+unpack('studio.html')+'\n}\nfunction mountSlope(){\n'+unpack('index.html')+'\n}\n</script></body></html>'
Path(sys.argv[1] if len(sys.argv)>1 else 'Moon-Tide.html').write_text(page,encoding="utf8")
