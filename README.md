# Radares

Rotinas automáticas públicas da Arizona Marcas e Patentes Ltda (CNPJ 23.644.667/0001-22).

- **Radar de empresas novas de SP:** lê a base aberta do CNPJ da Receita Federal e manda à Arizona, por token do próprio GitHub (sem senha guardada), as empresas abertas no mês anterior, uma vez por mês da base. Roda a cada 3 horas: o servidor da Receita passa horas ou dias recusando conexões vindas da nuvem e depois volta; a rodada sonda o servidor antes, baixa um arquivo por vez, guarda no cache o que já chegou (inteiro ou em pedaço) e desiste em minutos quando o servidor para de entregar, para a rodada seguinte continuar de onde parou. Quem decide quantos e-mails saem por dia é a Arizona, não esta rotina.

Este repositório guarda só código. Nenhum dado de empresa, cliente ou contato fica aqui: os registros das execuções mostram apenas contagens. Quem recebe e-mail pode sair da lista em um clique.

© 2026 Arizona Marcas e Patentes Ltda.
