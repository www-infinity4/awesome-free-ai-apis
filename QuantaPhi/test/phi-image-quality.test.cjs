'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const root=path.resolve(__dirname,'..');
const source=f=>fs.readFileSync(path.join(root,f),'utf8');

test('image builder and actions load with quality reviewer and learning in the correct order',()=>{
 const html=source('index.html');
 const order=['phi-visual-render.js','phi-image-learning.js','phi-image-builder.js','phi-image-actions.js'].map(f=>html.indexOf('/'+f+'?'));
 assert.ok(order.every(x=>x>=0));
 assert.deepEqual([...order].sort((a,b)=>a-b),order);
 assert.match(source('phi-image-builder.js'),/renderer\.review\(/);
 assert.match(source('phi-image-builder.js'),/data-pi-action/);
 assert.match(source('phi-image-builder.js'),/Fix image/);
 assert.match(source('phi-image-builder.js'),/Save image/);
 assert.doesNotMatch(source('phi-image-builder.js').split('const actions=make')[1].split('done.append(actions)')[0],/Share \+|Collect|Starred|Build more like this/);
});

test('finished image reviewer is a real vision endpoint, not dimension checking',()=>{
 const worker=source('workers/infinity-rogers/worker.js');
 assert.match(worker,/async function runImageReview/);
 assert.match(worker,/url\.pathname === "\/v1\/image-review"/);
 assert.match(worker,/type:"image_url",image_url:\{url:imageUri\}/);
 assert.match(worker,/Paint only the scene, objects, photography and visual design/);
 assert.match(source('phi-visual-render.js'),/composeExactText/);
 assert.match(source('phi-visual-render.js'),/\/v1\/image-review/);
});

test('only explicit endorsement becomes preference; download request is not verified save',()=>{
 const data=new Map();
 const storage={getItem:key=>data.get(key)||null,setItem:(key,value)=>data.set(key,value)};
 const window={};
 vm.runInNewContext(source('phi-image-learning.js'),{window,localStorage:storage,document:{readyState:'loading',addEventListener(){}}});
 const learning=window.PhiImageLearning;
 const artifact={id:'one',mode:'Image',prompt:'19th-century side-wheel steamboat'};
 assert.equal(learning.record(artifact,'save_requested'),true);
 assert.equal(learning.preferences('Image'),'');
 learning.record(artifact,'review',{issues:[{problem:'paddle assembly disconnected'}]});
 learning.record(artifact,'needs_fix');
 assert.match(learning.preferences('Image'),/paddle assembly disconnected/);
 learning.record(artifact,'star');
 assert.match(learning.preferences('Image'),/explicitly appreciated/);
 learning.record(artifact,'star_off');
 assert.doesNotMatch(learning.preferences('Image'),/explicitly appreciated/);
 learning.record(artifact,'looks_good');
 assert.match(learning.preferences('Image'),/explicitly appreciated/);
 assert.equal(learning.summary().length,1);
});


test('Infinite Book images can be viewed cleanly, attached, restored and shared with story text',()=>{
 const html=source('index.html');
 const code=source('phi-book-image-bridge.js');
 const book=source('infinite-book.js');
 const css=source('phi-book-illustrations.css');
 const files=['infinite-book.js','phi-image-builder.js','phi-image-actions.js','phi-book-image-bridge.js'];
 const positions=files.map(x=>html.indexOf('/'+x+'?'));
 assert.ok(positions.every(x=>x>=0),'all bridge prerequisites must load');
 assert.deepEqual(positions,[...positions].sort((a,b)=>a-b));
 assert.ok(html.includes('/phi-book-illustrations.css?'));
 assert.doesNotThrow(()=>new vm.Script(code),'bridge syntax should parse');
 assert.match(code,/indexedDB\.open\(databaseName,1\)/);
 assert.match(code,/storeName='stories'/);
 assert.match(code,/tx\.objectStore\(storeName\)\.put\(record\)/);
 assert.match(code,/URL\.revokeObjectURL\(currentObjectUrl\)/);
 assert.match(code,/showModal/);
 assert.match(css,/object-fit:contain/);
 assert.match(code,/attachGenerated/);
 assert.match(code,/hasStored/);
 assert.match(code,/window\.PhiVisualRender\.asBlob/);
 assert.match(code,/navigator\.canShare\(\{files:\[file\]\}\)/);
 assert.match(code,/navigator\.share\(\{title:story\.title,text:body,url,files:\[file\]\}\)/);
 assert.match(book,/dataset\.storyId = story\.id/);
 assert.match(book,/phi:story:render/);
 assert.match(book,/PhiBookImageBridge\?\.shareStory/);
 assert.match(book,/if \(!combined\.success\)/);
 assert.doesNotMatch(code,/QuantaStarCredit/,'bridge must never mint coins or credit shares itself');
 assert.match(book,/QuantaStarCredit\?\.\('share'/,'existing successful-share credit remains in book');
});

test('image safety flags are terminal and return actionable feedback without a retry loop',()=>{
 const worker=source('workers/infinity-rogers/worker.js');
 const matcher=worker.match(/if\((\/\\b3030\\b\|output has been flagged\|.*?\/i)\.test\(message\)\)\{/);
 assert.ok(matcher,'a provider flag check must be present in the model catch');
 const blocked=new vm.Script('('+matcher[1]+')').runInNewContext();
 assert.equal(blocked.test('3030: Your output has been flagged. Please choose another prompt / input image combination.'),true);
 assert.equal(blocked.test('Cloudflare temporarily unavailable'),false);
 assert.match(worker,/code:"image_input_flagged"/);
 assert.match(worker,/code:"image_input_invalid"/);
 assert.match(worker,/Do not try alternate prompts or models to work around the rejection/);
});

test('image rejection keeps the original inputs editable and offers photo removal',()=>{
 const builder=source('phi-image-builder.js');
 const adapter=source('phi-visual-render.js');
 const css=source('phi-image-builder.css');
 assert.match(adapter,/error\.code=String\(data\?\.code\|\|data\?\.error\|\|/);
 assert.match(builder,/error\?\.code==='image_input_flagged'/);
 assert.match(builder,/remove-source/);
 assert.match(builder,/remove-design/);
 assert.match(builder,/Edit description or photo/);
 assert.match(builder,/showFile\(null,kind\)/);
 assert.match(css,/\.pi-upload-slot/);
 assert.match(css,/\[hidden\]\{display:none!important\}/);
 const html=source('index.html');
 assert.match(html,/phi-image-builder\.js\?v=\d{8}-[\w-]+/);
 assert.match(html,/phi-visual-render\.js\?v=\d{8}-[\w-]+/);
});

test('search-generated sourced story is displayed after the overview assimilation',()=>{
 const book=source('infinite-book.js');
 const html=source('index.html');
 assert.match(book,/function placeSearchStory\(/);
 assert.match(book,/result\.append\(root\)/);
 assert.match(book,/window\.addEventListener\('quantaphi:search-start'/);
 assert.match(html,/infinite-book\.js\?v=\d{8}-[\w-]+/);
 // Layout must be deterministic before scripts run: no flash of the story above the overview.
 assert.ok(html.indexOf('id="result"') < html.indexOf('id="infiniteBook"'),'Overview must precede story card in the HTML');
 assert.ok(html.indexOf('id="infiniteBook"') < html.indexOf('id="phiImageBuilder"'),'Story and illustration come before the image builder');
 assert.match(book,/lastSearchQuery=query/,'search events must refresh the story even while the catalog initializes');
 assert.match(book,/const ready = searchMode \|\| requireFresh \? null : pickUnique/,'search-only Asteroids do not reuse unrelated prebuilt stories');
 assert.match(book,/if \(ready && current\?\.id !== ready\.id\) return/,'new sourced discoveries cannot overwrite another visible card');
});

test('completed story images automatically attach and update is not a redundant save',()=>{
 const bridge=source('phi-book-image-bridge.js');
 assert.match(bridge,/phi:image:build:done/);
 assert.match(bridge,/if\(finishedStory\?\.id\)void attach\(true\)/);
 assert.match(bridge,/attachGenerated/);
 assert.match(bridge,/visibleIllustration\?\.artifactId===data\?\.artifact\?\.id/);
 assert.match(bridge,/\[data-pi-action="fix"\]/);
 assert.match(bridge,/storeName='stories'/);
 assert.match(source('index.html'),/phi-book-image-bridge\.js\?v=\d{8}-[\w-]+/);
 assert.match(bridge,/\['remove','Clear image'\]/,'reader can clear a stored story illustration');
 assert.match(source('phi-image-builder.js'),/\['clear','Clear image'\]/,'builder can clear finished pixels independently');
 assert.match(source('phi-image-builder.js'),/if\(action==='clear'\)/,'clear has a real click handler');
 assert.match(source('phi-image-builder.css'),/Professional image studio/,'review card uses the professional blue palette');
});

test('one bounded automatic repair is scored against the original image',()=>{
 const builder=source('phi-image-builder.js');
 const worker=source('workers/infinity-rogers/worker.js');
 assert.match(builder,/let review=null,autoRefined=false/);
 assert.match(builder,/review\.status==='needs_work'/);
 assert.match(builder,/score<75/);
 assert.match(builder,/nextScore>firstScore/);
 assert.match(builder,/const prior=await renderer\.asBlob\(rawResult\)/);
 assert.match(builder,/No fake|pseudo-writing|fabricated letters|fake headlines/);
 assert.match(worker,/LETTERING CHECK/);
 assert.match(worker,/text-like textures are a high-severity issue/);
 assert.match(worker,/variants:\[renderDirection\]/);
 assert.doesNotMatch(worker,/variations of the prompt|const variants=\[/);
 assert.doesNotMatch(worker.slice(worker.indexOf(' const executionOnly='),worker.indexOf(' let lastError=null;')),/alien-language|pseudo-words|symbol rows/i);
 assert.match(worker,/Paint only the scene, objects, photography and visual design/);
 assert.match(source('index.html'),/phi-image-builder\.js\?v=\d{8}-[\w-]+/);
});

test('FLUX adapter sends true text-only requests and scales reference pixels, not just byte size',()=>{
 const adapter=source('phi-visual-render.js');
 const builder=source('phi-image-builder.js');
 assert.match(adapter,/async function fluxReference\(blob\)/);
 assert.match(adapter,/500\/Math\.max\(image\.width,image\.height\)/);
 assert.match(adapter,/const blob=source\?await fluxReference\(source\):null/);
 assert.match(adapter,/Typography is handled afterward in the browser/);
 assert.doesNotMatch(adapter,/Forbid fake writing, alien-language glyphs/);
 assert.match(adapter,/if\(blob\)body\.append\('image',blob,'subject-reference\.jpg'\)/);
 assert.match(adapter,/reference_mode',source\?'uploaded':design\?'style-only':'text-only'/);
 assert.doesNotMatch(adapter.slice(adapter.indexOf('async function render('),adapter.indexOf('async function validate(')),/neutralImage\(/);
 assert.match(builder,/window\.PhiImageAutoRefine===true&&review/);
 assert.match(builder,/error\?\.status===429\|\|error\?\.code==='provider_rate_limited'/);
});

test('Workers image route permits text-only generation with no synthetic image and style-only indices',async()=>{
 const workerSource=source('workers/infinity-rogers/worker.js');
// This test exercises the fetch router, not the Cloudflare-only BrainModels RPC
// re-export. A relative export cannot resolve from a data: URL in Node.
const isolated=require('./rogers-node-source.cjs')(workerSource);
assert.notEqual(isolated,workerSource,'Expected external RPC export in Worker source');
const worker=await import('data:text/javascript;base64,'+Buffer.from(isolated).toString('base64'));
 const calls=[];
 const env={
  AI:{run:async(model,args)=>{
   const form=await new Response(args.multipart.body,{headers:{'content-type':args.multipart.contentType}}).formData();
   calls.push({model,keys:[...form.keys()]});
   return {image:'ZmFrZS1pbWFnZQ=='};
  }},
  METER_DB:{prepare:()=>({bind:()=>({first:async()=>null,run:async()=>({})})})}
 };
 async function request(style=false){
  const form=new FormData();form.set('prompt','A clean drawing of a cherry tree at sunrise');form.set('mode','Image');
  form.set('reference_mode',style?'style-only':'text-only');
  if(style)form.set('design_reference',new File([new Uint8Array([255,216,255,217])],'style.jpg',{type:'image/jpeg'}));
  const response=await worker.default.fetch(new Request('https://infinity-rogers.marvaseater.workers.dev/v1/image',{
   method:'POST',headers:{origin:'https://quantaphi.org','X-Infinity-User':style?'test-style':'test-text'},body:form
  }),env,{});
  assert.equal(response.status,200);
  return response.json();
 }
 const textResult=await request(false);
 assert.equal(textResult.referenceMode,'text-only');
 assert.equal(calls[0].model,'@cf/black-forest-labs/flux-2-klein-4b');
 assert.deepEqual(calls[0].keys.includes('input_image_0'),false);
 assert.deepEqual(calls[0].keys.includes('input_image_1'),false);
 const styleResult=await request(true);
 assert.equal(styleResult.referenceMode,'style-only');
 assert.equal(calls[1].keys.includes('input_image_0'),true);
 assert.equal(calls[1].keys.includes('input_image_1'),false);
});

test('Asteroid presents GPT evidence narratives with a real reviewed image behind readable words',()=>{
 const book=source('infinite-book.js'),writer=source('infinite-book-discovery.js'),bridge=source('phi-book-image-bridge.js'),style=source('phi-electric-theme.css');
 assert.match(book,/strictGPT:true/);
 assert.match(book,/ASTEROID · ORIGINAL SOURCED STORY/);
 assert.match(book,/scheduleAutoIllustration\(story\)/);
 assert.match(book,/renderer\.render\(\{description:intention/);
 assert.match(book,/renderer\.review\(\{src:generated\.src/);
 assert.match(book,/review\?\.status==='good'/);
 assert.match(book,/bridge\.attachGenerated\(story,blob/);
 assert.match(bridge,/panel\.dataset\.review=approved/);
 assert.doesNotMatch(bridge,/throw Error\('Image has not passed visual review'\)/);
 assert.match(style,/ib-asteroid-rock/);
 assert.match(style,/ib-asteroid-shade/);
 assert.match(style,/ib-illustration-image/);
 assert.match(writer,/strictGPT===true/);
 assert.match(writer,/eligibleNarrative/);
 assert.doesNotMatch(book,/for \(const story of \[\.\.\.\(catalog\.stories/);
 assert.ok(book.indexOf('id="result"')===-1);
});

test('image render completion never references a removed result Star button',()=>{
 const builder=source('phi-image-builder.js');
 assert.doesNotMatch(builder,/\$\('\[data-pi-action="star"\]'\)\.textContent/);
 assert.match(builder,/\$\('\.pi-result'\)\.src=result/);
 assert.match(builder,/state\('finished'\)/);
 assert.match(builder,/emit\('build:done',artifact\)/);
 const worker=source('workers/infinity-rogers/worker.js');
 assert.match(worker,/const mime=header\.startsWith/);
 assert.match(worker,/dataURI:"data:"\+mime\+";base64,"\+b64/);
});
test('Asteroid card remains visible while evidence and GPT writing run',()=>{
 const book=source('infinite-book.js'),css=source('phi-electric-theme.css');
 assert.match(book,/card\.dataset\.ready='false'/);
 assert.match(book,/card\.dataset\.ready='true'/);
 assert.match(book,/window\.dispatchEvent\(new CustomEvent\('phi:story:reset'\)\)/);
 assert.match(css,/\.ib-story\[data-ready="false"\]/);
 const writer=source('infinite-book-discovery.js');
 assert.match(writer,/legitimateNarrative\(story\)/);
});

test('home book opens before a search without asteroid and Asteroid moves after Overview',()=>{
 const book=source('infinite-book.js'),css=source('phi-electric-theme.css'),html=source('index.html');
 assert.match(book,/function placeHomeStory\(/);
 assert.match(book,/function placeSearchStory\(/);
 assert.match(book,/result\.append\(root\)/);
 assert.match(book,/showHomeStory\(/);
 assert.match(book,/root\.dataset\.context='home'/);
 assert.match(book,/root\.dataset\.context='search'/);
 assert.match(book,/lastSearchQuery\.trim\(\)&&root\.dataset\.context==='search'/);
 assert.match(book,/window\.addEventListener\('quantaphi:new-search'/);
 assert.match(css,/#infiniteBook\[data-context="home"\] \.ib-asteroid-rock/);
 assert.match(css,/#infiniteBook\[data-context="search"\]/);
 assert.ok(html.indexOf('id="result"')<html.indexOf('id="infiniteBook"'));
});
test('Fred Curio Spotlight stays live on QuantaPhi but is not exported',()=>{
 const fred=source('fred-spaces-radio.js'),css=source('fred-spaces-radio.css'),html=source('index.html');
 assert.match(fred,/fs-media-star/);
 assert.match(fred,/fs-star-avatar/);
 assert.match(fred,/fs-big-star/);
 assert.match(fred,/play\.href=active\.source/);
 assert.match(fred,/share\),button\("Collect \+0\.1/);
 assert.match(css,/\.fs-big-star/);
 assert.match(css,/\.fs-star-avatar/);
 assert.match(html,/id="fredSpacesRadio"/);
 assert.doesNotMatch(fred,/window\.PhiMediaStarAsset|copyMediaStarEmbed|function mediaStarEmbed/);
});
test('Media Star creator studio exports an independent link-first card',()=>{
 const builder=source('media-star-creator.js'),html=source('index.html');
 assert.match(html,/id="mediaStarCreator"/);
 assert.match(html,/media-star-creator\.js/);
 assert.match(builder,/Add a link to your own episode/);
 assert.match(builder,/data-media-star="creator-v3"/);
 assert.match(builder,/data-payment-mode="off"/);
 assert.match(builder,/PhiMediaStarAsset/);
 assert.match(builder,/navigator\.clipboard\.writeText/);
 assert.match(builder,/media-star-blank-v3/);
 assert.match(builder,/their own|MY OWN Cloudflare/);
 assert.doesNotMatch(builder,/fred-spaces-ledger|media-star-index\.json|QuantaStarCredit/);
});

test('Asteroid fallback uses the strongest search-relevant source for actual GPT writing',()=>{
 const sourceCode=source('infinite-book-discovery.js');
 assert.match(sourceCode,/topicWords/);
 assert.match(sourceCode,/relevance=topicWords\.reduce/);
 assert.match(sourceCode,/strictGPT===true\?0:random/);
 assert.match(sourceCode,/writeWikipediaStory\(choice,plan,roll,storyKind\)/);
});


test('render transport locks artwork-only instructions before a long director prompt',async()=>{
 let body;
 const window={};
 vm.runInNewContext(source('phi-visual-render.js'),{window,FormData,AbortController,setTimeout,clearTimeout,fetch:async(_,options)=>{body=options.body;return {ok:true,json:async()=>({ok:true,dataURI:'data:image/png;base64,ZmFrZQ=='})}}});
 await window.PhiVisualRender.render({description:'Keep artwork',mode:'Image',prompt:'x'.repeat(8000),exactText:'Exact title'});
 assert.match(body.get('prompt'),/^PURE PICTURE: imagery only/);
 assert.ok(body.get('prompt').length<=7500);
 assert.equal(body.get('exact_text'),'Exact title');
});

test('unscored Oracle review stays unscored rather than reporting zero',async()=>{
 const window={};
 vm.runInNewContext(source('phi-visual-render.js'),{window,FormData,Blob,AbortController,setTimeout,clearTimeout,fetch:async url=>String(url).endsWith('/v1/image-review')?{ok:true,json:async()=>({ok:true,status:'uncertain',score:null,issues:[]})}:{ok:true,blob:async()=>new Blob(['pixels'],{type:'image/png'})}});
 const review=await window.PhiVisualRender.review({src:'https://example.test/image.png',description:'No lettering',mode:'Image',exactText:''});
 assert.equal(review.score,null);
});

test('blue Image Grader repairs current pixels directly without changing uploads or description',()=>{
 const js=source('phi-image-builder.js'),html=source('index.html'),css=source('phi-image-builder.css');
 assert.match(js,/Image Grader · /);
 assert.match(js,/What else needs fixing/);
 assert.match(js,/\['fix','Fix image'/);
 assert.match(js,/async function fixImage\(\)/);
 const fix=js.slice(js.indexOf('async function fixImage()'),js.indexOf("layout();state('composer');"));
 assert.match(fix,/renderer\.asBlob\(original\.rawResult\)/);
 assert.match(fix,/const fixes=custom\?\[\]:/,'user correction must override grader guesses');
 assert.match(fix,/renderer\.render\(\{description,mode,source:prior,design:null,prompt:repair,exactText\}\)/);
 assert.match(fix,/renderer\.review\(\{src:nextResult,description,mode,exactText\}\)/);
 assert.match(fix,/after<before/);
 assert.match(fix,/\.pi-result'\)\.src=result/);
 assert.doesNotMatch(fix,/showFile\(|source=new File|state\('composer'\)|#pi-prompt'\)\.value=/);
 assert.doesNotMatch(js,/reopenAsReference/);
 assert.doesNotMatch(html,/phi-image-type-studio\.js/);
 assert.match(html,/phi-image-builder\.js\?v=[A-Za-z0-9-]+/);
 assert.match(css,/\.pi-grade-fix/);
});

test('painter prompts never name text, quoted words or signage that FLUX turns into pseudo-writing',async()=>{
 let body;
 const window={};
 vm.runInNewContext(source('phi-visual-render.js'),{window,FormData,AbortController,setTimeout,clearTimeout,fetch:async(_,options)=>{body=options.body;return {ok:true,json:async()=>({ok:true,dataURI:'data:image/png;base64,ZmFrZQ=='})}}});
 const {pictorialPrompt,modePrompt}=window.PhiVisualRender;
 const textTopic=/\b(text|letters?|lettering|words?|typography|fonts?|captions?|headlines?|titles?|signs?|signage|labels?|logos?|writing|printed|says)\b/i;
 for(const mode of ['Image','Trading Card','Advertisement','Billboard','Poster','Cover Art'])assert.doesNotMatch(modePrompt(mode),textTopic,mode);
 const scene=pictorialPrompt('A cozy bakery with a neon sign that says "Fresh Bread", warm morning light, a golden retriever by the door. Leave a blank title area for typography. Poster with the words Happy Birthday Mom, balloons and confetti.');
 assert.doesNotMatch(scene,textTopic);
 assert.doesNotMatch(scene,/Fresh Bread|Happy Birthday Mom/);
 assert.match(scene,/golden retriever/);
 assert.match(scene,/balloons and confetti/);
 assert.match(pictorialPrompt('A girl reading a book under an oak tree, cartoon characters dancing nearby.'),/reading a book under an oak tree, cartoon characters/);
 assert.match(pictorialPrompt('Remove all text painted into the image. Preserve all objects.'),/^Remove all text/,'explicit erase edits stay intact');
 await window.PhiVisualRender.render({description:'Shop sign that says "OPEN"',mode:'Poster',prompt:'A shop at dusk with a sign reading OPEN, title lettering at the top, rain on cobblestones.',exactText:'OPEN'});
 assert.doesNotMatch(body.get('prompt'),textTopic);
 assert.match(body.get('prompt'),/rain on cobblestones/);
 assert.equal(body.get('exact_text'),'OPEN');
 const worker=source('workers/infinity-rogers/worker.js');
 const route=worker.slice(worker.indexOf(' const modeRules={'),worker.indexOf(' let lastError=null;')).replace(/\/\/.*$/gm,'');
 assert.doesNotMatch(route.replace(/pictorialPrompt|exactText|requestText/g,''),/\b(lettering|typography|headline|captions?|signage|logos?|pseudo|title)\b/i);
 assert.match(worker,/const scene=pictorialPrompt\(prompt,/);
 const shared=(code,end)=>code.slice(code.indexOf('const TEXT_TOPIC='),code.indexOf(end));
 assert.equal(shared(worker,'async function runImage(request, env)'),shared(source('phi-visual-render.js'),'function modePrompt(mode)'),'worker and browser sanitizers must stay identical');
 assert.match(pictorialPrompt('A model in a printed floral dress holding digital art, a movie script on the desk.'),/printed floral dress.*digital art.*movie script/);
});


test('natural language exact wording is automatically available without a separate lettering mode',()=>{
 const html=source('index.html'),builder=source('phi-image-builder.js');
 assert.ok(html.indexOf('phi-image-language.js?v=')>=0);
 assert.ok(html.indexOf('phi-image-language.js?v=')<html.indexOf('phi-image-builder.js?v='));
 assert.match(builder,/window\.PhiImageLanguage\?\.infer\(typed,mode,manualText\)/);
 assert.match(builder,/Automatic from my description/);
 assert.match(builder,/No words on the image/);
 assert.match(builder,/exactText\)result=await renderer\.composeExactText\(rawResult,exactText\)/);
 const renderer=source('phi-visual-render.js');
 assert.match(renderer,/literal\.split\(\/\\n\+\/\)/,'compositor preserves customer title/tagline split');
 assert.match(renderer,/if\(rows\.length>3\)throw Error/,'overflow cannot be silently hidden');
 assert.match(renderer,/c\.fillText\(row\.text,w\/2/,'compositor draws precise words with browser fonts');
});
