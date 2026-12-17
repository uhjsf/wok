# -*- coding: utf-8 -*-
"""把《精馏-吸收 单选题.docx》转成题库片段 data/jl.json

用法：python tools/parse_jl.py
输出：data/jl.json —— 由 parse_pdf.py 合并进 data/bank.js

挂在「化工原理」科目下，新增两个章节：精馏 / 吸收-解析
"""
import re
import os
import json
from docx import Document

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
SRC = r'C:\Users\ASUS\Downloads\精馏-吸收 单选题.docx'
OUT = os.path.join(BASE, 'data', 'jl.json')

SUBJECT = '化工原理'
# 章节名 → 章节 id
CHAPTERS = {
    '一、精馏单选题': ('c2-2', '精馏'),
    '二、吸收-解析单选题': ('c2-3', '吸收-解析'),
}

SEC_RE = re.compile(r'^[一二三四五六七八九十]+[、.]')
QNO_RE = re.compile(r'^(\d{1,3})\s*[.、]\s*(.*)$')
ANS_RE = re.compile(r'^答案\s*[：:]\s*(.+)$')
OPT_RE = re.compile(r'^([A-D])\s*[.、]\s*(.+)$')


def main():
    doc = Document(SRC)
    paras = [p.text.strip() for p in doc.paragraphs if p.text.strip()]

    chapters = []
    questions = []
    cur_sec = ''
    cur = None

    def finish():
        nonlocal cur
        if not cur:
            return
        ch_id, ch_name = CHAPTERS.get(cur_sec, ('c2-2', '精馏'))
        ans = ''.join(ch for ch in cur['ans'].upper() if 'A' <= ch <= 'D')
        issues = []
        if len(cur['opts']) < 2:
            issues.append('NO_OPTIONS')
        if not ans:
            issues.append('NO_ANSWER')
        if ans and any(a not in [k for k, _ in cur['opts']] for a in ans):
            issues.append('ANSWER_NOT_IN_OPTIONS')
        questions.append({
            'subjectId': SUBJECT,
            'chapterId': ch_id,
            'chapter': ch_name,
            'section': cur_sec,
            'type': 'single',
            'kind': 'single',
            'level': '',
            'no': cur['no'],
            'stem': cur['stem'],
            'options': [{'k': k, 't': t} for k, t in cur['opts']],
            'answer': list(ans),
            'analysis': '',
            'issues': issues,
            'valid': not issues,
        })
        cur = None

    for line in paras:
        if SEC_RE.match(line) and len(line) < 30:
            finish()
            cur_sec = line
            if line in CHAPTERS:
                cid, cname = CHAPTERS[line]
                if not any(c['id'] == cid for c in chapters):
                    chapters.append({'id': cid, 'name': cname, 'subjectId': SUBJECT})
            continue
        m = QNO_RE.match(line)
        if m and cur_sec:
            finish()
            cur = {'no': int(m.group(1)), 'stem': m.group(2).strip(), 'opts': [], 'ans': ''}
            continue
        if cur is None:
            continue
        m = ANS_RE.match(line)
        if m:
            cur['ans'] = m.group(1).strip()
            continue
        if not cur['ans']:
            m = OPT_RE.match(line)
            if m:
                cur['opts'].append([m.group(1), m.group(2).strip()])
                continue
            if cur['opts']:
                cur['opts'][-1][1] += line
            else:
                cur['stem'] += line
    finish()

    for i, q in enumerate(questions):
        q['id'] = 'j%04d' % (i + 1)

    data = {'subjects': [], 'chapters': chapters, 'questions': questions}
    json.dump(data, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

    bad = [q for q in questions if not q['valid']]
    print('精馏-吸收：%d 章 / %d 题，可用 %d，异常 %d' %
          (len(chapters), len(questions), len(questions) - len(bad), len(bad)))
    for c in chapters:
        n = sum(1 for q in questions if q['chapterId'] == c['id'])
        print('   %-10s %3d 题' % (c['name'], n))
    for q in bad:
        print('   异常:', q['id'], '第%d题' % q['no'], q['issues'])


if __name__ == '__main__':
    main()
