"""Measured pilot losses for the project report; never presents losses as accuracy."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parent/'teacher-v1/evidence/training-v2'
def main():
    rows=json.loads((ROOT/'pilot-v1/loss_history.json').read_text(encoding='utf-8'))
    train=[r for r in rows if 'loss' in r];val=[r for r in rows if 'eval_loss' in r]
    fig,ax=plt.subplots(figsize=(8,4.8))
    fig.subplots_adjust(left=.1,right=.98,top=.88,bottom=.22)
    ax.plot([r['step'] for r in train],[r['loss'] for r in train],marker='o',color='#087f75',label='Training batch loss')
    if val:ax.scatter([r['step'] for r in val],[r['eval_loss'] for r in val],marker='D',s=65,color='#d56d25',label='Validation mean loss')
    ax.set(xlabel='Optimizer step',ylabel='Cross-entropy loss',title='Qwen3 4B conversation LoRA: one-epoch pilot')
    ax.grid(alpha=.2);ax.legend();fig.text(.1,.045,'80 training / 20 validation targets.\nLoss is not conversation accuracy or Studio execution success.',fontsize=8)
    fig.savefig(ROOT/'loss_curve.png',dpi=180);plt.close(fig)
    print(str(ROOT/'loss_curve.png'))
if __name__=='__main__':main()
