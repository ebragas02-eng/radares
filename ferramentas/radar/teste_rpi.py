#!/usr/bin/env python3
"""Testes da busca da última RPI (rpi.py) e da separação dos casos (marca_risco.py), sem internet.
Uso: python3 ferramentas/radar/teste_rpi.py"""
import csv, http.server, os, socket, sys, tempfile, threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ['RPI_ESPERA'] = '0'
import rpi, marca_risco, radar  # noqa: E402
import zipfile  # noqa: E402

ok = falhas = 0


def confere(c, m):
    global ok, falhas
    if c:
        ok += 1; print('  ok  ' + m)
    else:
        falhas += 1; print('  FALHA ' + m)


def falso(ultima_pub, ruido=None):
    """Servidor imitado: existe até ultima_pub; ruido(n, vez) devolve None (queda) para simular SSL/conexão."""
    vezes = {}

    def consulta(n):
        vezes[n] = vezes.get(n, 0) + 1
        if ruido and ruido(n, vezes[n]):
            return None
        return n <= ultima_pub
    consulta.vezes = vezes
    return consulta


print('última RPI')
confere(rpi.ultima(2900, falso(2917), dorme=lambda s: None) == 2917, 'de 2900 acha a 2917 (sem número fixo)')
confere(rpi.ultima(2917, falso(2917), dorme=lambda s: None) == 2917, 'semente igual à última')
confere(rpi.ultima(2500, falso(2917), dorme=lambda s: None) == 2917, 'semente muito antiga: acha em poucas consultas')
c = falso(2917); rpi.ultima(2500, c, dorme=lambda s: None)
confere(sum(c.vezes.values()) < 30, f'busca em saltos e binária: {sum(c.vezes.values())} consultas de 2500 a 2917')
confere(rpi.ultima(2930, falso(2917), dorme=lambda s: None) == 2917, 'semente que ainda não existe: desce até a última publicada')
# quedas de SSL/conexão nas 3 primeiras tentativas de cada número: a busca insiste e acerta
confere(rpi.ultima(2900, falso(2917, lambda n, v: v <= 3), dorme=lambda s: None) == 2917, 'três quedas seguidas por número: tenta de novo e acha a 2917')
# queda permanente num número do caminho: não chuta, avisa indeterminado
try:
    rpi.ultima(2900, falso(2917, lambda n, v: n == 2917), dorme=lambda s: None); confere(False, 'queda permanente vira indeterminado')
except rpi.Indeterminado:
    confere(True, 'queda permanente no meio da busca: indeterminado (não chuta número)')
# espera crescente entre as tentativas
esperas = []
rpi.ESPERA = 10
rpi.ultima(2916, falso(2917, lambda n, v: n == 2917 and v <= 2), dorme=esperas.append)
rpi.ESPERA = 0
confere(esperas[:2] == [10, 20], 'espera crescente entre as tentativas (10 s, 20 s)')

print('consulta HTTP de verdade (servidor local)')


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        n = int(self.path.split('RM')[1].split('.')[0])
        if n == 1:
            self.send_response(206); self.end_headers(); self.wfile.write(b'PK\x03\x04' + b'x' * 100)
        elif n == 2:
            self.send_response(200); self.send_header('content-type', 'text/html'); self.end_headers(); self.wfile.write(b'<html>nada</html>')
        elif n == 3:
            self.send_response(404); self.end_headers()
        elif n == 4:
            self.send_response(503); self.end_headers()
        elif n == 5:
            self.connection.shutdown(socket.SHUT_RDWR)   # conexão derrubada no meio, como a do INPI


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
rpi.URL = 'http://127.0.0.1:%d/txt/RM{n}.zip' % srv.server_address[1]
confere(rpi._consulta(1) is True, 'ZIP de verdade = existe')
confere(rpi._consulta(2) is False, 'página HTML com 200 = não existe')
confere(rpi._consulta(3) is False, '404 = não existe')
confere(rpi._consulta(4) is None, '503 = indeterminado (tenta de novo)')
confere(rpi._consulta(5) is None, 'conexão derrubada = indeterminado (tenta de novo)')
srv.shutdown()

print('casos de várias RPIs num CSV só')
d = tempfile.mkdtemp()
xml = '''<?xml version="1.0" encoding="UTF-8"?>
<revista numero="{n}" data="{data}">
 <processo numero="9{n}01"><despachos><despacho codigo="IPAS024" nome="Indeferimento do pedido"/></despachos>
  <titulares><titular nome-razao-social="SABOR BOM COMERCIO LTDA" pais="BR" uf="SP"/></titulares><marca><nome>SABOR BOM</nome></marca>
  <classe-nice codigo="43"/></processo>
 <processo numero="9{n}02"><despachos><despacho codigo="IPAS136" nome="Notificação de oposição"/></despachos>
  <titulares><titular nome-razao-social="FULANO DE TAL" pais="BR" uf="SP"/></titulares><marca><nome>PESSOA</nome></marca></processo>
 <processo numero="9{n}03"><despachos><despacho codigo="IPAS136" nome="Notificação de oposição"/></despachos>
  <titulares><titular nome-razao-social="CASA FORTE LTDA" pais="BR" uf="SP"/></titulares><procurador>ESCRITORIO X</procurador><marca><nome>FORTE</nome></marca></processo>
</revista>'''
for n, data in ((2916, '24/11/2026'), (2917, '01/12/2026')):
    open(os.path.join(d, f'RM{n}.xml'), 'w', encoding='utf-8').write(xml.format(n=n, data=data))
marca_risco.main([os.path.join(d, 'RM2916.xml'), os.path.join(d, 'RM2917.xml')], os.path.join(d, 'casos.csv'))
rows = list(csv.DictReader(open(os.path.join(d, 'casos.csv'), encoding='utf-8')))
confere(len(rows) == 2 and {r['rpi'] for r in rows} == {'2916', '2917'}, 'uma empresa sem procurador por RPI (pessoa física e quem tem procurador ficam de fora)')
confere(rows[1]['prazo_ate'] == '2027-01-30' and rows[1]['tipo'] == 'indeferimento', 'prazo de 60 dias corridos da data da RPI')
marca_risco.main([], os.path.join(d, 'vazio.csv'))
confere(list(csv.DictReader(open(os.path.join(d, 'vazio.csv'), encoding='utf-8'))) == [], 'sem RPI nova: CSV vazio, sem erro')

print('e-mail achado na base do CNPJ (radar.py risco)')
def zipa(nome, linhas):
    with zipfile.ZipFile(os.path.join(d, nome), 'w') as z:
        z.writestr(nome.replace('.zip', '.csv'), '\n'.join(';'.join('"%s"' % c for c in l) for l in linhas).encode('latin-1'))
zipa('Empresas0.zip', [['12345678', 'SABOR BOM COMERCIO LTDA', '2062', '49', '1000,00', '05', '']])
est = ['12345678', '0001', '90', '1', 'SABOR BOM', '02'] + [''] * 13 + ['SP'] + [''] * 7 + ['dono@saborbom.com.br']
zipa('Estabelecimentos0.zip', [est])
achados = radar.risco(d, os.path.join(d, 'casos.csv'))
confere(len(achados) == 2 and achados[0]['email'] == 'dono@saborbom.com.br' and achados[0]['cnpj'] == '12345678000190', 'os 2 casos ganham o e-mail e o CNPJ da empresa')

print(f'\n{ok} ok, {falhas} falha(s)')
sys.exit(1 if falhas else 0)
