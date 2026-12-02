# Radares

Rotinas automáticas públicas da Arizona Marcas e Patentes Ltda (CNPJ 23.644.667/0001-22).

- **Radar de empresas novas de SP:** lê a base aberta do CNPJ da Receita Federal e manda à Arizona, por token do próprio GitHub (sem senha guardada), as empresas abertas no mês anterior, uma vez por mês da base. Roda a cada 3 horas: o servidor da Receita passa horas ou dias recusando conexões vindas da nuvem e depois volta; a rodada sonda o servidor antes, baixa um arquivo por vez, guarda no cache o que já chegou (inteiro ou em pedaço) e desiste em minutos quando o servidor para de entregar, para a rodada seguinte continuar de onde parou. Quem decide quantos e-mails saem por dia é a Arizona, não esta rotina.
- **Marca em risco:** toda RPI de marcas do INPI traz pedidos de empresas sem procurador que receberam oposição, exigência ou indeferimento. A rotina descobre sozinha a RPI mais recente (sem número fixo), insiste quando o INPI derruba a conexão, separa esses casos, acha o e-mail da empresa na base aberta do CNPJ já guardada pelo radar acima e manda à Arizona pelo mesmo token do GitHub, que avisa a empresa do prazo. Roda todo dia; em dia sem RPI nova termina em segundos.

Este repositório guarda só código. Nenhum dado de empresa, cliente ou contato fica aqui: os registros das execuções mostram apenas contagens. Quem recebe e-mail pode sair da lista em um clique.

© 2026 Arizona Marcas e Patentes Ltda.
