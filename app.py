import http.server, os, re, urllib.request, urllib.error

PAGE = r"""<!doctype html><html lang="bn"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>কণ্ঠঘর</title>
<style>
:root{--bg:#10241d;--card:#19352b;--ink:#f3f1e4;--mute:#a9bfb3;--go:#f4b942}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 "Hind Siliguri",sans-serif;padding:16px 16px 90px}
h1{margin:0;font-size:28px}header{display:flex;justify-content:space-between;align-items:center}
section{display:none}section.on{display:block}
input,textarea,select,button{font:inherit;width:100%;margin:6px 0;padding:12px;border-radius:10px;border:1px solid #35584a;background:var(--card);color:var(--ink)}
textarea{height:220px}button{cursor:pointer}.go{background:var(--go);color:#201500;border:0;font-weight:700}
header button{width:auto}.row{border-bottom:1px solid #35584a;padding:12px 0}audio{width:100%}a{color:var(--go)}
p{color:var(--mute)}[type=checkbox]{width:auto;margin-right:8px}
nav{position:fixed;bottom:0;left:0;right:0;display:flex;background:var(--card);padding:4px}
nav button{border:0;margin:0}nav .on{color:var(--go);font-weight:700}
#msg{position:sticky;top:0;background:var(--go);color:#201500;padding:8px;display:none;border-radius:8px}
</style>
<header><h1>কণ্ঠঘর</h1><button id="keyBtn">API key</button></header><div id="msg" role="status"></div>
<select id="provider" aria-label="সার্ভিস"><option value="fish">Fish Audio</option><option value="cartesia">Cartesia</option></select>
<section id="studio" class="on"><select id="voice" aria-label="ভয়েস"></select>
<textarea id="text" placeholder="বাংলা লেখা এখানে দিন"></textarea><p id="count">০ অক্ষর</p>
<input type="file" id="txt" accept=".txt" aria-label="TXT ফাইল">
<select id="model"><option value="s2.1-pro-free">ফ্রি মডেল</option><option value="s2.1-pro">পেইড মডেল (ক্রেডিট কাটবে)</option></select>
<button class="go" id="speak">অডিও বানান</button><div id="latest"></div></section>
<section id="clone"><p>শান্ত জায়গায় ১৫–৩০ সেকেন্ড স্বাভাবিকভাবে পড়ুন:</p>
<div class="row">আসসালামু আলাইকুম। আজ আমি আপনাদের একটি ছোট গল্প শোনাব। সকালে পাখির ডাকে গ্রামের ঘুম ভাঙে। আপনি কেমন আছেন? আশা করি দিনটা সুন্দর কাটছে!</div>
<button id="rec">রেকর্ড শুরু করুন</button><p>অথবা অডিও ফাইল দিন:</p><input type="file" id="file" accept="audio/*">
<audio id="preview" controls hidden></audio><input id="name" placeholder="ভয়েসের নাম">
<label><input type="checkbox" id="ok">এটা আমার নিজের গলা, অথবা যার গলা তিনি স্পষ্ট অনুমতি দিয়েছেন।</label>
<button class="go" id="make">ভয়েস ক্লোন করুন</button></section>
<section id="voices"><div id="vlist"></div></section>
<section id="library"><div id="llist"></div></section>
<nav><button data-t="studio" class="on">স্টুডিও</button><button data-t="clone">ক্লোন</button><button data-t="voices">ভয়েস</button><button data-t="library">লাইব্রেরি</button></nav>
<script>
const $=i=>document.getElementById(i);const isC=()=>$('provider').value==='cartesia',slot=()=>isC()?'cartKey':'fishKey';
$('provider').value=localStorage.getItem('provider')||'fish';let key=localStorage.getItem(slot())||'',sample,recorder,db;
const say=t=>{$('msg').textContent=t;$('msg').style.display=t?'block':'none'};
async function api(path,opt={}){
 if(!key)throw Error('আগে উপরের API key বাটনে key দিন');
 const r=await fetch((isC()?'/c':'/api')+path,{...opt,headers:{...opt.headers,Authorization:'Bearer '+key,'X-App':'1'}});
 if(!r.ok){const why={401:'API key ঠিক নয়',402:'ক্রেডিট বা পেইড প্ল্যান লাগবে',403:'এই সুবিধা আপনার প্ল্যানে নেই',429:'অনেক অনুরোধ, একটু পরে চেষ্টা করুন'}[r.status];throw Error(why||'সমস্যা '+r.status+': '+(await r.text()).slice(0,200))}
 return r}
const run=(btn,fn)=>async()=>{if(btn)btn.disabled=true;try{await fn()}catch(e){say(e.message)}if(btn)btn.disabled=false};
function show(t){document.querySelectorAll('section,nav button').forEach(e=>e.classList.toggle('on',e.id===t||e.dataset.t===t));if(t==='library')library()}
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>show(b.dataset.t));
function el(tag,props,parent){const e=Object.assign(document.createElement(tag),props);parent.append(e);return e}
async function voices(){
 const j=await(await api(isC()?'/voices?is_owner=true&limit=100':'/model?self=true&page_size=50')).json();
 if(isC())j.items=j.data.map(v=>({_id:v.id,title:v.name}));
 $('voice').replaceChildren();$('vlist').replaceChildren();
 for(const v of j.items){el('option',{value:v._id,textContent:v.title},$('voice'));
  const d=el('div',{className:'row',textContent:v.title},$('vlist'));
  el('button',{textContent:'স্টুডিওতে ব্যবহার করুন',onclick:()=>{$('voice').value=v._id;show('studio')}},d);
  el('button',{textContent:'মুছে ফেলুন',onclick:e=>{if(e.target.dataset.sure)run(e.target,async()=>{await api((isC()?'/voices/':'/model/')+v._id,{method:'DELETE'});await voices()})();else{e.target.dataset.sure=1;e.target.textContent='নিশ্চিত? আবার চাপুন'}}},d)}
 if(!j.items.length)el('p',{textContent:'এখনো কোনো ভয়েস নেই। ক্লোন ট্যাবে বানান।'},$('vlist'))}
$('keyBtn').onclick=()=>{show('studio');if($('keyIn'))return;say('');$('msg').style.display='none';
 const i=el('input',{id:'keyIn',type:'password',placeholder:(isC()?'Cartesia':'Fish Audio')+' API key',value:key},$('msg').parentNode);$('msg').after(i);
 const b=el('button',{className:'go',textContent:'সেভ করুন'},document.body);i.after(b);
 b.onclick=run(b,async()=>{key=i.value.trim();await voices();localStorage.setItem(slot(),key);i.remove();b.remove();say('key ঠিক আছে')})};
$('rec').onclick=run(null,async()=>{
 if(recorder&&recorder.state==='recording')return recorder.stop();
 const s=await navigator.mediaDevices.getUserMedia({audio:true}),parts=[];recorder=new MediaRecorder(s);
 let n=0;const timer=setInterval(()=>$('rec').textContent='থামান ('+(++n)+' সেকেন্ড)',1000);
 recorder.ondataavailable=e=>parts.push(e.data);
 recorder.onstop=run(null,async()=>{clearInterval(timer);s.getTracks().forEach(t=>t.stop());$('rec').textContent='আবার রেকর্ড করুন';use(await wav(new Blob(parts)))});
 recorder.start();$('rec').textContent='থামান'});
async function wav(blob){
 const c=new AudioContext(),a=await c.decodeAudioData(await blob.arrayBuffer()),d=a.getChannelData(0),v=new DataView(new ArrayBuffer(44+d.length*2));c.close();
 const str=(o,s)=>[...s].forEach((ch,i)=>v.setUint8(o+i,ch.charCodeAt(0)));
 str(0,'RIFF');v.setUint32(4,36+d.length*2,true);str(8,'WAVEfmt ');v.setUint32(16,16,true);v.setUint16(20,1,true);v.setUint16(22,1,true);v.setUint32(24,a.sampleRate,true);v.setUint32(28,a.sampleRate*2,true);v.setUint16(32,2,true);v.setUint16(34,16,true);str(36,'data');v.setUint32(40,d.length*2,true);
 d.forEach((x,i)=>v.setInt16(44+i*2,Math.max(-1,Math.min(1,x))*32767,true));
 return new File([v],'sample.wav',{type:'audio/wav'})}
function use(f){sample=f;$('preview').src=URL.createObjectURL(f);$('preview').hidden=false}
$('file').onchange=e=>e.target.files[0]&&use(e.target.files[0]);
$('make').onclick=run($('make'),async()=>{
 if(!sample||!$('name').value.trim()||!$('ok').checked)throw Error('অডিও, নাম আর অনুমতির টিক, তিনটাই দিন');
 say('ক্লোন হচ্ছে…');const f=new FormData();
 const title=$('name').value.trim();
 for(const [k,v] of Object.entries(isC()?{name:title,language:'bn',access:'private'}:{type:'tts',title,train_mode:'fast',visibility:'private'}))f.append(k,v);
 f.append(isC()?'clip':'voices',sample);const j=await(await api(isC()?'/voices/clone':'/model',{method:'POST',body:f})).json();
 await voices();$('voice').value=j._id||j.id;$('ok').checked=false;show('studio');say('ভয়েস তৈরি হয়েছে')});
function split(t){const out=[];let cur='';
 for(const s of t.match(/[^।?!.\n]+[।?!.\n]*/g)||[]){
  if(cur&&(cur+s).length>400){out.push(cur);cur=''}
  cur+=s;while(cur.length>600){let i=cur.lastIndexOf(' ',500);if(i<1)i=500;out.push(cur.slice(0,i));cur=cur.slice(i)}}
 if(cur.trim())out.push(cur);return out}
$('text').oninput=()=>$('count').textContent=$('text').value.length.toLocaleString('bn')+' অক্ষর';
$('txt').onchange=async e=>{if(e.target.files[0]){$('text').value=await e.target.files[0].text();$('text').oninput()}};
$('speak').onclick=run($('speak'),async()=>{
 const chunks=split($('text').value.trim()),id=$('voice').value;
 if(!id||!chunks.length)throw Error('ভয়েস বাছুন আর লেখা দিন');
 const parts=[];for(const [i,c] of chunks.entries()){say('তৈরি হচ্ছে: '+(i+1)+'/'+chunks.length);
  const r=await api(isC()?'/tts/bytes':'/v1/tts',{method:'POST',headers:{'Content-Type':'application/json',...(isC()?{}:{model:$('model').value})},body:JSON.stringify(isC()?{model_id:'sonic-3.6',transcript:c,voice:{mode:'id',id},language:'bn',output_format:{container:'mp3',sample_rate:44100,bit_rate:128000}}:{text:c,reference_id:id,format:'mp3'})});
  parts.push(await r.blob())}
 const item={title:chunks[0].slice(0,40),blob:new Blob(parts,{type:'audio/mpeg'})};
 $('latest').replaceChildren();card(item,$('latest'));say('অডিও তৈরি');
 db.transaction('a','readwrite').objectStore('a').add(item)});
function card(item,parent){const d=el('div',{className:'row',textContent:item.title},parent),u=URL.createObjectURL(item.blob);
 el('audio',{controls:true,src:u},d);el('a',{href:u,download:'voice-'+Date.now()+'.mp3',textContent:'ডাউনলোড করুন'},d);return d}
function library(){$('llist').replaceChildren();db.transaction('a').objectStore('a').getAll().onsuccess=e=>{
 for(const item of e.target.result.reverse()){const d=card(item,$('llist'));
  el('button',{textContent:'মুছে ফেলুন',onclick:()=>{db.transaction('a','readwrite').objectStore('a').delete(item.id).onsuccess=library}},d)}}}
const o=indexedDB.open('kontho',1);o.onupgradeneeded=()=>o.result.createObjectStore('a',{keyPath:'id',autoIncrement:true});o.onsuccess=()=>db=o.result;
function switched(){localStorage.setItem('provider',$('provider').value);key=localStorage.getItem(slot())||'';$('model').hidden=isC();$('voice').replaceChildren();$('vlist').replaceChildren();
 if($('keyIn')){$('keyIn').nextSibling.remove();$('keyIn').remove()}
 if(key){say('');run(null,voices)()}else say('শুরু করতে API key দিন')}
$('provider').onchange=switched;switched();
</script></html>"""

