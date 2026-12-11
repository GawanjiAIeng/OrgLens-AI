"""Explainable responsibility comparison with evidence-linked findings.

Designed as a transparent heuristic baseline. Never represents its findings as
verified organizational truth; review remains necessary.
"""
from __future__ import annotations
from collections import defaultdict
from dataclasses import dataclass, asdict
from difflib import SequenceMatcher
import re
from typing import Iterable

STOP = set('the a an and or of for to in on with by from at is are be all its their this that as per through including via into management company department team unit responsible responsibility shall must will should conduct performs perform provides provide ensure ensures maintains maintain support supports oversee oversees handling handle manages manage activities processes process task tasks duties duty operations operational related oversee coordination coordinate lead leading own ownership'.split())
SYNONYMS = {
 'cybersecurity': 'cyber_security', 'cyber': 'cyber_security', 'information security': 'cyber_security', 'infosec': 'cyber_security', 'кибербезопасности':'cyber_security','ақпараттық қауіпсіздік':'cyber_security',
 'security incident': 'incident_response', 'incident response': 'incident_response', 'incident handling':'incident_response','инцидентов':'incident_response',
 'access management':'access_control', 'access rights':'access_control','user permissions':'access_control', 'privileged access':'access_control',
 'network monitoring':'network_monitoring', 'monitoring of networks':'network_monitoring',
 'vendor contracts':'vendor_contracts', 'supplier contracts':'vendor_contracts', 'procurement contracts':'vendor_contracts',
 'customer complaints':'customer_complaints', 'client complaints':'customer_complaints',
 'employee onboarding':'staff_onboarding', 'staff onboarding':'staff_onboarding',
 'budget planning':'budget_planning', 'financial planning':'budget_planning',
 'data backups':'backup_recovery', 'backups':'backup_recovery', 'backup and recovery':'backup_recovery',
 'disaster recovery':'disaster_recovery', 'business continuity':'business_continuity',
 'service level agreements':'sla_management', 'sla monitoring':'sla_management',
 'personal data protection':'privacy_compliance', 'data protection':'privacy_compliance',
 'internal audit':'internal_audit', 'risk assessments':'risk_assessment',
}
DEPT_RX = re.compile(r'^\s*(?:#{1,4}\s*)?(?:(?:department|division|unit|team|directorate|office)\s*:\s*(.+)|(?:\[department\]\s*)(.+)|(?:\d+(?:\.\d+)*[.)]?\s+)?([\w&/() ,\-]{2,65}(?:department|division|team|unit|office)))\s*$', re.I)
HEADING_RX = re.compile(r'^\s*(?:section\s+)?(?:\d+(?:\.\d+)*[.)]?\s+)?(?:#{1,4}\s*)?([A-Z][^.!?]{2,100})\s*$')
BULLET_RX = re.compile(r'^\s*(?:[-*•]\s+|\d+[.)]\s+)(.+)$')

@dataclass
class Duty:
    department: str
    text: str
    source: str
    line_start: int
    line_end: int
    section: str
    key: str

    def ref(self):
        return {'document':self.source, 'department':self.department,'section':self.section,'line_start':self.line_start,'line_end':self.line_end,'quote':self.text}


def normalize(text: str) -> str:
    s=text.lower().replace('ё','е').replace('–',' ').replace('—',' ')
    for phrase, label in sorted(SYNONYMS.items(), key=lambda x:-len(x[0])):
        s = re.sub(r'(?<!\w)'+re.escape(phrase)+r'(?!\w)', ' '+label+' ',s,flags=re.I)
    s = re.sub(r'[^\w\s]',' ',s,flags=re.UNICODE)
    toks=[]
    for word in s.split():
        if word in STOP or len(word)<3: continue
        if word.endswith('ies') and len(word)>5: word=word[:-3]+'y'
        elif word.endswith('ing') and len(word)>6: word=word[:-3]
        elif word.endswith('s') and len(word)>5 and not word.endswith('ss'): word=word[:-1]
        toks.append(word)
    return ' '.join(toks)


def score(a: str, b: str) -> float:
    x=set(normalize(a).split()); y=set(normalize(b).split())
    if not x or not y: return 0
    overlap=len(x&y)/len(x|y)
    containment=len(x&y)/min(len(x),len(y))
    sequence=SequenceMatcher(None, ' '.join(sorted(x)), ' '.join(sorted(y))).ratio()
    return round(.5*overlap + .35*containment + .15*sequence,4)


def extract_duties(source: str, content: str) -> list[Duty]:
    """Parse line-addressable responsibilities. Never fabricate a source position."""
    lines=content.splitlines()
    dept='Unspecified department'; section='General'; duties=[]
    for idx,raw in enumerate(lines,1):
        s=raw.strip()
        if not s: continue
        match=DEPT_RX.match(s)
        if match:
            dept=next((g.strip(' #.:') for g in match.groups() if g),dept)
            section=s.lstrip('# ').strip(); continue
        bullet=BULLET_RX.match(s)
        if bullet:
            duty=bullet.group(1).strip()
            if len(duty)>8:
                duties.append(Duty(dept,duty,source,idx,idx,section,normalize(duty)))
            continue
        if len(s)<85 and not s.endswith(('.',':',';')) and HEADING_RX.match(s):
            section=s.lstrip('# ').strip(); continue
        # Accept substantive, sentence-length standalone text in loose uploads.
        if len(s)>=22 and ('.' in s or ';' in s):
            for part in re.split(r'(?<=[.;])\s+',s):
                part=part.strip(' .;')
                if len(part)>=18:
                    duties.append(Duty(dept,part,source,idx,idx,section,normalize(part)))
    return duties


