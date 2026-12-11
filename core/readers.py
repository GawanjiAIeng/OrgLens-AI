"""Read common upload formats with explicit dependency errors and size limits."""
from io import BytesIO
from pathlib import Path

MAX_BYTES=8*1024*1024
ALLOWED={'.txt','.md','.pdf','.docx'}

def read_document(name: str,blob: bytes) -> str:
    suffix=Path(name).suffix.lower()
    if suffix not in ALLOWED:raise ValueError('Supported files: .txt, .md, .pdf, .docx')
    if len(blob)>MAX_BYTES:raise ValueError('File exceeds 8 MB limit')
    if not blob:raise ValueError('Empty file')
    if suffix in ('.txt','.md'):
        for codec in ('utf-8-sig','utf-16','cp1251'):
            try:return blob.decode(codec)
            except UnicodeDecodeError:pass
        raise ValueError('Text encoding not recognized')
    if suffix=='.pdf':
        try:from pypdf import PdfReader
        except ImportError:raise ValueError('PDF parsing requires: py -3 -m pip install -r requirements.txt')
        reader=PdfReader(BytesIO(blob)); pages=[]
        if len(reader.pages)>80:raise ValueError('Limit: 80 PDF pages')
        for i,page in enumerate(reader.pages,1):
            pages.append(f'\n# PDF page {i}\n'+(page.extract_text(extraction_mode='layout') or ''))
        text='\n'.join(pages)
        if len(text.strip())<30:raise ValueError('This PDF appears scanned/image-only. OCR is not included; use selectable-text PDF or TXT.')
        return text
    try:from docx import Document
    except ImportError:raise ValueError('DOCX parsing requires: py -3 -m pip install -r requirements.txt')
    doc=Document(BytesIO(blob)); paragraphs=[]
    for p in doc.paragraphs:
        if p.text.strip():paragraphs.append(p.text)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():paragraphs.append(cell.text)
    return '\n'.join(paragraphs)