class App(http.server.BaseHTTPRequestHandler):
    def reply(self, code, body, kind):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def proxy(self):
        cart = self.path.startswith("/c/")
        path = self.path[2 if cart else 4:]
        rule = r"/tts/bytes|/voices/clone|/voices(\?[\w=&]+|/[\w-]+)?" if cart else r"/v1/tts|/model(\?[\w=&]+|/\w+)?"
        if not self.path.startswith(("/api/", "/c/")) or not re.fullmatch(rule, path) or self.headers.get("X-App") != "1":
            return self.reply(404, b"not found", "text/plain")
        host = "https://api.cartesia.ai" if cart else "https://api.fish.audio"
        size = int(self.headers.get("Content-Length") or 0)
        req = urllib.request.Request(host + path, method=self.command,
                                     data=self.rfile.read(size) if size else None)
        for h in ("Authorization", "Content-Type", "model"):
            if self.headers.get(h):
                req.add_header(h, self.headers[h])
        if cart:
            req.add_header("Cartesia-Version", "2026-03-01")
        req.add_header("User-Agent", "konthoghor/1.0")
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                self.reply(r.status, r.read(), r.headers.get("Content-Type", "application/json"))
        except urllib.error.HTTPError as e:
            self.reply(e.code, e.read(), "text/plain")
        except Exception as e:
            self.reply(502, str(e).encode(), "text/plain")

    def do_GET(self):
        if self.path == "/":
            return self.reply(200, PAGE.encode(), "text/html; charset=utf-8")
        self.proxy()

    do_POST = do_DELETE = proxy

port = int(os.environ.get("PORT", 8000))
print("Running on port", port)
http.server.ThreadingHTTPServer(("0.0.0.0" if "PORT" in os.environ else "127.0.0.1", port), App).serve_forever()
