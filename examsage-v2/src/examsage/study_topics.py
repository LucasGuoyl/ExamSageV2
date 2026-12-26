"""Local study paths and sample exercises, always resolved against the active course."""
from collections import Counter
from datetime import date
import json
from pathlib import Path, PurePosixPath
import re

from .domain import digest, record_source_id
from .exam_preparation import prepare_exam
from .exam_outlook import paper_headings
from .import_receipt import checked_child
from .knowledge_map import extracted_text, prepare_map, raw_text
from .page_image import is_original_page
from .study_examples import identify
from .study_reader import _document, page_notes, read_original


_TASKS = {
    'calculate': re.compile(r'\b(?:calculate|compute|evaluate|estimate)\b|计\s*算|計\s*算|求\s*出|估\s*算', re.I),
    'compare': re.compile(r'\b(?:compare|contrast|distinguish)\b|比\s*[较較]|[区區]\s*分', re.I),
    'explain': re.compile(r'\b(?:explain|discuss|describe|justify)\b|解\s*[释釋]|[说說]\s*明|[討讨]\s*[论論]', re.I),
    'derive': re.compile(r'\b(?:derive|prove|show that)\b|推\s*[导導]|[證证]\s*明', re.I),
    'diagram': re.compile(r'\b(?:sketch|plot|draw)\b|[畫画]\s*出|[绘繪]\s*[图圖]', re.I),
}
_MAX_SCAN = 1000
_MAX_DOCUMENTS = 60


def _link(course, scope, doc, record, quote=''):
    page = record.refs[0].page
    if not is_original_page(record, doc.id, page):
        raise ValueError('无法核对原页。')
    sid = record_source_id(course, scope, digest(record.model_dump(mode='json')))
    return dict(document_id=doc.id, page=page, filename=PurePosixPath(doc.relative_path).name,
                sha256=doc.sha256, quote=quote, source_id=sid, snapshot=scope.snapshot)


def _exact(text, quote):
    if not quote:
        return ''
    if not quote.strip():
        raise ValueError('引文为空。')
    if quote in text:
        return quote
    match = re.search(r'\s+'.join(re.escape(word) for word in quote.split()), text)
    if match is None:
        raise ValueError('引文与原页不符。')
    return match.group()


def _repeat_spans(text, quote):
    """Return every matching passage, including line breaks, in browser offsets."""
    matches = re.finditer(r'\s+'.join(re.escape(word) for word in quote.split()), text)
    spans, cursor, units = [], 0, 0
    for match in matches:
        units += len(text[cursor:match.start()].encode('utf-16-le')) // 2
        end = units + len(match.group().encode('utf-16-le')) // 2
        spans.append((units, end))
        cursor, units = match.end(), end
    return spans


def study_page(desk, ref, page=None, *, image=False):
    scope = desk._current()
    if (not isinstance(ref, dict) or ref.get('snapshot') != scope.snapshot
            or type(ref.get('page')) is not int or not isinstance(ref.get('document_id'),str)
            or not isinstance(ref.get('sha256'),str) or not isinstance(ref.get('quote'),str)
            or len(ref['quote']) > 400):
        raise ValueError('请重新打开本课程的来源。')
    doc = _document(desk.store, scope, ref)
    number = ref['page']
    if not 1 <= number <= doc.pages:
        raise ValueError('原页不可用。')
    record = desk.store.get(scope, f'{doc.id}:p{number}')
    if not is_original_page(record, doc.id, number) or ref.get('source_id') != _link(
            desk.course_id, scope, doc, record)['source_id']:
        raise ValueError('原页已变更，请重新选择。')
    quote = _exact(extracted_text(record), ref['quote'])
    result = read_original(desk, scope, doc, number, quote, page=page, image=image)
    if result['highlight'] and ref.get('question_number'):
        # Derive the position from the verified page, never from a client
        # offset. Browser string offsets count UTF-16 units, including emoji.
        text = result['text']
        locations = _heading_positions(text)
        label = str(ref['question_number'])
        hit = locations.get(label)
        if hit and ' '.join(hit[1].split()) == ' '.join(quote.split()):
            offset, result['highlight'] = hit
            result['highlight_start_utf16'] = len(text[:offset].encode('utf-16-le')) // 2
        elif label in locations and not hit:
            result['highlight'] = ''
        elif raw_text(record).count(' '.join(quote.split())) > 1:
            if paper_headings(quote):
                result['highlight'] = ''  # No unique title to identify the cited question.
            else:
                result['highlight_spans_utf16'] = _repeat_spans(text, quote)
    return result


