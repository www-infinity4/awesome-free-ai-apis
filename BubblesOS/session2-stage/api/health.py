import time

class Health:
    def __init__(self,journal):
        self.journal=journal
        self.counts=dict(allowed=0,denied=0,limited=0)
        self.next_event=dict(denied=0,limited=0)

    def record(self,event):
        self.counts[event]=min(65535,self.counts[event]+1)
        now=time.monotonic()
        if event!='allowed' and now>=self.next_event[event]:
            self.journal.append('health.'+event,dict(self.counts))
            self.next_event[event]=now+60
