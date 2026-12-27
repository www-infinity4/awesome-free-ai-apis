"""Bubbles retrieval mouth: answers from his own memory, with sources.
No model babble. Searches tickets, docs, memory; returns best passages.
Usage: bubbles_mouth.py "question"  -> JSON {ok, reply, sources}
"""
import json, math, re, sys
from collections import Counter
from pathlib import Path
HOME = Path.home()
ROOTS = [HOME / 'QuantaPhi/work/unfinished', HOME / 'QuantaPhi/docs', HOME / 'BubblesOS/memory', HOME / 'BubblesOS/brain', HOME / 'Moltnook/docs']
STOP = set('the a an and or of to in is are was were what who how why when where do does did can you your yours me my i it this that'.split())

def words(text):
    return [w for w in re.findall('[a-z0-9]{3,}', text.lower()) if w not in STOP]

def chunks():
    for root in ROOTS:
        if not root.exists():
            continue
        for path in root.rglob('*.md'):
            try:
                text = path.read_text(errors='replace')
            except OSError:
                continue
            for para in re.split('\\n\\s*\\n', text):
                para = para.strip()
                if len(para) >= 60:
                    yield (path, para[:1200])

def answer(question):
    if question.strip().lower().rstrip('?') in ('software status', 'software verification', 'software predictions', 'software unfinished'):
        from mouth_status import answer as status_answer
        routes = {'software status': 'status', 'software verification': 'verification', 'software predictions': 'predictions', 'software unfinished': 'what is unfinished'}
        return status_answer(routes[question.strip().lower().rstrip('?')])
    q = Counter(words(question))
    if not q:
        return {'ok': False, 'error': 'empty_question'}
    docs = list(chunks())
    df = Counter()
    doc_words = []
    for _, para in docs:
        ws = set(words(para))
        doc_words.append(ws)
        df.update(ws)
    n = max(len(docs), 1)
    scored = []
    for (path, para), ws in zip(docs, doc_words):
        score = sum((q[w] * math.log(1 + n / (1 + df[w])) for w in q if w in ws))
        if score > 0:
            scored.append((score, path, para))
    scored.sort(key=lambda x: -x[0])
    top = scored[:3]
    if not top:
        return {'ok': True, 'model': 'bubbles-retrieval', 'reply': 'I do not have that in my memory yet. Teach me or point me at the ticket.', 'sources': []}
    reply = '\n\n'.join((p for _, _, p in top))
    sources = [str(p.relative_to(HOME)) for _, p, _ in top]
    return {'ok': True, 'model': 'bubbles-retrieval', 'reply': reply, 'sources': sources}
if __name__ == '__main__':
    print(json.dumps(answer(' '.join(sys.argv[1:])), indent=2))