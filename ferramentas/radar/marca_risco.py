"""Frente "Marca em risco": lê uma RPI de marcas e separa os casos de quem pediu SEM procurador.

Uso: python3 marca_risco.py <XML da RPI> [<XML de outra RPI> ...] <saida.csv>

Entra só: titular do Brasil com cara de empresa (o e-mail virá da base de CNPJ da Receita),
sem procurador e fora das designações do Protocolo de Madri.
Tipos: indeferimento (recurso), oposicao (manifestação), exigencia (cumprimento).
Prazo de 60 dias corridos contado da data da RPI (Lei 9.279/1996: recurso, manifestação e exigência).
O log mostra só contagens; a lista vai para o CSV (artefato privado do GitHub Actions).
"""
import csv
import datetime as dt
import re
import sys
import xml.etree.ElementTree as ET

PJ = re.compile(r'\b(LTDA|EIRELI|S\.?/?A\.?|ME|EPP|COMERCIO|COMÉRCIO|SERVICOS|SERVIÇOS|INDUSTRIA|INDÚSTRIA|'
                r'EMPREENDIMENTOS|ASSOCIA\w*|INSTITUTO|SOCIEDADE|COOPERATIVA|CONSULTORIA|DISTRIBUIDORA|'
                r'ALIMENTOS|TECNOLOGIA|CLINICA|CLÍNICA|ESCOLA|RESTAURANTE)\b')


def tipo_de(nome):
    n = (nome or '').lower()
    if 'designação' in n:
        return None
    if n.startswith('indeferimento do pedido'):
        return 'indeferimento'
    if n.startswith('notificação de oposição'):
        return 'oposicao'
    if n.startswith('exigência de mérito'):
        return 'exigencia'
    return None


def main(arquivos, saida):
    linhas = []
    for arq in arquivos:
        linhas += casos(arq)
    with open(saida, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0].keys()) if linhas else ['rpi'])
        w.writeheader()
        w.writerows(linhas)
    print(f'total: {len(linhas)} casos em {len(arquivos)} RPI(s)')


def casos(arq):
    raiz = None
    data_rpi = None
    numero = ''
    linhas = []
    cont = {'indeferimento': 0, 'oposicao': 0, 'exigencia': 0}
    for ev, el in ET.iterparse(arq, events=('start', 'end')):
        if ev == 'start' and raiz is None:
            raiz = el
            numero = el.get('numero', '')
            try:
                data_rpi = dt.datetime.strptime(el.get('data', ''), '%d/%m/%Y').date()
            except ValueError:
                data_rpi = None
            continue
        if ev != 'end' or el.tag != 'processo':
            continue
        p = el.find('.//procurador')
        if p is not None and (p.text or '').strip():
            el.clear(); continue
        t = el.find('.//titular')
        if t is None or t.get('pais') != 'BR':
            el.clear(); continue
        nome_tit = t.get('nome-razao-social') or ''
        if not PJ.search(nome_tit.upper()):
            el.clear(); continue
        for d in el.iter('despacho'):
            tp = tipo_de(d.get('nome'))
            if not tp:
                continue
            m = el.find('.//marca/nome')
            classes = sorted({c.get('codigo') for c in el.iter() if 'classe' in c.tag and c.get('codigo')})
            prazo = (data_rpi + dt.timedelta(days=60)).isoformat() if data_rpi else ''
            linhas.append({
                'rpi': numero, 'data_rpi': data_rpi.isoformat() if data_rpi else '', 'prazo_ate': prazo,
                'tipo': tp, 'processo': el.get('numero', ''),
                'marca': (m.text or '').strip() if m is not None else '',
                'classes': ' '.join(classes), 'titular': nome_tit.strip(), 'uf': t.get('uf') or '',
                'despacho': d.get('nome') or '', 'complemento': (d.findtext('texto-complementar') or '').strip()[:500],
            })
            cont[tp] += 1
        el.clear()
    sp = sum(1 for x in linhas if x['uf'] == 'SP')
    print(f'RPI {numero} ({data_rpi}): {len(linhas)} casos de empresas sem procurador; SP: {sp}')
    for k, v in cont.items():
        print(f'  {k}: {v}')
    return linhas


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    main(sys.argv[1:-1], sys.argv[-1])
