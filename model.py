"""Fixed-reference CRITIC-TOPSIS and exact empirical-background Shapley values."""
from itertools import combinations
from math import comb
import numpy as np
import pandas as pd

CODES = 'A1 A2 A3 B1 B2 B3 B4 B5 B6 C1 C2 D1 D2 D3'.split()
LABELS = ['研发投入强度','研发人员占比','政策资金支持强度','研发项目数','迭代工作能力','多中心临床试验布局','软件价值','研发能力重视程度','管线产出比','专利保护剩余期','专利成果转化率','研发系统响应速度','疫苗销售额','疫苗综合保护效力']
UNITS = ['比值','比值','比值','个（按论文汇总口径）','比值','中心数','人民币元','词频（按论文汇总口径）','比值','年','比值','天','人民币元','比值']
ACTIONS = ['核查核心管线的资金投入及配置效率，而非单纯提高投入比例。','核查关键岗位缺口和研发人员结构。','评估符合条件的公共科研项目与联合研发机会。','评估项目储备的技术可行性与资源配置。','评估共性技术平台、模块化研发与技术复用机会。','评估临床研究合作网络、中心管理和应急试验准备。','核查研发信息系统、数据整合与实际数字化能力；账面软件价值仅为代理指标。','核查研发战略、治理和执行机制；不以增加披露词频为目标。','评估项目筛选、阶段决策及产业化衔接；不得通过缩减分母虚增比率。','核查核心知识产权保护期限与后续布局。','核查专利申请质量和授权管理；授权比例不等同于商业化。','核查项目启动及跨部门协作流程，统一响应时间口径。','评估产品市场转化、供应和商业化能力；销售额是结果指标。','评估临床证据和产品组合；保护效力是结果指标，不是可直接调节的参数。']


def critic(z):
    w = z.std(axis=0, ddof=1) * (1 - np.corrcoef(z.T)).sum(axis=0)
    return w / w.sum()


def topsis(z, w):
    p = np.linalg.norm((z - 1) * w, axis=-1)
    n = np.linalg.norm(z * w, axis=-1)
    return n / (p + n)


class Model:
    def __init__(self, frame):
        self.names = frame['企业名称'].astype(str).to_numpy()
        self.raw = frame[CODES].to_numpy(float)
        self.lo, self.hi = self.raw.min(0), self.raw.max(0)
        if not np.isfinite(self.raw).all() or np.any(self.hi == self.lo):
            raise ValueError('Reference matrix must be finite and nonconstant.')
        self.z = self.normalize(self.raw)
        self.w = critic(self.z)
        self.scores = topsis(self.z, self.w)
        self.base = self.scores.mean()
        self.cuts = np.quantile(self.scores, [1/3,2/3])
        self.tiers = np.array([self.tier(s) for s in self.scores])
        groups = [set(range(3)),set(range(3,9)),set(range(9,11)),set(range(11,14))]
        self.subsets = [np.array(c) for c in combinations(range(14),12) if all(g.intersection(c) for g in groups)]
        self.sub_weights = [critic(self.z[:,c]) for c in self.subsets]
        self.sub_scores = np.array([topsis(self.z[:,c],w) for c,w in zip(self.subsets,self.sub_weights)])
        # Keep the historical simulation seed; reference matrices are never refitted for a new enterprise.
        self.draws = np.random.default_rng(20261127).choice(len(self.subsets),5000,replace=True)
        ranks = 1 + (self.sub_scores[:,:,None] < self.sub_scores[:,None,:]-1e-12).sum(axis=2)
        self.reference_sd = ranks[self.draws].std(axis=0,ddof=1)
        self.sd_cut = 2.5994  # Published thesis boundary, not re-estimated.

    def normalize(self, raw):
        z = np.clip((np.asarray(raw,dtype=float)-self.lo)/(self.hi-self.lo),0,1)
        z[...,11] = 1-z[...,11]
        return z

    def tier(self, score):
        return '领先' if score >= self.cuts[1] else '中坚' if score >= self.cuts[0] else '追赶'

    def rank(self, score, exclude=None):
        ref = np.delete(self.scores,exclude) if exclude is not None else self.scores
        return 1+int(np.sum(ref > score+1e-12))

    def stability(self, z, exclude=None):
        ranks=[]
        for c,w,s in zip(self.subsets,self.sub_weights,self.sub_scores):
            ref=np.delete(s,exclude) if exclude is not None else s
            ranks.append(1+np.sum(ref>topsis(z[c],w)+1e-12))
        r=np.asarray(ranks)[self.draws]
        return float(r.std(ddof=1)),float(r.mean()),np.quantile(r,[.025,.975])

    def shap(self, z):
        # Value of each coalition: substitute missing features jointly from each reference row.
        p=14; ids=np.arange(1<<p,dtype=np.int32)
        masks=((ids[:,None]>>np.arange(p))&1).astype(float)
        bg=self.z; w2=self.w**2
        pos0=((bg-1)**2*w2); neg0=(bg**2*w2)
        pos=np.maximum(0,pos0.sum(1)[None,:]+masks@(((z-1)**2*w2)-pos0).T)
        neg=np.maximum(0,neg0.sum(1)[None,:]+masks@((z**2*w2)-neg0).T)
        dplus,dminus=np.sqrt(pos),np.sqrt(neg)
        v=(dminus/(dplus+dminus)).mean(1)
        counts=masks.sum(1).astype(int)
        out=np.zeros(p)
        for j in range(p):
            absent=ids[(ids&(1<<j))==0]
            weight=np.array([1/(p*comb(p-1,k)) for k in range(p)])[counts[absent]]
            out[j]=np.sum(weight*(v[absent|(1<<j)]-v[absent]))
        return out

    def diagnose(self, raw, exclude=None, quantile=.75):
        raw=np.asarray(raw,float); z=self.normalize(raw)
        score=float(topsis(z,self.w)); phi=self.shap(z)
        sd,mean,interval=self.stability(z,exclude)
        tier=self.tier(score); pool=np.flatnonzero(self.tiers==tier)
        if exclude is not None: pool=pool[pool!=exclude]
        target=np.quantile(self.z[pool],quantile,axis=0)
        rows=[]
        for j in range(14):
            t=max(z[j],target[j]); change=z.copy();change[j]=t
            gain=float(topsis(change,self.w)-score)
            target_raw=self.lo[j]+(self.hi[j]-self.lo[j])*(1-t if j==11 else t)
            # Match candidates by score proximity, among same-tier firms superior on this indicator.
            candidates=[i for i in pool if self.z[i,j]>z[j]+1e-12]
            peer=min(candidates,key=lambda i:abs(self.scores[i]-score)) if candidates else None
            rows.append({'指标':CODES[j],'名称':LABELS[j],'原值':raw[j],'标准化':z[j],'CRITIC权重':self.w[j],'SHAP':phi[j], '模拟目标':raw[j] if t==z[j] else target_raw,'模拟得分增量':gain,'对标候选':self.names[peer] if peer is not None else '无同层更优候选','对标指标值':self.raw[peer,j] if peer is not None else np.nan,'建议':ACTIONS[j]})
        return dict(score=score,phi=phi,rank=self.rank(score,exclude),sd=sd,mean=mean,interval=interval,tier=tier,profile=('稳健' if sd<=self.sd_cut else '敏感')+tier+'型',table=pd.DataFrame(rows),target=np.maximum(z,target),out_of_range=(raw<self.lo)|(raw>self.hi),z=z)
