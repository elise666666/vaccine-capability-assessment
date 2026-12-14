"""Server-side diagnostic API; reference rows are never served as static files."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from model import Model,CODES,LABELS,ACTIONS,topsis
from wsgiref.simple_server import make_server
import os
ROOT=Path(__file__).resolve().parent
M=Model(pd.read_csv(ROOT/'reference.csv'))
GROUPS=[('A','研发投入能力',range(3)),('B','研发潜力',range(3,9)),('C','知识产权能力',range(9,11)),('D','产出能力',range(11,14))]
QUESTIONS=['研发投入金额占营业收入的比例是多少？','研发人员占全体员工的比例是多少？','政府补助金额占营业收入的比例是多少？','按原统计口径，在研疫苗管线共有多少项？','可复用技术专利占总技术专利的比例是多少？','全球与区域临床试验中心合并去重后共有多少个？','无形资产中软件的期末账面价值是多少？','按原统计口径，年报中“研发”关键词出现频次是多少？','已上市疫苗产品数占总疫苗管线数量的比例是多少？','疫苗相关专利的平均剩余保护期限是多少年？','已授权专利占总专利申请数的比例是多少？','按统一病原体及响应终点口径，从基因序列公布到研发响应终点经过多少天？','按原论文汇总口径，疫苗业务销售收入是多少？','呼吸系统相关疫苗保护效力的几何均值是多少？']
SCALE=np.array([100,100,100,1,100,1,1e-6,1,100,1,100,1,1e-8,100])
UNITS=['%','%','%','项','%','个','百万元人民币','次','%','年','%','天','亿元人民币','%']
NOTES=['使用相同统计期间；比例可能超过100%。','使用相同统计期间及人员范围。','与营业收入口径一致。','在研管线，非全部历史项目。','专利筛选范围需与原研究一致。','同一中心避免重复计数。','账面价值为数字化能力的代理指标。','年报范围与词频统计规则须一致；不以增加词频为目标。','分母为已上市及在研等原论文定义的总管线；不要通过缩减分母改善评价。','截至原统计时点的疫苗相关专利。','授权比例不等同于商业化转化。','越少越好。论文中逐企响应终点尚待统一核查。','仅疫苗业务，按论文既定年度/累计范围。','按原论文产品范围与CPI方法计算。']
# Empirical fifths, oriented so level 5 is favourable. Empty bins caused by ties are omitted.
BANDS=[]
for j in range(14):
    y=M.raw[:,j]*SCALE[j]*(-1 if j==11 else 1)
    edges=np.unique(np.quantile(y,[.2,.4,.6,.8])); bins=np.searchsorted(edges,y,side='right')
    bb=[]
    for k in range(len(edges)+1):
        vals=y[bins==k]
        if not len(vals): continue
        lower=float(edges[k-1]) if k else None; upper=float(edges[k]) if k<len(edges) else None
        bb.append(dict(level=k+1,lower=lower,upper=upper,value=float(np.median(vals)*(-1 if j==11 else 1)), reverse=j==11))
    BANDS.append(bb)
META=[dict(code=c,label=LABELS[j],question=QUESTIONS[j],unit=UNITS[j],note=NOTES[j],bands=BANDS[j]) for j,c in enumerate(CODES)]
DEMO_IDX=int(np.flatnonzero(M.names=='云南沃森')[0]) if '云南沃森' in M.names else 11

def result(payload):
    name=str(payload.get('name','')).strip()[:100] or '受评企业'
    mode=payload.get('mode','exact'); demo=mode=='demo'
    if mode not in ('exact','quick','demo'): raise ValueError('未知测评模式')
    if demo: raw=M.raw[DEMO_IDX].copy(); name=str(M.names[DEMO_IDX])+'（原样本演示）'
    elif mode=='quick':
        levels=payload.get('answers',[])
        if len(levels)!=14: raise ValueError('请完成全部14题')
        raw=np.array([next((b['value'] for b in BANDS[j] if b['level']==v),np.nan)/SCALE[j] for j,v in enumerate(levels)])
    else:
        vals=payload.get('answers',[])
        if len(vals)!=14 or any(v is None or isinstance(v,bool) for v in vals): raise ValueError('请填写全部14项指标')
        raw=np.array(vals,float)/SCALE
    if not np.isfinite(raw).all() or (raw<0).any() or (raw[[1,4,6+2,10,13]]>1).any(): raise ValueError('请检查输入；比率不得为负，A2、B2、B6、C2、D3不得超过100%。')
    d=M.diagnose(raw,DEMO_IDX if demo else None,.75)
    dims=[dict(code=c,name=n,score=float(topsis(d['z'][list(ix)],M.w[list(ix)]/M.w[list(ix)].sum())*100)) for c,n,ix in GROUPS]
    rows=[]
    for j,r in d['table'].iterrows():
        rows.append(dict(code=CODES[j],label=LABELS[j],value=float(raw[j]*SCALE[j]),unit=UNITS[j],shap=float(r['SHAP']),weight=float(M.w[j]),target=float(r['模拟目标']*SCALE[j]),gain=float(r['模拟得分增量']),peer=str(r['对标候选']),action=ACTIONS[j],out=bool(d['out_of_range'][j])))
    # Do not expose reference matrix or exact peer values; peer identities are diagnostic candidates only.
    return dict(name=name,mode=mode,score=d['score'],rank=d['rank'],total=30 if demo else 31,profile=d['profile'],tier=d['tier'],sd=d['sd'],base=M.base,dimensions=dims,rows=rows,notes=['快速模式使用所选区间内参照企业的指标中位数代入；并非企业实测值，排名及分型仅供粗略参考。'] if mode=='quick' else [])

def application(environ,start_response):
    path=environ.get('PATH_INFO','/'); method=environ.get('REQUEST_METHOD','GET')
    status='200 OK'; ct='application/json; charset=utf-8'
    try:
        if path=='/' and method=='GET': ct='text/html; charset=utf-8'; data=(ROOT/'index.html').read_bytes()
        elif path=='/api/questions' and method=='GET': data=json.dumps(META,ensure_ascii=False,allow_nan=False).encode()
        elif path=='/api/result' and method=='POST':
            size=int(environ.get('CONTENT_LENGTH') or 0)
            if not 0<size<=16384: raise ValueError('请求无效')
            data=json.dumps(result(json.loads(environ['wsgi.input'].read(size))),ensure_ascii=False,allow_nan=False).encode()
        elif path=='/health': data=b'{"status":"ok"}'
        else: status='404 Not Found'; data=b'{}'
    except (ValueError,TypeError,KeyError,StopIteration,AttributeError,OverflowError):
        status='400 Bad Request'; data=json.dumps({'error':'请检查14项输入、选项及百分比范围。'},ensure_ascii=False).encode()
    start_response(status,[('Content-Type',ct),('Cache-Control','no-store'),('X-Content-Type-Options','nosniff'),('Referrer-Policy','no-referrer')]); return [data]

if __name__=='__main__':
    with make_server('0.0.0.0',int(os.environ.get('PORT','8000')),application) as httpd: httpd.serve_forever()
