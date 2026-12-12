set -e
cd /home/claude/entrega
S=/root/.claude/skills/synced/56e18739-3b2d-46d0-9faf-5423589828ce_7747dcb1-427a-48f0-a98a-b9c4d632b24d/docx
F=Entregavel_Mes2_Mes3_Relatorio_Tecnico
gerar() { node relatorio.js >/dev/null; zip -d $F.docx '*/' >/dev/null 2>&1 || true; timeout 180 python3 $S/scripts/office/soffice.py --headless --convert-to pdf $F.docx >/dev/null 2>&1; }
rm -f paginas.json; gerar
python3 - <<'PY'
import json, subprocess, unicodedata
tit=json.load(open('titulos.json'))
n=int([l for l in subprocess.run(['pdfinfo','Entregavel_Mes2_Mes3_Relatorio_Tecnico.pdf'],capture_output=True,text=True).stdout.splitlines() if l.startswith('Pages')][0].split()[-1])
norm=lambda s:' '.join(unicodedata.normalize('NFC',s).split())
pags={}
for pg in range(3,n+1):
    txt=subprocess.run(['pdftotext','-f',str(pg),'-l',str(pg),'-layout','Entregavel_Mes2_Mes3_Relatorio_Tecnico.pdf','-'],capture_output=True,text=True).stdout
    linhas=[norm(l) for l in txt.splitlines()]
    for nv,t in tit:
        if t not in pags and norm(t) in linhas: pags[t]=pg
falt=[t for _,t in tit if t not in pags]
print('faltando',falt)
json.dump(pags,open('paginas.json','w'),ensure_ascii=False)
PY
gerar
python3 $S/scripts/office/validate.py $F.docx | tail -1
pdfinfo $F.pdf | grep Pages