def _inventory(desk, scope, docs):
    """Aggregate task cues by distinct paper page, never as a count of questions."""
    store = desk.store
    counts, examples, document_rows = Counter(), {}, []
    total, _ = store.original_page_slice(scope, 0, 0)
    starts = store.first_visible_pages(scope)
    visible = [doc for doc in docs if doc.id in starts]
    scanned = eligible = 0
    for doc in visible[:_MAX_DOCUMENTS]:
        paper = doc.kind in ('exam','mock_exam','practice')
        length, first = store.original_page_slice(scope, 0, 1, document_id=doc.id)
        if not first:
            continue
        record = first[0]
        cue = raw_text(record)[:146].strip()
        link = _link(desk.course_id, scope, doc, record, cue)
        document_rows.append(dict(kind=doc.kind, pages=length, year=doc.exam_year, link=link,
                                  limitations=page_notes(record)))
        if not paper:
            continue
        eligible += length
        offset = 0
        while offset < length and scanned < _MAX_SCAN:
            _, rows = store.original_page_slice(scope, offset, min(48, _MAX_SCAN-scanned), document_id=doc.id)
            if not rows:
                break
            offset += len(rows)
            scanned += len(rows)
            for row in rows:
                text = raw_text(row)
                for kind, pattern in _TASKS.items():
                    found = pattern.search(text)
                    if found:
                        counts[kind] += 1
                        if kind not in examples:
                            examples[kind] = _link(desk.course_id, scope, doc, row, found.group())
    tasks = [dict(kind=k, pages=n, link=examples[k]) for k,n in counts.most_common()]
    return dict(pages=total, documents=document_rows, tasks=tasks, scanned=scanned,
                remaining_documents=max(0,len(visible)-len(document_rows)), unscanned=max(0,eligible-scanned))


def _profile(desk, scope, docs):
    """Shipped examples match the entire material set. Local pilot guides are separate."""
    example = identify(docs)
    if example:
        subject, original = example
        path = checked_child(Path(__file__).resolve().parents[2], 'examples/study-guides.json')
        guide = json.loads(path.read_bytes())[subject]
        if (not isinstance(guide, dict) or not isinstance(guide.get('steps'), list)
                or len(guide['steps']) != 3 or not all(isinstance(step, dict) for step in guide['steps'])):
            raise ValueError('请检查学生包的练习文件。')
        anchors = {PurePosixPath(d.relative_path).name:d for d in docs}
        return guide, anchors, int(original=='en')
    registry = getattr(desk.workspace, 'study_guides', None)
    if registry is None:
        return None
    for guide in registry:
        if not isinstance(guide,dict) or guide.get('course_id') != desk.course_id:
            continue
        if guide.get('snapshot') != scope.snapshot:
            continue
        anchors = {d.sha256:d for d in docs}
        rows = guide.get('steps')
        if (isinstance(rows,list) and len(rows)==3 and
                all(isinstance(step,dict) and isinstance(step.get('file'),str)
                    and step['file'] in anchors for step in rows)):
            return guide, anchors, 0
    return None


