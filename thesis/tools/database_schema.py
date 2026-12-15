"""Run from backend:
PYTHONPATH=. .venv/bin/python ../thesis/tools/database_schema.py
Then render each PDF with pdftoppm -singlefile -jpeg -r 240.
"""
from pathlib import Path
from sqlalchemy import UniqueConstraint
from sqlalchemy.dialects.postgresql import dialect
from app.models import User

tables = User.metadata.tables
out = Path(__file__).resolve().parents[1] / 'Figures' / 'uml'
# All keys are included automatically. Select the business fields shown in print.
pages = [
    [
        ['organizations kind is_active', 'users full_name role is_active', 'system_settings value updated_at'],
        ['enrollments created_at', 'courses title code starts_on', 'course_events title kind starts_at ends_at'],
        ['topics title position', 'materials filename kind week status published_at', 'chunks position page text embedding'],
        ['lab_submissions status ai_score ai_review score feedback', 'lab_assignments kind title week max_score due_at', 'generation_jobs status llm_model prompt_tokens output_tokens'],
    ],
    [
        ['answer_cache materials_version question embedding answer hit_count', 'courses title', 'conversations title created_at'],
        ['summaries content review_status reviewed_at', 'faq_items question answer embedding', 'messages role content route citations latency_ms'],
        ['glossary_terms term definition embedding review_status', 'materials filename', 'quiz_questions question options correct_index review_status'],
        ['flashcard_reviews box next_review_at review_count', 'quiz_attempts score total finished_at', 'quiz_answers chosen_index is_correct'],
    ],
]
assert {s.split()[0] for page in pages for row in page for s in row} == set(tables)
width, gap, step = 184, 36, 15
ink, blue, teal, gray = '152e45', '145882', '00685e', '445d72'
line, pale = '829daf', 'ecf5fa'


def color(hexcode):
    return ' '.join(f'{v/255:.4f}' for v in bytes.fromhex(hexcode))


def rect(x, y, w, h, fill, border=None):
    stroke = f'{color(border)} RG .8 w' if border else ''
    put(f'{color(fill)} rg {stroke} {x} {-y} {w} {-h} re {"B" if border else "f"}')


def label(x, y, text, size=10, shade=ink, bold=False):
    text = text.replace('(', r'\(').replace(')', r'\)')
    put(f'BT /F{1+bold} {size} Tf {color(shade)} rg {x} {-y} Td ({text}) Tj ET')


def segment(a, b, shade=gray, weight=1.1):
    put(f'{color(shade)} RG {weight} w {a[0]} {-a[1]} m {b[0]} {-b[1]} l S')


def relation(parent, child, optional):
    x, y, h = boxes[parent]
    u, v, k = boxes[child]
    dx, dy = (u > x)-(u < x), (v > y)-(v < y)
    if dx and dy:
        a = (x+width/2+dx*55, y+h*(dy>0))
        b = (u+width/2-dx*45, v+k*(dy<0))
        mid = a[1]+dy*18
        segment(a, (a[0],mid))
        segment((a[0],mid), (b[0],mid))
        segment((b[0],mid), b)
        dx = 0
    elif dx:
        dy = 0
        a, b = (x+width*(dx>0), y+34), (u+width*(dx<0), v+34)
    else:
        a, b = (x+width/2, y+h*(dy>0)), (u+width/2, v+k*(dy<0))
    if a[0]==b[0] or a[1]==b[1]:
        segment(a, b)
    for (px, py), sign, many in [(a, 1, False), (b, -1, True)]:
        def point(d, t=0):
            return px+sign*dx*d-dy*t, py+sign*dy*d+dx*t
        if many:
            for side in [-5, 5]:
                segment(point(0, side), point(8))
        else:
            segment(point(4, -5), point(4, 5))
        if many or optional:
            cx, cy = point(12)
            put(f'q 1 0 0 1 {cx} {-cy} cm 1 g {color(gray)} RG 1 w '
                '3 0 m 3 1.66 1.66 3 0 3 c -1.66 3 -3 1.66 -3 0 c '
                '-3 -1.66 -1.66 -3 0 -3 c 1.66 -3 3 -1.66 3 0 c B Q')
        else:
            segment(point(9, -5), point(9, 5))


