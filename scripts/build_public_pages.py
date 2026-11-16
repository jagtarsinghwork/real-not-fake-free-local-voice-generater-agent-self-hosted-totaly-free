"""Render reviewed public Markdown; run after editing legal sources."""
from pathlib import Path
import html,re
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'frontend/public'
def inline(s):
 s=html.escape(s)
 return re.sub(r'\[([^\]]+)\]\((https://[^\s)]+)\)',r'<a href="\2">\1</a>',s)
def render(s):
 blocks=[]
 for paragraph in s.split('\n\n'):
  lines=paragraph.strip().splitlines()
  if not lines:continue
  if lines[0].startswith('#'):
   level=min(len(lines[0])-len(lines[0].lstrip('#')),3)
   blocks.append(f'<h{level}>{inline(lines[0].lstrip("# "))}</h{level}>')
  else:blocks.append('<p>'+ '<br>'.join(inline(x) for x in lines)+'</p>')
 return '\n'.join(blocks)
def page(path,title,body,draft=True):
 path.parent.mkdir(parents=True,exist_ok=True)
 path.write_text('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'+f'<title>{html.escape(title)} | HAV-VOICE-GENERATER-TESTER-FOR-R&amp;D</title><meta name="description" content="Independent local Hindi text-to-speech and product answer studio. Model attribution, setup and draft service policies.">'+ ('<meta name="robots" content="noindex">' if draft else '')+'<style>body{font:17px/1.7 system-ui;max-width:850px;margin:40px auto;padding:0 24px;color:#203c33;background:#fafbf8}a{color:#17664d}nav{display:flex;gap:18px;flex-wrap:wrap}h1{line-height:1.2}p{overflow-wrap:anywhere}</style></head><body><nav><a href="/">Studio</a><a href="/about.html">About</a><a href="/legal/attribution.html">Attribution</a><a href="/legal/terms.html">Draft terms</a><a href="/legal/privacy.html">Draft privacy</a><a href="/legal/acceptable-use.html">Acceptable use</a></nav><main>'+body+'</main></body></html>')
for source in (ROOT/'legal').glob('*.md'):
 page(OUT/'legal'/f'{source.stem}.html',source.stem.replace('-',' ').title(),render(source.read_text()))
page(OUT/'about.html','Local Hindi TTS and product voice answers',render('''# HAV-VOICE-GENERATER-TESTER-FOR-R&D

An independent, self-hosted Hindi text-to-speech studio with a React interface, voice controls, consent-based custom references and downloadable audio.

## Product knowledge and audio reuse

Review PDF, Markdown or pasted product text into approved Hindi answers. Multilingual semantic retrieval matches questions to those answers; saved audio can be reused. This is approved-answer retrieval, not an unrestricted chatbot.

## Local models, clear attribution

Uses Indus Pocket TTS, Kokoro, Chatterbox and multilingual E5. These models come from independent third-party teams; this project is not endorsed by them. See Attribution for sources and license boundaries. Optional Priyamvada is excluded from the standard installer and blocked in commercial mode.

## Deployment status

Designed for local testing. Custom voice synthesis can take minutes; real-time performance is not promised. Hosted subscription billing is not implemented. Public policies are drafts pending operator details and legal review.
'''),False)
(OUT/'robots.txt').write_text('User-agent: *\nAllow: /about.html\nDisallow: /api/\nDisallow: /library\nDisallow: /kb\n')
