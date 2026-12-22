#!/usr/bin/env python3
"""Pasa la hoja «ControlMensualJESUS dd-mm-aaaa.xlsx» a config/personalhoja.json (Personal › Control mensual).
Recalcula las fórmulas con LibreOffice. uso: hoja_personal.py <excel> <salida.json> [desde=2023-01]"""
import sys,re,json,os,datetime,subprocess,tempfile,openpyxl
MES="enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
f,out=sys.argv[1:3];desde=sys.argv[3] if len(sys.argv)>3 else "2023-01"
t=tempfile.mkdtemp();subprocess.run(["soffice","--headless","--convert-to","xlsx","--outdir",t,f],check=True,capture_output=True,timeout=300)
wb=openpyxl.load_workbook(os.path.join(t,os.path.basename(f)),data_only=True)
def dia(v): return v.strftime("%d/%m/%Y") if isinstance(v,(datetime.datetime,datetime.date)) else re.sub(r"\s+"," ",str(v or "")).strip()
def rgb(c): return (c.fill.fgColor.rgb or "") if c.fill.fill_type and c.fill.fgColor.type=="rgb" else ""
def est(c):
    v=dia(c.value).upper();col=str(rgb(c))[-6:]
    if "DEVUEL" in v: return "mal"
    if col=="FFC000": return "env"
    if "PENDIENTE" in v or col=="FFFF00": return "pend"
    return "ok" if v else "pend"
AJENAS=re.compile(r"mam[aá]|pap[aá]|hadas",re.I)
def n2(v): return round(v,2) if isinstance(v,(int,float)) else None
def bloques(ws):
    """Los demás bloques de la hoja. «Datos bancos» (claves y cuentas) no se copia nunca."""
    pos={}
    for row in ws.iter_rows(max_col=26,max_row=60):
        for c in row:
            if isinstance(c.value,str): pos.setdefault(c.value.strip(),(c.row,c.column))
    pr=next((p for t,p in pos.items() if t.startswith("Préstamos Banco") and p[1]>10),None)
    g=lambda r,c:ws.cell(r,c).value
    o={}
    if "Gastos fijos mensuales" in pos:
        r,c=pos["Gastos fijos mensuales"];l=[]
        for i in range(r+1,r+22):
            b=dia(g(i,c))
            if re.match("total( gastos|$)",b.lower()): break
            if b and n2(g(i,c+1)) is not None: l.append([b,n2(g(i,c+1)),dia(g(i,c+2))])
        if l:o["gas"]=l
    if "Seguros viviendas" in pos:
        r,c=pos["Seguros viviendas"]
        l=[[dia(g(i,c)),n2(g(i,c+1))] for i in range(r+1,r+16) if g(i,c) and n2(g(i,c+1)) is not None]
        if l:o["seg"]=l
    if "Valor" in pos:
        r,c=pos["Valor"];h={dia(ws.cell(r,k).value).upper():k for k in range(c,c+14) if g(r,k)};l=[]
        for i in range(r+1,r+22):
            b=dia(g(i,c))
            if not b or b.upper().startswith("SITUACI"): continue
            q=lambda n:g(i,h[n]) if n in h else None
            x={"b":b,"i":n2(q("INVERSION")),"n":n2(q("Nº ACCIONES")),"pc":n2(q("PRECIO COMPRA")),"pa":n2(q("PRECIO ACTUAL")),"g":n2(q("BENEFICIO")),"v":n2(q("VALOR ACTUAL")),"bal":n2(q("BALANCE")),"fv":dia(q("FECHA VENTA"))}
            l.append({k:v for k,v in x.items() if v not in (None,"")})
            if i>r+20: break
        if l:o["car"]=l
    if "SALDO ACTUAL" in pos:
        r,c=pos["SALDO ACTUAL"];l=[]
        for i in range(r+1,r+9):
            b=dia(g(i,c-1));v=n2(g(i,c))
            if b.upper()=="TOTAL SALDO": o["salT"]=v;break
            if b and v is not None and not AJENAS.search(b): l.append([b,v])
        if l:o["sal"]=l
    if pr:
        r,c=pr;h={dia(g(r,k)).lower():k for k in range(c+1,c+8) if g(r,k)};l=[]
        for i in range(r+1,r+8):
            b=dia(g(i,c))
            if not b: continue
            x=[b,n2(g(i,c+1)),n2(g(i,h["cuotas ptes"])) if "cuotas ptes" in h else None,dia(g(i,c+3)),n2(g(i,h["cuota mensual"])) if "cuota mensual" in h else None,n2(g(i,h["capital pendiente"])) if "capital pendiente" in h else None]
            l.append(x)
            if b.startswith("Total"): break
        if l:o["pre"]=l
    return o
meses=[]
for ws in wb:
    m=re.match(r"([a-záéíóú]+)\s*(\d+)?$",ws.title.strip().lower())
    if not m or m[1] not in MES or not m[2]: continue
    y=int(m[2]);y+=2000 if y<100 else 0;k="%04d-%02d"%(y,MES.index(m[1])+1)
    if k<desde: continue
    cab={dia(c.value).upper():c.column for c in ws[3] if c.value and c.column>6}
    fin=next(r for r in range(4,60) if dia(ws.cell(r,2).value).startswith("Total") or dia(ws.cell(r,5).value).startswith("Total"))
    d={"k":k,"prof":[],"pers":[],"tot":[]}
    num=lambda r,n:(lambda v:round(v,2) if isinstance(v,(int,float)) else None)(ws.cell(r,cab[n]).value) if n in cab else None
    for r in range(4,fin):
        b=dia(ws.cell(r,2).value)
        if b: d["prof"].append({"b":b,"f":dia(ws.cell(r,3).value),"e":est(ws.cell(r,3))})
        b=dia(ws.cell(r,5).value)
        if b:
            x={"b":b,"f":dia(ws.cell(r,6).value),"e":est(ws.cell(r,6))}
            for n,kk in (("CANTIDAD","c"),("LUZ","luz"),("AGUA","agua"),("GAS","gas"),("BASURA","basura")):
                v=num(r,n)
                if v: x[kk]=v
            if "BANCO" in cab: x["d"]=dia(ws.cell(r,cab["BANCO"]).value)
            d["pers"].append(x)
    for r in range(fin,fin+7):
        for c in (2,5):
            b=dia(ws.cell(r,c).value);v=ws.cell(r,c+1).value
            if re.match("Total|Ahorro",b) and isinstance(v,(int,float)): d["tot"].append([b,round(v,2)])
    if k>="2024-01": d.update(bloques(ws))
    meses.append(d)
meses.sort(key=lambda m:m["k"])
m=re.search(r"(\d\d)-(\d\d)-(\d{4})",os.path.basename(f))
json.dump({"actualizado":"-".join(reversed(m.groups())),"meses":meses},open(out,"w"),ensure_ascii=False)
print(len(meses),"meses",meses[0]["k"],"a",meses[-1]["k"],os.path.getsize(out),"bytes")
