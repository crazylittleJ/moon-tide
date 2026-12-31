"""Test the same full input replays on two served copies without editing either."""
from functools import partial
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
import os
import re
import argparse
from playwright.sync_api import sync_playwright

CANDIDATE = Path(__file__).resolve().parents[1] / 'docs'
CHROMIUM = os.environ.get('CHROMIUM') or None
# All calls to paint() in a replay run in one JS task, without any intervening
# animation frames or wall-clock deltas. Drive the actual handlers and game loop.
PROBE = r"""
window.replayCourse = () => {
  const track = {
    seed: REPLAY_SEED, slope, danger:danger.map(o=>[o.d,o.x]),
    stars:bits.map(o=>[o.d,o.x]),
    curve:Array.from({length:2401}, (_,i)=>[middle(i/4),lane(i/4)])
  };
  const key=(code,down=true)=>window.dispatchEvent(new KeyboardEvent(down?'keydown':'keyup',{code,cancelable:true}));
  const tap=code=>{key(code);key(code,false)};
  const record=()=>[mode,d,x,v,zHeight,jumpTime,score,hit,bits.map(o=>o.taken?1:0).join('')];
  const traces = {};
  const totals = {};
  // Synthetic pointer IDs cannot be captured. Simulate the captured target.
  world.setPointerCapture=()=>{};
  const pointer=(type,offset)=>world.dispatchEvent(new PointerEvent('pointer'+type,{
    pointerId:321,pointerType:'touch',clientX:innerWidth/2+offset*min(innerWidth,innerHeight)*.078
  }));
  for(const label of ['coast','steer','drag']){
    $('play').click();
    if(mode!=='riding'||d!==0||score!==0||bits.some(o=>o.taken))throw Error('Bad restart');
    const frames=traces[label]=[];
    let hits=0,jumps=0,bypasses=0,high=0;
    if(label==='drag')pointer('down',0);
    for(let frame=0; frame<4400 && mode==='riding'; frame++){
      if(label==='steer'){
        const step=frame%188;
        if(step===40) key('ArrowRight');
        if(step===82) key('ArrowRight',false);
        if(step===96) key('KeyA');
        if(step===182) key('KeyA',false);
        if(step===7) key('KeyD');
        if(step===51) key('KeyD',false);
        if(frame%146===93) tap('Space');
        if(frame===213){
          tap('KeyP');
          const frozen=JSON.stringify(record());
          paint(1/60);
          if(mode!=='paused'||frozen!==JSON.stringify(record()))throw Error('Failed pause');
          tap('Escape');
        }
      }
      if(label==='drag'){
        pointer('move',4.6*sin(frame*.019));
        if(frame%81===46)tap('Space');
      }
      if(jumpTime===0)jumps++;
      const before=d,prevHit=hit;
      const dt=label==='drag'?[1/30,1/40,1/60,1/45,1/20][frame%5]:1/60;
      paint(dt);
      if(hit>prevHit)hits++;
      high=max(high,zHeight);
      if(zHeight>1.4 && danger.some(o=>o.d>before&&o.d<=d&&abs(o.x-x)<.9))bypasses++;
      frames.push(record());
    }
    if(mode!=='finish'||d!==600||$('meters').textContent!=='600')throw Error('Missing finish');
    totals[label]={frames:frames.length,hits,jumps,bypasses,pickups:bits.filter(o=>o.taken).length,score};
    if(label!=='coast' && (high<2.35||!jumps))throw Error('No full jump');
  }
  return JSON.stringify({track,totals,traces});
};
"""

class Local(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

def exercise(browser, site, skis):
    source=(site/'index.html').read_text()
    seed=re.search(r'\br\s*=\s*randomer\((\d+)\)', source.split('async function boot()',1)[1]).group(1)
    marker="setState('ready');"
    assert source.count(marker)==1
    code=source.replace(marker, PROBE.replace('REPLAY_SEED',seed)+marker)
    handler=partial(Local,directory=str(site))
    with ThreadingHTTPServer(('127.0.0.1',0),handler) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        errors=[]
        try:
            url=f'http://127.0.0.1:{server.server_port}/'
            page=browser.new_page(viewport=({'width':390,'height':844} if skis else {'width':1024,'height':640}),has_touch=skis,is_mobile=skis)
            page.on('pageerror',lambda err: errors.append(str(err)))
            page.on('console',lambda msg: errors.append(msg.text) if msg.type=='error' else None)
            page.route(url,lambda route: route.fulfill(content_type='text/html',body=code))
            page.goto(url+('#skis' if skis else ''))
            page.wait_for_function("window.replayCourse && !document.getElementById('play').disabled", timeout=90000)
            assert ('雙板' if skis else '單板') in page.locator('#world').get_attribute('aria-label')
            out=json.loads(page.evaluate("window.replayCourse()"))
            assert not errors, errors
            page.close()
            return out
        finally:
            if errors: print(errors)
            server.shutdown()

def compare(base, candidate):
    for block in ['track','traces','totals']:
        assert list(base[block]) == list(candidate[block])
        for label,val in base[block].items():
            alt=candidate[block][label]
            if val!=alt:
                if type(val) is list:
                    for i,(a,b) in enumerate(zip(val,alt)):
                        if a!=b:
                            raise AssertionError((block,label,'index',i,a,b))
                    raise AssertionError((block,label,len(val),len(alt)))
                raise AssertionError((block,label,val,alt))

if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline_docs', type=Path, help='Path to the previous build’s docs directory')
    ORIGINAL = parser.parse_args().baseline_docs.resolve()
    assert ORIGINAL != CANDIDATE.resolve() and (ORIGINAL / 'index.html').is_file()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,executable_path=CHROMIUM,args=['--enable-unsafe-swiftshader','--use-angle=swiftshader'])
        for skis in (False,True):
            base=exercise(browser,ORIGINAL,skis)
            candidate=exercise(browser,CANDIDATE,skis)
            compare(base,candidate)
            track=candidate['track']
            print('PASS', 'mobile skis' if skis else 'desktop board',
                  'seed',track['seed'],'samples',len(track['curve']),'crystals',len(track['danger']),
                  'stars',len(track['stars']),'layout_sha256',sha256(json.dumps(track).encode()).hexdigest())
            print('600 m replays', candidate['totals'])
        browser.close()
