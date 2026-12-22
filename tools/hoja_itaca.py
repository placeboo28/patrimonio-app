#!/usr/bin/env python3
"""Pasa la hoja «Control TEMAS ITACA dd-mm-aaaa.xlsx» a config/itacahoja.json (pestaña ITACA de la app).
uso: hoja_itaca.py <excel> <salida.json>"""
import sys,re,json,os,datetime,openpyxl
MES="ENERO FEBRERO MARZO ABRIL MAYO JUNIO JULIO AGOSTO SEPTIEMBRE OCTUBRE NOVIEMBRE DICIEMBRE".split()
f,out=sys.argv[1:3]
wb=openpyxl.load_workbook(f,data_only=True)
def rgb(c): return c.fill.fgColor.rgb if c.fill.fill_type and c.fill.fgColor.type=="rgb" else ""
def txt(v):
    if v is None: return ""
    if isinstance(v,(datetime.datetime,datetime.date)): return v.strftime("%d/%m/%Y")
    return re.sub(r"\s+"," ",str(v)).strip()
meses=[]
for ws in wb:
    m=re.match(r"([A-ZÁÉÍÓÚ]+)\s*(\d+)?$",ws.title.strip().upper())
    if not m or m[1] not in MES: print("hoja saltada:",ws.title); continue
    y=int(m[2] or 2023); y+=2000 if y<100 else 0
    cab=[txt(c.value).upper() for c in ws[1]]; filas=[]
    for r in ws.iter_rows(min_row=2):
        a,b,c,*resto=r[:max(5,len(r))]
        if not any(x.value is not None for x in r): continue
        if rgb(b)=="FF92D050" and c.value is None: filas.append({"s":txt(b.value)}); continue
        dom=[];obs=[]
        for i,x in enumerate(resto,3):
            v=txt(x.value)
            if v: (dom if i<len(cab) and cab[i]=="DOMICILIACION" else obs).append(v)
        d={"b":txt(b.value)}
        if txt(a.value): d["x"]=1
        if c.value is not None: d["c"]=round(c.value,2) if isinstance(c.value,(int,float)) else txt(c.value)
        if dom: d["d"]=" · ".join(dom)
        if obs: d["o"]=" · ".join(obs)
        if any(rgb(x)=="FFFFC000" for x in r): d["n"]=1
        filas.append(d)
    meses.append({"k":"%04d-%02d"%(y,MES.index(m[1])+1),"f":filas})
meses.sort(key=lambda m:m["k"])
m=re.search(r"(\d\d)-(\d\d)-(\d{4})",os.path.basename(f))
json.dump({"actualizado":"-".join(reversed(m.groups())),"meses":meses},open(out,"w"),ensure_ascii=False)
print(len(meses),"meses",meses[0]["k"],"a",meses[-1]["k"],os.path.getsize(out),"bytes")
