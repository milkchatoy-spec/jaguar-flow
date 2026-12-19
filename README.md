# Jungle Leopard Pro Flow 240 — Documentação de Engenharia Reversa

## Objetivo

Documentar o protocolo real do controlador LCD do Jungle Leopard Pro Flow 240,
capturado passivamente do software oficial **Jungle Leopard Display** (Electron),
para permitir uma implementação independente.

## Resumo do dispositivo

| Item | Valor | Confiança |
|------|-------|-----------|
| VID / PID | 0x33C3 / 0x7792 | CONFIRMADO |
| Instância Windows | `USB\VID_33C3&PID_7792\A247503XX000000` (COM3) | CONFIRMADO |
| Classe USB | CDC (02/02/01 + dados 0A) | CONFIRMADO |
| Endpoints | EP81 IN interrupt (8 B), EP01 OUT bulk (512), EP82 IN bulk (512) | CONFIRMADO |
| Serial | 2.000.000 baud, 8N1, DTR ligado | CONFIRMADO |
| Painel | 960×480, modelo firmware `TXW818-ST7701S-5.5inch-hor-clb` | CONFIRMADO |
| Firmware | versão `4.6`, região `colinbao55_v2`, shape `0BB1` | CONFIRMADO |
| UID | `817579039244` | CONFIRMADO |

## Protocolo em uma frase

Comandos seriais têm envelope `55 AA | LEN LE16 (total) | CMD | payload | CHK LE16`,
com `CHK = soma de todos os bytes anteriores & 0xFFFF`; imagens são transferidas como
`[SIZE LE32][JPEG][CHK LE16]` sem envelope, precedidas de um comando LIVE (`0x11`)
que o dispositivo confirma com ACK.

## Comandos confirmados

| CMD | Direção | Payload | Resposta | Significado | Confiança |
|-----|---------|---------|----------|-------------|-----------|
| 0x06 | OUT 7 B | — | JSON 285 B | GET_INFO | CONFIRMADO |
| 0x11 | OUT 7 B | — | ACK 8 B `...11 00...` | LIVE/keepalive (antes e durante imagens; ~1–1,5 s) | CONFIRMADO |
| 0x15 | OUT 9 B | `00 03` | nenhuma observada | setMotionTimeout [mode, secs] | PROVÁVEL (ref. externa) |
| 0x26 | OUT 8 B | `0a` | ACK 8 B | setRealTimePlayTimeout [secs] | PROVÁVEL (ref. externa) |
| 0x03 | OUT 8 B | `5f` (95) | ACK 8 B (pode vir 6+2) | setLight [brilho 0..100] | CONFIRMADO (ref. externa; sem efeito visível no backlight segundo 2 projetos) |
| 0x14 | OUT 9 B | `00 00` | nenhuma observada | setMotionBeforeOffScreen [mode, secs] | PROVÁVEL (ref. externa) |
| 0x21 | OUT 7 B | — | — | CLOSE/standby (fw ≥ 3.1; o app usou `0x14`) | INFERIDO (ref. externa; não enviado aqui) |
| — | OUT 4 B | `ff d9 ff d9` | — | sync/clear (metade do clear-screen) na abertura e no fechamento | CONFIRMADO (bytes) |
| — | OUT 4 B | `00 00 00 00` | — | segunda metade do clear-screen na abertura | CONFIRMADO (bytes) |

## O que NÃO é controlado por este dispositivo (CONFIRMADO por observação)

- Bomba, ventoinhas e RGB: nenhum comando observado ao clicar nas categorias
  correspondentes; o app oficial só controla o LCD (temas/fotos/vídeos/GIFs)
  e exibe temperaturas do PC nos widgets do tema (dados do host, não do controlador).
- Rotação e troca de tema: **host-side** — confirmado: o app oficial aplica esses
  efeitos internamente (mudança de JPEG temático, rotação da imagem). Não há
  comandos USB dedicados para rotação ou troca de tema na família Hongtail/
  Jungle Leopard (confere a doc. externa JL-PROTOCOL.md, que não lista esses
  opcodes). O cliente `jungle_lcd_client.py` transmite apenas o JPEG já preparado.
- Brilho (slider): nas capturas 6/7 não foi visto `0x03` ao vivo (provável desencontro de timing). **Teste ativo final: `0x03 00` apaga a tela** e o valor persiste no firmware (GET_INFO mostrou 0 depois); recuperar com `0x03 95` + `0x11` + frames. A doc. externa dizia "sem efeito visível" — no nosso fw 4.6 tem efeito.
- Com o app oficial (ou qualquer processo) sem a porta aberta, a tela fica desligada; `0x21` close desliga a tela e derruba o link CDC (recuperável reabrindo a porta).

## Arquivos desta pasta

- `HARDWARE.md` — identificação física/USB
- `USB_PROTOCOL.md` — descritores e endpoints
- `SERIAL_PROTOCOL.md` — enquadramento, checksum, sequência CDC
- `GET_INFO.md` — comando 0x06 e o JSON de resposta
- `COMMANDS.md` — catálogo de comandos
- `LCD_PROTOCOL.md` — LIVE, ACK e transferência JPEG
- `PUMP.md`, `FAN_CONTROL.md`, `RGB.md` — sem evidência neste controlador
- `SENSORS.md` — temperaturas são do PC (host), não do cooler
- `FIRMWARE.md` — versão e IAP (estático)
- `PID_COMPARISON.md` — 0x7792 confirmado; 0x7788 não presente
- `EVIDENCE.md` — capturas e frames de referência
- `UNKNOWN.md` — lacunas

## Evidência principal

Capturas passivas com USBPcap (`USBPcapCMD.exe -d \\.\USBPcap1 -A --inject-descriptors`),
analisadas com Wireshark/tshark e script Python próprio. Ver `EVIDENCE.md`.

## Licença e avisos legais

- **Licença:** MIT (ver `LICENSE`) para esta documentação e o cliente
  `jungle_lcd_client.py`.
- **Sem afiliação:** este projeto não é afiliado, endossado nem patrocinado
  pela Jungle Leopard, Hongtai ou TaiXin. Nomes de produtos e marcas
  pertencem aos seus donos (uso nominativo).
- **Sem material da fabricante:** nada de binários, DLLs, firmware, código
  descompilado ou arte da fabricante está incluído.
- **Capturas não redistribuíveis:** a pasta `captures/` contém frames JPEG de
  temas renderizados pelo software oficial; para publicar, distribua apenas
  os `.md` e o cliente Python (já excluída no `.gitignore`).
- Detalhes completos: `NOTICE.md`.

*Uso apenas em hardware que você possui ou está autorizado a analisar.*