def save_pdf(path, w, h):
    stream = '\n'.join(commands).encode('ascii')
    objects = [
        b'<< /Type /Catalog /Pages 2 0 R >>',
        b'<< /Type /Pages /Count 1 /Kids [3 0 R] >>',
        (f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {w} {h}] '
         '/Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>').encode(),
        b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
        b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>',
        f'<< /Length {len(stream)} >>\nstream\n'.encode()+stream+b'\nendstream',
    ]
    data = bytearray(b'%PDF-1.4\n')
    offsets = [b'0000000000 65535 f \n']
    for i, obj in enumerate(objects, 1):
        offsets.append(f'{len(data):010} 00000 n \n'.encode())
        data.extend(f'{i} 0 obj\n'.encode()+obj+b'\nendobj\n')
    start = len(data)
    data.extend(b'xref\n0 7\n'+b''.join(offsets))
    data.extend(f'trailer\n<< /Size 7 /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n'.encode())
    path.write_bytes(data)


for index, page in enumerate(pages):
    boxes, commands = {}, []
    put = commands.append
    y = 2
    for row in page:
        for j, spec in enumerate(row):
            name, *fields = spec.split()
            table = tables[name]
            ref = index and name in ('courses', 'materials')
            pair = {c.name for uc in table.constraints if isinstance(uc, UniqueConstraint)
                    and len(uc.columns) > 1 for c in uc.columns}
            cols = [c for c in table.c if c.primary_key or c.name in fields or
                    (not ref and (c.foreign_keys or c.unique))]
            cols.sort(key=lambda c: 0 if c.primary_key else 1 if c.foreign_keys else 2)
            x = 2+j*(width+gap)
            h = 24+len(cols)*step
            boxes[name] = x, y, h
            rect(x, y, width, h, 'ffffff')
            rect(x, y, width, 23, gray if ref else blue if j==1 else ink)
            label(x+7, y+15.5, name, 12, 'ffffff', True)
            if ref:
                label(x+149, y+15, 'REF', 9, 'ffffff', True)
            for i, c in enumerate(cols):
                top = y+23+i*step
                target = next(iter(c.foreign_keys)).column if c.foreign_keys else None
                kind = c.type.compile(dialect=dialect()).lower().split('(')[0]
                kind = {'integer':'int', 'timestamp with time zone':'timestamptz',
                        'boolean':'bool','vector':'vector(384)'}.get(kind,kind)
                if hasattr(c.type, 'enums'):
                    kind = 'enum'
                key = 'PK' if c.primary_key else 'UK' if c.unique else ''
                if target is not None:
                    assert target.name == 'id'
                    kind = target.table.name
                    key = 'FK' + ('*' if c.name in pair else '')
                if key or i%2:
                    rect(x, top, width, step, pale if key else 'f6f9fb')
                label(x+4, top+10.8, key, 8.7, teal if c.foreign_keys else blue, True)
                label(x+24, top+10.8, c.name+('?' if c.nullable else ''), 10)
                label(x+110, top+10.8, kind, 8.9, teal if c.foreign_keys else gray)
            put(f'{color(line)} RG .8 w {x} {-y} {width} {-h} re S')
        y += max(boxes[s.split()[0]][2] for s in row)+gap
    # Adjacent entities use crow's feet. Each FK also names its target table.
    for child, (x,y,h) in boxes.items():
        for fk in tables[child].foreign_keys:
            parent = fk.column.table.name
            if parent not in boxes:
                continue
            u,v,k = boxes[parent]
            if (child, parent) in {('generation_jobs','materials'), ('summaries','materials'),
                                   ('enrollments','users'), ('topics','courses')} or (y==v and abs(u-x)==width+gap) or (x==u and not any(
                    a==x and min(y,v)<b<max(y,v) for a,b,_ in boxes.values())):
                relation(parent, child, fk.parent.nullable)
    height = max(y+h for x,y,h in boxes.values())+2
    commands.insert(0, f'1 0 0 1 0 {height} cm')
    save_pdf(out/('3.9-database-schema'+('-learning' if index else '')+'.pdf'),
             3*width+2*gap+4, height)
