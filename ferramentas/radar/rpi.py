#!/usr/bin/env python3
"""Acha a RPI de marcas mais recente publicada pelo INPI (revistas.inpi.gov.br/txt/RM<n>.zip), sem número fixo.

Uso:
  python3 rpi.py ultima --desde N      imprime o número da última RPI (N = uma RPI que já existe, ex.: a última processada)

Como decide (02/12/2026):
  - uma RPI "existe" quando o servidor entrega os primeiros bytes de um ZIP de verdade (assinatura PK). Página HTML,
    404 ou outro código = não existe (ainda);
  - queda de conexão, erro de SSL, tempo esgotado ou erro 5xx = indeterminado: tenta de novo com espera crescente;
    se continuar indeterminado, a busca para SEM chutar (sai com código 3) e a rodada seguinte tenta de novo;
  - as RPIs são numeradas em sequência, uma por semana: a busca avança em saltos (1, 2, 4...) a partir de N até achar
    uma que não existe, depois faz busca binária entre a última que existe e a primeira que não existe. Para não confundir
    um número ainda não publicado com uma falha pontual, a "primeira que não existe" é conferida também no número seguinte.
O log mostra só números de RPI e códigos de resposta."""
import http.client, os, ssl, sys, time, urllib.error, urllib.request

URL = os.environ.get('RPI_URL', 'https://revistas.inpi.gov.br/txt/RM{n}.zip')
AGENTE = 'ArizonaRadar/1.0 (+https://github.com/ebragas02-eng/radares)'
TENTATIVAS = int(os.environ.get('RPI_TENTATIVAS', '5'))
ESPERA = float(os.environ.get('RPI_ESPERA', '15'))


class Indeterminado(Exception):
    pass


def _consulta(n):
    """True = existe (ZIP), False = não existe, None = falha de rede ou do servidor."""
    req = urllib.request.Request(URL.format(n=n), headers={'Range': 'bytes=0-1023', 'User-Agent': AGENTE})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.read(4)[:2] == b'PK'
    except urllib.error.HTTPError as e:
        if e.code >= 500 or e.code == 429:
            print(f'RM{n}: servidor respondeu {e.code}', file=sys.stderr)
            return None
        return False
    except (urllib.error.URLError, ssl.SSLError, ConnectionError, TimeoutError, OSError, http.client.HTTPException) as e:
        print(f'RM{n}: sem conexão ({type(getattr(e, "reason", e)).__name__})', file=sys.stderr)
        return None


def existe(n, consulta=None, dorme=time.sleep):
    consulta = consulta or _consulta
    for t in range(1, TENTATIVAS + 1):
        r = consulta(n)
        if r is not None:
            return r
        if t < TENTATIVAS:
            dorme(ESPERA * t)
    raise Indeterminado(n)


def ultima(desde, consulta=None, dorme=time.sleep, teto=None):
    """Número da última RPI publicada, partindo de `desde` (que precisa existir)."""
    e = lambda n: existe(n, consulta, dorme)
    if not e(desde):
        # a semente não existe (servidor mudou de endereço?): desce até achar, no máximo 60 semanas
        for n in range(desde - 1, desde - 61, -1):
            if e(n):
                desde = n
                break
        else:
            raise Indeterminado(desde)
    lo, passo = desde, 1          # lo existe
    while True:
        hi = lo + passo
        if teto and hi > teto:
            hi = teto
        if not e(hi):
            break
        lo, passo = hi, passo * 2
        if teto and lo >= teto:
            return lo
    while hi - lo > 1:            # lo existe, hi não
        m = (lo + hi) // 2
        if e(m):
            lo = m
        else:
            hi = m
    # confirmação: o número seguinte também não pode existir (falha pontual que pareceu "não existe")
    if e(lo + 2):
        return ultima(lo + 2, consulta, dorme, teto)
    return lo


if __name__ == '__main__':
    if len(sys.argv) >= 4 and sys.argv[1] == 'ultima' and sys.argv[2] == '--desde':
        try:
            print(ultima(int(sys.argv[3])))
        except Indeterminado as x:
            print(f'indeterminado: o INPI não respondeu de forma conclusiva (RM{x.args[0]})', file=sys.stderr)
            sys.exit(3)
    else:
        print(__doc__)
        sys.exit(2)
