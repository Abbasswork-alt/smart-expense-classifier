"""CPU fine-tuning of the last transformer block and a new seven-way head."""
import json,sys,time
from pathlib import Path
from experiments.phase5.compare import read,score,MODELS
import numpy as np

def train(key):
    # Use the project sklearn/numpy with ML packages installed in tmp only.
    sys.path.insert(0,str(Path('tmp/phase5libs').resolve()))
    import torch
    from transformers import AutoModel,PreTrainedTokenizerFast
    from safetensors.torch import save_file
    torch.set_num_threads(3)
    torch.manual_seed(525)
    root=Path('tmp/phase5weights')/key
    revision=(root/'revision.txt').read_text()
    tok=PreTrainedTokenizerFast(tokenizer_file=str(root/'tokenizer.json'),
        pad_token='[PAD]' if key=='distil' else '<pad>')
    model=AutoModel.from_pretrained(root,local_files_only=True,use_safetensors=True)
    model.requires_grad_(False)
    block=(model.transformer.layer if key=='distil' else model.encoder.layer)[-1]
    block.requires_grad_(True)
    train_data,val=read('train'),read('validation')
    classes,y=np.unique(train_data[:,1],return_inverse=True)
    head=torch.nn.Linear(model.config.hidden_size,7)
    optimizer=torch.optim.AdamW([{'params':block.parameters(),'lr':2e-5},
                                 {'params':head.parameters(),'lr':.001}])
    def logits(texts):
        batch=tok(list(map(str,texts)),padding=True,truncation=True,max_length=64,
                  return_token_type_ids=False,return_tensors='pt')
        hidden=model(**batch).last_hidden_state
        mask=batch['attention_mask'].unsqueeze(-1)
        return head((hidden*mask).sum(1)/mask.sum(1))
    rng=np.random.default_rng(525)
    for epoch in range(2):
        model.eval()
        block.train()
        for ix in np.array_split(rng.permutation(len(y)),625):
            optimizer.zero_grad()
            loss=torch.nn.functional.cross_entropy(logits(train_data[ix,0]),torch.tensor(y[ix],dtype=torch.long))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(list(block.parameters())+list(head.parameters()),1.)
            optimizer.step()
        model.eval()
        start=time.perf_counter()
        with torch.no_grad():
            probs=torch.cat([logits(b).softmax(1) for b in np.array_split(val[:,0],132)]).numpy()
        name=key+str(epoch+1)
        score(name,val,probs,classes,time.perf_counter()-start)
        weights={prefix+'.'+k:v.contiguous() for prefix,obj in [('block',block),('head',head)]
                 for k,v in obj.state_dict().items()}
        save_file(weights,str(MODELS/(name+'.safetensors')),metadata={'revision':revision,'classes':json.dumps(classes.tolist())})

if __name__=='__main__':
    if sys.argv[1] not in ('distil','xlm'):
        raise ValueError('Unknown model')
    train(sys.argv[1])