def _guided(desk, scope, profile, lang):
    guide, files, original = profile
    def pair(value):
        return (isinstance(value,list) and len(value)==2
                and all(isinstance(s,str) and 0<len(s.strip())<=800 for s in value))
    if (not pair(guide.get('title')) or not pair(guide.get('question')) or
            not all(pair(step.get(name)) for step in guide['steps']
                    for name in ('label','body','criterion','anchor'))):
        raise ValueError('请检查练习的中英文版本。')
    plan = []
    for i, row in enumerate(guide['steps']):
        plan.append(dict(id=f'n{i}', parent='n0' if i else '',
                         kind=['topic','method','application'][i], title=row['label'][lang],
                         summary=row['body'][lang],
                         support=[dict(document_id=files[row['file']].id, page=row['page'],
                                       quote=row['anchor'][original])]))
    result = prepare_map(desk.store, scope, desk.course_id, {'nodes':plan})
    nodes, steps = [], []
    for row, item in zip(guide['steps'],result['nodes'],strict=True):
        link = dict(item['support'][0],snapshot=scope.snapshot)
        nodes.append(dict(id=item['id'],parent=item['parent'],title=item['title'],link=link,
                          limitations=item['limitations']))
        steps.append(dict(text=item['summary'],criterion=row['criterion'][lang],link=link,
                          limitations=item['limitations']))
    return dict(verified=True,title=guide['title'][lang],nodes=nodes,
                question=guide['question'][lang],origin='study_example',steps=steps)


def _reading(desk, scope, documents, docs, lang):
    # Keep the file list anchored to the first visible page, including blank
    # covers. A reading exercise needs actual words from an accessible page.
    by_id = {doc.id: doc for doc in docs}
    nodes = []
    for document in documents:
        ref = document['link']
        doc = by_id[ref['document_id']]
        if ref['quote']:
            nodes.append(dict(id=f'n{len(nodes)}', parent='', title=ref['filename'],
                              link=ref, limitations=document['limitations']))
            continue
        offset = 1
        while offset < document['pages']:
            _, rows = desk.store.original_page_slice(scope, offset, 48, document_id=doc.id)
            if not rows:
                break
            offset += len(rows)
            for row in rows:
                quote = raw_text(row)[:146].strip()
                if quote:
                    link = _link(desk.course_id, scope, doc, row, quote)
                    nodes.append(dict(id=f'n{len(nodes)}', parent='', title=link['filename'],
                                      link=link, limitations=page_notes(row)))
                    break
            else:
                continue
            break
    title = ('资料阅读路径','Reading path')[lang]
    if not nodes:
        return dict(verified=False,title=title,nodes=[],question='',origin='reading_rubric',steps=[])
    link = nodes[0]['link']
    location = link['filename']
    question = (f'阅读《{location}》第 {link["page"]} 页。概括一条主张，找出支持它的原句，再说明一项证据局限。',
                f'Read {location}, p. {link["page"]}. State one claim, locate its wording and name a limitation.')[lang]
    checklist = [
        (('辨认主张','Identify a claim'), ('用一句自己的话说明作者提出了什么。','Paraphrase one claim in your own words.')),
        (('指出原句','Locate the text'), ('在原页找出支持该主张的词句并核对上下文。','Locate the precise supporting words and check their context.')),
        (('说明局限','Identify limits'), ('说明还缺哪一种信息才能把结论推广到其他情况。','Identify evidence needed to extend the claim beyond this example.')),
    ]
    return dict(verified=False,title=title,nodes=nodes,question=question,origin='reading_rubric',
                steps=[dict(criterion=c[lang],text=t[lang],link=link,
                            limitations=nodes[0]['limitations']) for c,t in checklist])


def _heading_positions(text):
    """Unique printed questions with their literal page offsets, independent of topic labels."""
    numbered = re.compile(r'(?:Q\s*)?\d{1,3}[.)]\s*Question\s+on\s+', re.I)
    preamble = re.compile(r'answer[ \t]+all[ \t]+questions[ \t]+(?=\d+[.)])', re.I)
    position, by_number = 0, {}
    for raw in text.splitlines(keepends=True):
        line = raw.strip()
        start = position + len(raw) - len(raw.lstrip())
        position += len(raw)
        if prefix := preamble.match(line):
            start += prefix.end()
            line = line[prefix.end():]
        # Flattened PDFs use wide gaps between a title and each part. Do
        # not recognize a cross-reference embedded in an ordinary sentence.
        if numbered.match(line):
            parts, cursor = [], 0
            for part in re.split(r'([ \t]{2,})', line):
                if numbered.match(part):
                    parts.append((cursor, part))
                cursor += len(part)
        else:
            parts = [(0, line)]
        for offset, literal in parts:
            for row in paper_headings(literal):
                number = row['number']
                by_number[number] = None if number in by_number else (start + offset, literal)
    return by_number


