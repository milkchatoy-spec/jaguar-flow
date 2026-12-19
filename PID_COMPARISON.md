# PID Comparison — 0x7792 vs 0x7788

## Estado

| PID | Evidência | Confiança |
|-----|-----------|-----------|
| 0x7792 | Dispositivo presente (COM3), descritores e tráfego completos capturados | CONFIRMADO |
| 0x7788 | Citado apenas no código do JAGUAR-App independente (rejeitado por política); nenhum dispositivo com esse PID encontrado nesta máquina | DESCONHECIDO |

## O que se sabe

- O JAGUAR-App (`lcd_display.py`) aceita somente `PID_7792` e recusa `0x7788`
  por decisão de código ("somente o dispositivo 7792 é aceito; 7788 é recusado por política").
- Nesta máquina, `Win32_PnPEntity`/`Win32_SerialPort` mostram apenas
  `USB\VID_33C3&PID_7792\A247503XX000000` (COM3). Não há instância `0x7788`.
- O software oficial usa whitelists (`vidWhiteList`/`pidWhiteList`,
  `lightVidWhiteList`/`lightPidWhiteList`, `hidWhiteList`) cujos conteúdos
  completos não foram extraídos do bytecode por completo.

## Referência externa (InfoPanel `JL-PROTOCOL.md`)

Segundo a documentação do driver InfoPanel para a mesma família Hongtai
(baseada no mesmo executável v1.0.52):

- PID de referência CDC: **`0x7788`**; SKUs OEM brancos: **`0x7791..0x7810`**.
  O nosso `0x7792` está dentro dessa faixa — ou seja, `0x7788` e `0x7792` são
  PIDs da **mesma família/protocolo**, variando por SKU/orientação
  (a doc cita 480×960 retrato e uma variante em tira 1920×462;
  o nosso exemplar é o 960×480 horizontal).
- Existe uma variante **não relacionada** SPI via CH340:
  VID `0x1A86` / PID `0x8040` (atrás do PID `0x7793`), RGB565 cru a 921600 baud.
  Transporte diferente; não se aplica ao nosso dispositivo CDC.

Estado: a faixa/PID de referência é **PROVÁVEL** (fonte externa consistente
com o descritor capturado); continua sem exemplar físico `0x7788` aqui.
A recusa do JAGUAR-App é política de código, não incompatibilidade provada.

## Para fechar o item

Seria necessário um exemplar físico `0x7788` (ou documentação oficial do PID)
e repetir identificação + captura passiva curta. Até lá, tratar como DESCONHECIDO
e **não** remover a restrição do JAGUAR-App sem evidência.
