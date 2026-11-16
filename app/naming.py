import re,unicodedata,uuid

def audio_filename(text,extension):
    # Limit UTF-8 bytes as Hindi combining marks use several bytes per character.
    label=unicodedata.normalize('NFC',text).strip()
    label=re.sub(r'[^\w\s\-\u0900-\u097f]','',label)
    label=re.sub(r'\s+','-',label).strip('-._') or 'audio'
    while len(label.encode('utf-8'))>135: label=label[:-1]
    return f'{label.rstrip("-_")}-{uuid.uuid4().hex[:10]}.{extension}'