def _printed_questions(record):
    return {key: ' '.join(item[1].split()) if item else ''
            for key, item in _heading_positions(extracted_text(record)).items()}


def _report(desk, scope, args, docs):
    mode = args.get('history_mode','paper_year')
    if mode not in ('paper_year','strict'):
        raise ValueError('请选择按考年或可用日期回测。')
    year = args.get('target_year',date.today().year+1)
    report = prepare_exam(desk.store, scope, desk.course_id,year,3,mode)
    by_id = {d.id:d for d in docs}
    headings = {}

    def mark(ref):
        doc = by_id.get(ref['document_id'])
        if not doc:
            raise ValueError('历年试题超出本课程可读范围。')
        # Use the printed wording when it was captured. Never turn an inferred
        # topic label into an alleged quotation from a question.
        quote = ref.get('quote') or ref.get('heading') or ''
        if not quote and ref.get('question_number'):
            key = doc.id, ref['page']
            if key not in headings:
                record = desk.store.get(scope, f"{doc.id}:p{ref['page']}")
                if not is_original_page(record, *key):
                    raise ValueError('无法核对原页。')
                headings[key] = _printed_questions(record)
            quote = headings[key].get(str(ref['question_number']), '')
        if not isinstance(quote, str):
            raise ValueError('引文与原页不符。')
        if len(quote) > 400:
            record = desk.store.get(scope, f"{doc.id}:p{ref['page']}")
            if not record or ' '.join(quote.split()) not in raw_text(record):
                raise ValueError('引文与原页不符。')
            quote = ' '.join(quote.split())[:400].rstrip()
        ref.update(snapshot=scope.snapshot,sha256=doc.sha256,quote=quote)

    def mark_ranking(items):
        for item in items:
            for ref in item['sources']:
                mark(ref)

    for method, ranked in report['ranking'].items():
        mark_ranking(ranked)
        for fold in report['folds']:
            mark_ranking(fold[method]['ranking'])
    for fold in report['folds']:
        for ref in fold['by_label'].values():
            mark(ref)
        for ref in fold['target_examples']:
            mark(ref)
    return report


def study(desk, action, args):
    scope = desk._current()
    session, course = desk.session_id, desk.course_id
    if args.get('language','zh') not in ('en','zh'):
        raise ValueError('请选择中文或英文。')
    lang = int(args.get('language')=='en')
    allowed = desk.store.permitted_documents(scope)
    docs = [doc for doc in desk.store.manifest(scope).documents if doc.id in allowed]
    if action == 'study_outlook':
        result = _report(desk,scope,args,docs)
    else:
        inventory = _inventory(desk,scope,docs)
        try:
            profile = _profile(desk,scope,docs)
            path = _guided(desk,scope,profile,lang) if profile else None
        except (ValueError,KeyError,TypeError,IndexError,OSError):
            if identify(docs):
                raise ValueError('示例引文与当前课件不符，请核对学生包。') from None
            path = None  # An obsolete optional guide must not block the materials.
        if not path:
            path = _reading(desk,scope,inventory['documents'],docs,lang)
        key = digest([course, scope.model_dump(mode='json'), path['question'], path['steps']])
        steps, origin = path.pop('steps'), path.pop('origin')
        if action == 'study_solution':
            if not steps or args.get('exercise') != key:
                raise ValueError('请重新打开本课程的练习。')
            result = dict(exercise=key,origin=origin,steps=steps)
        elif action == 'study_path':
            result = dict(**inventory,**path,exercise=key,snapshot=scope.snapshot)
        else:
            raise ValueError('未知复习操作。')
    if desk._current() != scope or session != desk.session_id or course != desk.course_id:
        raise ValueError('课程或对话已切换，请重新打开复习页。')
    return result
