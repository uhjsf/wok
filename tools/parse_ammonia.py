# -*- coding: utf-8 -*-
"""把《合成氨-选择判断简答-背诵版.docx》转成题库 data/bank.js + data/bank.json

用法：python tools/parse_ammonia.py
输入：合成氨-选择判断简答-背诵版.docx
输出：data/bank.js / data/bank.json（整库替换，旧题不再保留）

题型：
  一、单选题 45 → type single, kind single
  二、多选题  5 → type multi,  kind multi
  三、判断题 13 → type judge,  kind judge
  四、填空题 14 → type essay,  kind fill   （参考答案在 q.analysis）
  五、简答题 18 → type essay,  kind short
"""
import re
import os
import json
import datetime
from docx import Document

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
SRC = os.path.join(BASE, '合成氨-选择判断简答-背诵版.docx')
OUT_JSON = os.path.join(BASE, 'data', 'bank.json')
OUT_JS = os.path.join(BASE, 'data', 'bank.js')

SUBJECT = {'id': '合成氨', 'name': '合成氨'}
CHAPTER = {'id': 'a1', 'name': '合成氨', 'subjectId': '合成氨'}

SEC_RE = re.compile(r'^[一二三四五六七八九十]+\s*[、.．]\s*(.+)$')
QSTART_RE = re.compile(r'^(\d{1,3})\s*[．.、]\s*(.*)$')
OPT_START_RE = re.compile(r'^[A-D]\s*[．.、]')

SEC_NAMES = [
    ('单选', 'single'),
    ('多选', 'multi'),
    ('判断', 'judge'),
    ('填空', 'fill'),
    ('简答', 'short'),
]


def split_options(text):
    """从 'A．相同　　B．不相同' 这样的行里拆出选项"""
    marks = list(re.finditer(r'([A-D])\s*[．.、]\s*', text))
    opts = []
    for i, m in enumerate(marks):
        start = m.end()
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        t = text[start:end].strip(' 　\t')
        if t:
            opts.append({'k': m.group(1), 't': t})
    return opts


def letters_of(text):
    return re.findall(r'[A-D]', text.upper())


