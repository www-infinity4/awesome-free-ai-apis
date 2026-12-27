const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
const src=fs.readFileSync(__dirname+'/welcome.html','utf8').split('<script>')[1].split('</script>')[0];
const storage=new Map(),elements={};
const env={location:{hash:''},window:{addEventListener(){}},document:{getElementById:id=>elements[id]??={hidden:true}},
localStorage:{getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v)}};
vm.runInNewContext(src,env);
assert.equal(elements.intro.hidden,true);
env.welcome({key:'a',isNew:true});
assert.equal(elements.intro.hidden,false);
elements.install.onclick();
assert.equal(elements.tip.hidden,false);
elements.dismiss.onclick();
assert.equal(elements.intro.hidden,true);
env.welcome({key:'a',isNew:true});
assert.equal(elements.intro.hidden,true);
env.welcome({key:'b',isNew:true});
assert.equal(elements.intro.hidden,false);
console.log('6 widget logic checks passed in a simulated DOM');