def _finding(kind,title,detail,before=(),after=(),severity='medium',confidence=.8):
    return {'id':f'F-{kind.upper()}-{abs(hash((title,detail)))%100000:05d}', 'type':kind,'title':title,'detail':detail,
            'severity':severity,'confidence':round(confidence,2),'before':[d.ref() for d in before], 'after':[d.ref() for d in after],
            'review_required': True}


def analyze(before_name: str,before_content: str,after_name: str,after_content: str,threshold:float=.57):
    before=extract_duties(before_name,before_content); after=extract_duties(after_name,after_content)
    if not before or not after:
        raise ValueError('Could not identify responsibilities in both files. Use department headings and bullet-point duties, or try the included sample documents.')
    findings=[]; matches=[]; old_matched=set(); new_matched=set()
    # Find best 1-to-1 comparable duties across revisions.
    candidates=[]
    for i,old in enumerate(before):
        for j,new in enumerate(after):
            s=score(old.text,new.text)
            if s>=threshold: candidates.append((s,i,j))
    for s,i,j in sorted(candidates,reverse=True):
        if i in old_matched or j in new_matched:continue
        old_matched.add(i);new_matched.add(j);matches.append((i,j,s))
    # Detect after-state duplicate ownership among different departments.
    duplicate_links=set()
    for i,a in enumerate(after):
        for j in range(i+1,len(after)):
            b=after[j]
            if a.department.lower()==b.department.lower(): continue
            s=score(a.text,b.text)
            if s>=.66:
                duplicate_links.add(i);duplicate_links.add(j)
                findings.append(_finding('duplicate',f'Possible overlap: {a.department} + {b.department}',
                    'Two different units appear to own a similar responsibility in the revised structure. Confirm primary owner and handoff boundaries.',
                    after=[a,b],severity='high',confidence=s))
    for i,j,s in matches:
        o=before[i]; n=after[j]
        if o.department.lower()!=n.department.lower():
            findings.append(_finding('transfer',f'Responsibility moved: {o.department} → {n.department}',
               'Similar responsibility found in a different unit. Check that accountability, approvals, and operating procedures were transferred.',
               before=[o],after=[n],severity='medium',confidence=s))
        elif score(o.text,n.text)<.9:
            findings.append(_finding('changed',f'Responsibility wording changed: {n.department}',
                'The duty remains associated with the same unit, but its wording or scope changed. Verify whether the change is intentional.',
                before=[o],after=[n],severity='low',confidence=s))
    # When a new duty resembles several old duties, mark ambiguity instead of blindly calling it new.
    for i,o in enumerate(before):
        if i not in old_matched:
            # Avoid misleading 'missing' if duplicate matched duty already exists.
            near=max((score(o.text,n.text) for n in after),default=0)
            findings.append(_finding('missing',f'Potentially removed: {o.department}',
                'This original responsibility has no sufficiently close one-to-one counterpart in the new document. Verify if it was intentionally removed or merged.',
                before=[o], severity='high' if near<.4 else 'medium',confidence=max(.55,1-near)))
    for j,n in enumerate(after):
        if j not in new_matched:
            near=max((score(n.text,o.text) for o in before),default=0)
            if j in duplicate_links and near>=.45: continue
            findings.append(_finding('new',f'New or unpaired duty: {n.department}',
               'This revised responsibility has no sufficiently close one-to-one counterpart in the original document.',
                after=[n],severity='low',confidence=max(.55,1-near)))
    rank={'duplicate':0,'missing':1,'transfer':2,'changed':3,'new':4}
    findings.sort(key=lambda f:(rank[f['type']],-f['confidence']))
    # Correct deterministic IDs across Python runs.
    for k,f in enumerate(findings,1):f['id']=f'F-{k:03d}'
    counts={kind:sum(f['type']==kind for f in findings) for kind in ['duplicate','missing','transfer','changed','new']}
    risk=min(100,counts['duplicate']*18+counts['missing']*13+counts['transfer']*6+counts['changed']*2)
    return {'summary':{'before_duties':len(before),'after_duties':len(after),'before_departments':len(set(d.department for d in before)),
       'after_departments':len(set(d.department for d in after)),'matched_duties':len(matches),'findings':len(findings),
       'counts':counts,'review_priority':risk,'threshold':threshold},
       'findings':findings,'before_duties':[asdict(d) for d in before], 'after_duties':[asdict(d) for d in after],
       'method':'Transparent text-similarity heuristics with anchored excerpts; not a verified legal or HR determination.',
       'limitations':['Similarity does not prove duplication or removal.','Bullets/headings are parsed heuristically; complex tables may require manual review.',
                      'Line numbers refer to extracted text for PDF/DOCX and original lines for TXT/MD.',
                      'An overlap may represent intentional shared responsibility.']}
