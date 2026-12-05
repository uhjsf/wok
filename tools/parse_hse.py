# -*- coding: utf-8 -*-
"""把两份 HSE 习题集（docx）转成题库片段 data/hse.json

用法：python tools/parse_hse.py
输入：9de2…docx（HSE管理体系）、8b28…docx（化工 HSE 习题集）
输出：data/hse.json —— 由 parse_pdf.py 合并进 data/bank.js

答案完全按原文档保留，不做修订。
"""
import re
import os
import json
from docx import Document

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
OUT = os.path.join(BASE, 'data', 'hse.json')

SUBJECT = 'HSE安全'

SOURCES = [
    ('HSE 管理体系', r'C:\Users\ASUS\Downloads\9de2e0b5cc7e4073a5b464e3d1c97a37..docx'),
    (None, r'C:\Users\ASUS\Downloads\8b2891d0b83843ce8687185f004a516b..docx'),
]

SEC_RE = re.compile(r'^[一二三四五六七八九十]+\s*[、.]\s*(.+)$')
MODULE_RE = re.compile(r'^模块([一二三四五六七八九十]+)\s*$')
QNO_RE = re.compile(r'^(\d{1,3})\s*[.、．]\s*(.*)$')
ANS_RE = re.compile(r'^[【\[]?\s*(?:正确)?答案\s*[】\]]?\s*[：:]?\s*(.+)$')
OPT_RE = re.compile(r'^([A-H])\s*[.、．:：]?\s*(.*)$')

KIND = {'单选题': 'single', '多项选择题': 'multi', '多选题': 'multi',
        '判断题': 'judge', '单项选择题': 'single'}


def kind_of(section_name):
    for key, val in KIND.items():
        if key in section_name:
            return val
    return None


def clean_ans(raw):
    s = re.sub(r'[（(].*?[）)]', '', raw or '').strip()
    s = s.replace(' ', '').replace('，', '').replace('、', '')
    return s.upper()


def parse(path, fixed_chapter):
    doc = Document(path)
    paras = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    # 跳过目录：从最后一个「模块X」标题或第一个题目行开始
    start = 0
    if fixed_chapter is None:
        idx = [i for i, t in enumerate(paras) if MODULE_RE.match(t)]
        start = idx[0] if idx else 0

    chapter = fixed_chapter
    kind = None
    qs = []
    cur = None

    def finish():
        nonlocal cur
        if cur:
            qs.append(cur)
            cur = None

    for line in paras[start:]:
        m = MODULE_RE.match(line)
        if m:
            finish()
            chapter = line
            kind = None
            continue
        m = SEC_RE.match(line)
        if m and len(line) < 30:
            k = kind_of(m.group(1))
            if k:
                finish()
                kind = k
                continue
        m = QNO_RE.match(line)
        if m and kind:
            finish()
            cur = {'no': int(m.group(1)), 'kind': kind, 'chapter': chapter,
                   'stem': m.group(2).strip(), 'opts': [], 'ans': ''}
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
    return qs


def main():
    chapters = []
    questions = []

    for fixed_chapter, path in SOURCES:
        if not os.path.exists(path):
            raise SystemExit('找不到文件：' + path)
        raw = parse(path, fixed_chapter)
        for q in raw:
            ch = q['chapter']
            if ch not in [c['name'] for c in chapters]:
                chapters.append({'id': 'hse%d' % (len(chapters) + 1),
                                 'name': ch, 'subjectId': SUBJECT})
            cid = [c['id'] for c in chapters if c['name'] == ch][0]
            kind = q['kind']
            ans = clean_ans(q['ans'])
            issues = []
            if kind == 'judge':
                if ans in ('√', '正确', '对', 'T', 'A'):
                    answer = ['对']
                elif ans in ('×', '错误', '错', 'F', 'B'):
                    answer = ['错']
                else:
                    answer = []
                    issues.append('NO_ANSWER')
                options = []
            else:
                answer = [c for c in ans if 'A' <= c <= 'H']
                options = [{'k': k, 't': t} for k, t in q['opts']]
                if len(options) < 2:
                    issues.append('NO_OPTIONS')
                if not answer:
                    issues.append('NO_ANSWER')
                elif any(a not in [o['k'] for o in options] for a in answer):
                    issues.append('ANSWER_NOT_IN_OPTIONS')
            questions.append({
                'subjectId': SUBJECT,
                'chapterId': cid,
                'chapter': ch,
                'section': '',
                'type': 'essay' if kind in () else ('judge' if kind == 'judge' else kind),
                'kind': kind,
                'level': '',
                'no': q['no'],
                'stem': q['stem'],
                'options': options,
                'answer': sorted(answer) if kind != 'judge' else answer,
                'analysis': '',
                'issues': issues,
                'valid': not issues,
            })

    for i, q in enumerate(questions):
        q['id'] = 'h%05d' % (i + 1)

    data = {
        'subjects': [{'id': SUBJECT, 'name': SUBJECT}],
        'chapters': chapters,
        'questions': questions,
    }
    json.dump(data, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

    bad = [q for q in questions if not q['valid']]
    print('HSE：%d 章 / %d 题，可用 %d，异常 %d' %
          (len(chapters), len(questions), len(questions) - len(bad), len(bad)))
    for c in chapters:
        n = sum(1 for q in questions if q['chapterId'] == c['id'])
        print('   %-8s %3d 题' % (c['name'], n))
    for q in bad:
        print('   异常:', q['id'], q['chapter'], '第%d题' % q['no'], q['issues'])


if __name__ == '__main__':
    main()
