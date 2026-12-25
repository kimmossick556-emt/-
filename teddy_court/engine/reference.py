"""reference.py - collects the docstrings of all models and tools into docs/api.md. python reference.py"""
import ast,os,re
H=os.path.dirname(os.path.abspath(__file__)); OUT=[]
PICK=dict(shoot=['k','poses','pose_mix','loud','lips','saying','word','alive','on','Shot','Sets'],stage=None,scenes_d=['child','under','hidden'],gap=None,living=None,court=['court','Court'],toys=['Puppet','bear','bead'],dino=['dino','Dino'],rabbit=['rabbit','Rabbit','cap'],props=None,girl_body=['girl','Girl','soft'],heads_a=['girl_head','Girl'],heads_parents=None,parents_body=None,turn=None,rooms=None,labels=['nametag','title','care_label'],felt=['lamp','aim','world','Cam','joint','turn','mat','plastic','glow','ball','solid','tube','thread','bez','fluff','link'])
SKIP={'parents_body':{'Sew','Ride','Soft','Felt','Cloth','Flap','fabric'}}
def doc(n): return re.sub(r'\s*\n\s*',' ',ast.get_docstring(n) or '').strip()
def args(n): a=ast.unparse(n.args); return re.sub(r'^(s|self),?\s*','',a)
def main():
    for m,names in PICK.items():
        p=f'{H}/{m}.py'
        if not os.path.exists(p): continue
        t=ast.parse(open(p).read()); OUT.append(f'\n## {m}.py\n\n{doc(t)}\n')
        for n in t.body:
            if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and not n.name.startswith('_') and (names is None or n.name in names) and n.name not in SKIP.get(m,()):
                if isinstance(n,ast.FunctionDef):
                    if doc(n): OUT.append(f'- `{n.name}({args(n)})` – {doc(n)}')
                else:
                    OUT.append(f'- class `{n.name}` – {doc(n)}')
                    for f in n.body:
                        if isinstance(f,ast.FunctionDef) and not f.name.startswith('_') and doc(f): OUT.append(f'  - `.{f.name}({args(f)})` – {doc(f)}')
    notes=f'{H}/../docs/notes.md'; head='# Functions of the workshop\n\nCollected from the source by `python reference.py`. Metres, degrees, z up, figures look toward −Y, their left hand is on +X.\n'
    open(f'{H}/../docs/api.md','w').write(head+(open(notes).read() if os.path.exists(notes) else '')+'\n'.join(OUT)+'\n'); print(sum(map(len,OUT)),'characters')
main()
