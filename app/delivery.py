"""Listening starting points, not trained emotions or quality guarantees."""
import random,re
DELIVERIES = {
 'original':dict(label='Reference natural',tone='natural',speed=1.,pitch=0.,expression=.4,cfg_weight=.5,temperature=.8,pause='0',room='dry',note='Closest starting point to the selected reference; original model flow.'),
 'soft':dict(label='Soft & sweet',tone='sweet',speed=.97,pitch=0.,expression=.3,cfg_weight=.4,temperature=.7,pause='0',room='dry',note='Gentler pace and EQ. Choose a softly spoken reference for best results.'),
 'conversation':dict(label='Relaxed conversation',tone='natural',speed=.98,pitch=0.,expression=.35,cfg_weight=.35,temperature=.75,pause='adaptive',room='dry',note='Varied extra sentence gaps; separate sentence generation may change continuity and takes longer.'),
 'warm':dict(label='Warm & close',tone='warm',speed=.97,pitch=-.1,expression=.3,cfg_weight=.45,temperature=.7,pause='0',room='dry',note='Subtle warmth without added room echo; not a learned whisper.'),
 'story':dict(label='Gentle storytelling',tone='natural',speed=.96,pitch=0.,expression=.5,cfg_weight=.4,temperature=.8,pause='adaptive',room='dry',note='A little more expression with varied gaps. Listen for overacting or pronunciation changes.'),
 'bright':dict(label='Friendly & lively',tone='clear',speed=1.02,pitch=.1,expression=.55,cfg_weight=.4,temperature=.8,pause='0',room='dry',note='More animated starting settings; higher expression is not always more natural.'),
}
def sentence_parts(text):
 return [p.strip() for p in re.split(r'(?<=[।!?])\s*|(?<=\.)\s+|\n+',text.strip()) if p.strip()]
def gap_schedule(parts,seed=42):
 rng=random.Random(seed)
 return [round(rng.uniform(180,340) if part.endswith('?') else rng.uniform(110,230) if part.endswith('!') else rng.uniform(130,290)) for part in parts[:-1]]

def bounded_chunks(text,limit=220):
 """Preserve all words while bounding long speech-model inputs."""
 chunks=[];current=''
 for word in text.split():
  if current and len(current)+1+len(word)>limit: chunks.append(current);current=''
  while len(word)>limit:
   if current:chunks.append(current);current=''
   chunks.append(word[:limit]);word=word[limit:]
  if word:current=(current+' '+word).strip()
 if current:chunks.append(current)
 return chunks
