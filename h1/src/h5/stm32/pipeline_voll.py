import json,random,time,sys,numpy as np,torch
from sentence_transformers import CrossEncoder, SentenceTransformer
torch.set_num_threads(4); random.seed(42); np.random.seed(42); torch.manual_seed(42)
OUT='/tmp/h5s/'; ML=256
A=json.load(open(OUT+'abschnitte.json')); nrs=[a['nr'] for a in A]; idx={n:i for i,n in enumerate(nrs)}
docs=[f"{a['nr']} {a['titel']}\n{a['text'][:1500]}" for a in A]
TEST={'3','6','7','8','30'}
train_idx=[i for i,n in enumerate(nrs) if n.split('.')[0] not in TEST]
Q=[l.rstrip('\n').split('|') for l in open(OUT+'queries.txt') if l.strip()]
# real test
F=json.load(open('/home/user/Masterthesis_Experiment/h1/input/fall3/fall.json'))
def rel(v):
    o=[]
    for x in v:
        if x.startswith('RM0090'): o+=[n.strip() for n in x.replace('RM0090 Abschn.','').split(',')]
    return o
real=[(s['id'],f"{s['name']}. {s['beschreibung']}",rel(s['vorgaben'])) for s in F['schritte']]
syn=[(f"S{i:02d}",l.split('|')[1].strip(),[n for n in l.split('|')[0].split(',') if n]) for i,l in enumerate(open(OUT+'synth_test.txt')) if l.strip()]
# hard negatives via multilingual bi-encoder, training chapters only, not same x.y
bi=SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2',device='cpu')
De=bi.encode([docs[i] for i in train_idx],batch_size=64,normalize_embeddings=True,show_progress_bar=False)
Qe=bi.encode([q for _,q in Q],batch_size=64,normalize_embeddings=True,show_progress_bar=False)
pairs=[]
for (n,q),qe in zip(Q,Qe):
    pre='.'.join(n.split('.')[:2])
    pairs.append((q,docs[idx[n]],1.0))
    order=np.argsort(-(De@qe)); hard=[]
    for j in order:
        m=nrs[train_idx[j]]
        if '.'.join(m.split('.')[:2])!=pre: hard.append(train_idx[j])
        if len(hard)==5: break
    pool=[i for i in train_idx if '.'.join(nrs[i].split('.')[:2])!=pre and i not in hard]
    for i in hard+random.sample(pool,5): pairs.append((q,docs[i],0.0))
json.dump([(p[0],p[1][:80],p[2]) for p in pairs],open(OUT+'paare.json','w'),ensure_ascii=False)
print('paare',len(pairs),flush=True)
Dall=bi.encode(docs,batch_size=64,normalize_embeddings=True,show_progress_bar=False)
POOL=1237
def evaluate(m,sets,name):
    res={}
    for sn,S in sets.items():
        rr=[];r10=[];det=[]
        for sid,q,R in S:
            bo=np.argsort(-(Dall@bi.encode(q,normalize_embeddings=True)))
            pool=bo[:POOL]
            sc=np.asarray(m.predict([(q,docs[i]) for i in pool],batch_size=64,show_progress_bar=False))
            order=list(pool[np.argsort(-sc)])+list(bo[POOL:]); rank={nrs[i]:k+1 for k,i in enumerate(order)}
            ranks=[rank[r] for r in R if r in rank]
            rr.append(1/min(ranks)); r10.append(np.mean([x<=10 for x in ranks])); det.append((sid,ranks))
        res[sn]={'mrr':float(np.mean(rr)),'r10':float(np.mean(r10)),'rr':rr,'detail':det}
        print(name,sn,'MRR %.3f R@10 %.3f'%(res[sn]['mrr'],res[sn]['r10']),flush=True)
    return res
sets={'real':real}
MOD='cross-encoder/mmarco-mMiniLMv2-L12-H384-v1'
t=time.time()
base=CrossEncoder(MOD,device='cpu',max_length=ML)
rb=evaluate(base,sets,'untrainiert'); print('t',round(time.time()-t),flush=True)
json.dump(rb,open(OUT+'base_voll.json','w'))
# training
from sentence_transformers.cross_encoder import CrossEncoderTrainer, CrossEncoderTrainingArguments
from sentence_transformers.cross_encoder.losses import BinaryCrossEntropyLoss
from datasets import Dataset
ds=Dataset.from_dict({'q':[p[0] for p in pairs],'d':[p[1] for p in pairs],'label':[p[2] for p in pairs]}).shuffle(seed=42)
m=CrossEncoder(MOD,device='cpu',max_length=ML)
args=CrossEncoderTrainingArguments(output_dir='/tmp/h5s/ckpt',num_train_epochs=2,per_device_train_batch_size=16,learning_rate=2e-5,warmup_steps=0.1,save_strategy='no',logging_steps=50,report_to='none',seed=42,use_cpu=True)
CrossEncoderTrainer(model=m,args=args,train_dataset=ds,loss=BinaryCrossEntropyLoss(m,pos_weight=torch.tensor(10.0))).train()
print('training t',round(time.time()-t),flush=True)
m.save('/tmp/h5s/modell_trainiert')
rt=evaluate(m,sets,'trainiert')
from scipy.stats import wilcoxon
for sn in sets:
    a,b=np.array(rt[sn]['rr']),np.array(rb[sn]['rr'])
    try: p=wilcoxon(a,b,alternative='greater').pvalue
    except Exception as e: p=None
    print('wilcoxon',sn,p,flush=True)
json.dump({'untrainiert':rb,'trainiert':rt},open(OUT+'ergebnis_mminilm_voll.json','w'),indent=1)