def main():
    doc = Document(SRC)
    paras = [p.text.strip() for p in doc.paragraphs if p.text.strip()]

    # 按大题切块
    blocks = []
    cur_sec = None
    for line in paras:
        m = SEC_RE.match(line)
        if m and len(line) < 60 and not QSTART_RE.match(line):
            title = m.group(1)
            kind = None
            for key, k in SEC_NAMES:
                if key in title:
                    kind = k
                    break
            if kind:
                cur_sec = {'title': title, 'kind': kind, 'lines': []}
                blocks.append(cur_sec)
                continue
        if cur_sec is not None:
            cur_sec['lines'].append(line)

    questions = []
    qno_global = 0

    for blk in blocks:
        kind = blk['kind']
        lines = blk['lines']
        # 每题以 "数字．" 开头
        cur = None
        items = []
        for line in lines:
            m = QSTART_RE.match(line)
            if m:
                if cur:
                    items.append(cur)
                cur = {'no': int(m.group(1)), 'lines': [m.group(2).strip()]}
            elif cur is not None:
                cur['lines'].append(line)
        if cur:
            items.append(cur)

        for it in items:
            qno_global += 1
            ls = it['lines']
            q = {
                'id': '%05d' % (qno_global),   # 6 位编号下面统一补
                'subjectId': SUBJECT['id'],
                'chapterId': CHAPTER['id'],
                'chapter': CHAPTER['name'],
                'section': blk['title'],
                'kind': kind,
                'no': it['no'],
                'level': '',
                'issues': [],
                'valid': True,
            }
            if kind in ('single', 'multi'):
                stem_parts, opts, ans, exp = [], [], [], []
                mode = 'stem'
                for line in ls:
                    if line.startswith('答案'):
                        ans = letters_of(line.split('：', 1)[-1].split(':', 1)[-1])
                        mode = 'answer'
                        continue
                    if line.startswith('解析'):
                        exp.append(line.split('：', 1)[-1].split(':', 1)[-1].strip())
                        mode = 'exp'
                        continue
                    if mode == 'stem':
                        if OPT_START_RE.match(line):
                            mode = 'opt'
                            opts.extend(split_options(line))
                        else:
                            stem_parts.append(line)
                    elif mode == 'opt':
                        if OPT_START_RE.match(line):
                            opts.extend(split_options(line))
                        else:
                            # 续行并入上一个选项
                            if opts:
                                opts[-1]['t'] += line
                    elif mode == 'exp':
                        exp.append(line)
                q['stem'] = '\n'.join(stem_parts).strip()
                q['options'] = opts
                q['answer'] = ans
                q['type'] = q['kind']
                q['analysis'] = '\n'.join(exp).strip()
            elif kind == 'judge':
                stem_parts, exp, ans = [], [], []
                mode = 'stem'
                for line in ls:
                    if line.startswith('解析'):
                        exp.append(line.split('：', 1)[-1].split(':', 1)[-1].strip())
                        mode = 'exp'
                    elif line.startswith('答案'):
                        body = line.split('：', 1)[-1].split(':', 1)[-1].strip()
                        ans = ['对'] if ('√' in body or '对' in body or '正确' in body) else ['错']
                        mode = 'ans'
                    elif mode == 'stem':
                        stem_parts.append(line)
                    elif mode == 'exp':
                        exp.append(line)
                q['stem'] = '\n'.join(stem_parts).strip()
                q['options'] = []
                q['answer'] = ans
                q['type'] = 'judge'
                q['analysis'] = '\n'.join(exp).strip()
            else:  # fill / short
                # 找答案行与解析/记
                if kind == 'fill':
                    stem_parts, answer, exp = [], '', ''
                    state = 'stem'
                    for line in ls:
                        if line.startswith('答案'):
                            answer = line.split('：', 1)[-1].split(':', 1)[-1].strip()
                            state = 'ans'
                        elif line.startswith('解析'):
                            exp = line.split('：', 1)[-1].split(':', 1)[-1].strip()
                            state = 'exp'
                        elif state == 'stem':
                            stem_parts.append(line)
                        elif state == 'ans':
                            answer += '\n' + line
                        elif state == 'exp':
                            exp += '\n' + line
                    q['stem'] = '\n'.join(stem_parts).strip()
                    ref = answer.strip()
                    q['analysis'] = (ref + ('\n解析：' + exp.strip() if exp.strip() else '')).strip()
                    q['answer'] = []
                    q['type'] = 'essay'
                    q['options'] = []
                else:  # short
                    stem_parts, ans_lines, ji_lines = [], [], []
                    state = 'stem'
                    for line in ls:
                        if line.startswith('答：') or line.startswith('答:'):
                            state = 'ans'
                            ans_lines.append(line.split('：', 1)[-1].split(':', 1)[-1].strip())
                        elif line.startswith('记：') or line.startswith('记:'):
                            state = 'ji'
                            ji_lines.append(line.split('：', 1)[-1].split(':', 1)[-1].strip())
                        elif state == 'stem':
                            stem_parts.append(line)
                        elif state == 'ans':
                            ans_lines.append(line)
                        elif state == 'ji':
                            ji_lines.append(line)
                    q['stem'] = '\n'.join(stem_parts).strip()
                    ref = '\n'.join(x for x in ans_lines if x.strip()).strip()
                    if ji_lines:
                        ref += '\n口诀：' + ' '.join(x for x in ji_lines if x.strip())
                    q['analysis'] = ref
                    q['answer'] = []
                    q['type'] = 'essay'
                    q['options'] = []

            # 校验
            if kind in ('single', 'multi'):
                if len(q['options']) < 2:
                    q['issues'].append('NO_OPTIONS')
                keys = [o['k'] for o in q['options']]
                if not q['answer'] or any(a not in keys for a in q['answer']):
                    q['issues'].append('ANSWER_NOT_IN_OPTIONS')
                if kind == 'single' and len(q['answer']) > 1:
                    q['issues'].append('MULTI_ANSWER_IN_SINGLE')
            if kind == 'judge' and (not q['answer'] or q['answer'] == ['错'] and '√' in it.get('raw', '')):
                pass
            if kind in ('fill', 'short') and not q['analysis']:
                q['issues'].append('NO_ANSWER')
            q['valid'] = not q['issues']
            questions.append(q)

    # 补救：单选里出现多个答案的（两个空），改成多选，让用户能同时选
    for q in questions:
        if 'MULTI_ANSWER_IN_SINGLE' in q['issues']:
            q['issues'].remove('MULTI_ANSWER_IN_SINGLE')
            q['kind'] = 'multi'
            q['type'] = 'multi'
            q['valid'] = not q['issues']

    # 编号 id：a0001 起
    for i, q in enumerate(questions):
        q['id'] = 'a%04d' % (i + 1)

    # 固定字段顺序
    order = ['id', 'subjectId', 'chapterId', 'chapter', 'section', 'type', 'kind',
             'level', 'no', 'stem', 'options', 'answer', 'analysis', 'issues', 'valid']
    questions = [{k: q.get(k) for k in order} for q in questions]

    kinds = {}
    for q in questions:
        kinds[q['kind']] = kinds.get(q['kind'], 0) + 1

    bank = {
        'meta': {
            'title': '合成氨题库',
            'source': '合成氨-选择判断简答-背诵版.docx',
            'generatedAt': datetime.date.today().isoformat(),
            'count': len(questions),
            'validCount': sum(1 for q in questions if q['valid']),
            'excluded': sum(1 for q in questions if not q['valid']),
            'formulaNotes': '来自背诵版：单选 45 / 多选 5 / 判断 13 / 填空 14 / 简答 18'
        },
        'subjects': [SUBJECT],
        'chapters': [CHAPTER],
        'sections': [],
        'questions': questions,
    }

    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    json.dump(bank, open(OUT_JSON, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    js = '/* 题库数据：由 tools/parse_ammonia.py 从 docs 自动生成，请勿手工修改 */\n' \
         'window.QBANK = ' + json.dumps(bank, ensure_ascii=False, separators=(',', ':')) + ';\n'
    open(OUT_JS, 'w', encoding='utf-8', newline='\n').write(js)

    print('合成氨：%d 题（可用 %d）' % (len(questions), bank['meta']['validCount']))
    for k, n in kinds.items():
        print('  %-6s %3d' % (k, n))
    bad = [q for q in questions if not q['valid']]
    for q in bad:
        print('  异常', q['id'], '第%d题' % q['no'], q['issues'], q['stem'][:40])
    print('已写入', OUT_JSON)
    print('已写入', OUT_JS)


if __name__ == '__main__':
    main()
