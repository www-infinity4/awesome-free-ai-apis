import sqlite3,subprocess,shutil
from contextlib import closing

def termux(text):
    path=shutil.which('termux-notification')
    if not path:return False
    return subprocess.run([path,'--title','Bubbles','--content',text],timeout=6,
                          capture_output=True).returncode==0

class Companion:
    def __init__(self,path):
        self.path=path
    def notify(self,receipt,push=None,fallback=termux):
        state=receipt['status']
        messages={'credited':'Staging task complete. Test credits verified.',
                  'pending':'Commit saved. Test credits pending.',
                  'read':'Read complete.','parked':'Owner review needed.',
                  'blocked':'Task blocked. Open Bubbles for details.'}
        if state not in messages or receipt.get('reason')=='replay':return 'ignored'
        text=messages[state]
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute('CREATE TABLE IF NOT EXISTS notices(job TEXT,state TEXT,route TEXT,PRIMARY KEY(job,state))')
            if not db.execute('INSERT OR IGNORE INTO notices VALUES(?,?,?)',(receipt['job'],state,'queued')).rowcount:
                return 'duplicate'
            route='console'
            for send,label in [(push,'accepted'),(fallback,'termux')]:
                try:
                    if send and send(text) is True:
                        route=label
                        break
                except (OSError,subprocess.SubprocessError,ValueError):pass
            if route=='console':print('Bubbles | '+text)
            db.execute('UPDATE notices SET route=? WHERE job=? AND state=?',(route,receipt['job'],state))
            return route

class Clip:
    """State design only. Does not access any sensor."""
    def __init__(self):self.indicator=False
    def start(self,consent,visible):
        if self.indicator or consent is not True or visible is not True:return False
        self.indicator=True
        return True
    def stop(self,keep=False):
        save=self.indicator and keep is True
        self.indicator=False
        return 'save' if save else 'discard'
