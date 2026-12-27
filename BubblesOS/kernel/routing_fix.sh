#!/data/data/com.termux/files/usr/bin/bash
# Script 49: named repo in request = direct target. Patch + diff, NO push.
set -u
Q="$HOME/QuantaPhi"
{
echo "===== ROUTING FIX ====="
date
cp "$Q/bubbles-ai.js" "$Q/bubbles-ai.js.bak-routing"
python3 - <<'PYEOF'
import pathlib
p = pathlib.Path.home() / 'QuantaPhi/bubbles-ai.js'
s = p.read_text()
old = """ if(!repositorySelectionExplicit){
  try{
   if(!repositoryCatalogComplete)await loadRepositoryCatalog();"""
new = """ if(!repositorySelectionExplicit){
  try{
   if(!repositoryCatalogComplete)await loadRepositoryCatalog();
   const namedRepo=repositoryCatalog.find(repo=>new RegExp('\\\\b'+repo.split('/')[1].replace(/[.*+?^${}()|[\\]\\\\]/g,'\\\\$&')+'\\\\b','i').test(request));
   if(namedRepo){repositorySelection.clear();repositorySelection.add(namedRepo);
    repositoryState.textContent='Named repository selected: '+namedRepo+'. Direct GitHub action.';
    renderRepositoryOptions();
    return {ok:true,status:'repository_suggestions',catalogComplete:true,
     candidates:[{repository:namedRepo,score:100,reason:'named by owner'}],
     selection:[namedRepo],confidence:'high',requiresReview:false,
     source:'owner-named-repository',reason:'Owner named the repository.'};}"""
assert old in s, 'anchor not found'
p.write_text(s.replace(old, new, 1))
print('patched')
PYEOF
node --check "$Q/bubbles-ai.js" && echo "syntax OK"
cd "$Q" && git diff --stat && git diff bubbles-ai.js | head -40
echo "===== ROUTING FIX COMPLETE (not pushed) ====="
} | tee "$HOME/BubblesOS/logs/routing_fix.txt"
