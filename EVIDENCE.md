# Evidence — capturas e frames de referência

## Método

- Captura passiva USB com **USBPcap** (`USBPcapCMD.exe -d \\.\USBPcap1`),
  sem injeção de pacotes. Análise com Wireshark/tshark/capinfos e scripts
  Python próprios (`analyze_pcap.py`, `analyze_cmds.py`, `analyze_addr.py`).
- Nenhum comando foi enviado ao dispositivo nestas capturas.

## Arquivos de captura (temporários — mover/arquivar)

| Arquivo | Tamanho | Conteúdo |
|---------|---------|----------|
| `usbtest3/cmd1.pcap` | 21 MB | teste 4 s (-A): descritores injetados; Jungle addr 11 |
| `usbtest3/jungle_capture1.pcap` | 166 MB | streaming contínuo; 33× LIVE/ACK; JPEG 58535 B idêntico ~30 FPS |
| `usbtest3/jungle_capture2.pcap` | 173 MB | streaming (addr 11 filtrado); só LIVE/ACK + JPEGs |
| `usbtest3/jungle_capture3_startup.pcap` | 153 MB | streaming até ~74 s; `ffd9ffd9` + cmd `0x14`; reenumeração 16→17 |
| `usbtest3/jungle_capture4_startup.pcap` | 24 MB | tentativa sem reabertura do app (zero tráfego do Jungle) |
| `usbtest3/jungle_capture5_startup.pcap` | 166 MB | **inicialização completa** (addr 17): CDC, sync, GET_INFO+JSON, `0x15`, `0x26`, `0x03`, LIVE |
| `usbtest3/jungle_capture6_brightness.pcap` | 155 MB | brilho 95→50: nenhum comando novo |
| `usbtest3/jungle_capture7_brightness_apply.pcap` | 145 MB | brilho 50→0→50: nenhum comando novo |
| `usbtest3/jungle_capture8_restart.pcap` | 184 MB | reinicialização (addr 19) + troca de tema: sequência idêntica, tema só muda JPEG |
| `usbtest3/jungle_capture9_rotate.pcap` | 132 MB | Rotate Left: nenhum comando novo |
| `usbtest3/jungle_capture10_watercool.pcap` | 100 MB | categoria Water Cool: nenhum comando novo |

Caminho permanente (arquivado em 2026-12-19):
`C:\Users\fimo\reverse-engineering\jungle-leopard-pro-flow-240\captures\`
(27 arquivos, ~1,42 GB; cópia verificada por tamanho, 0 divergências).
Os scripts de análise estão em `captures\scripts\` (`analyze_pcap.py`,
`analyze_pcap2.py`, `analyze_pcap3.py`, `analyze_cmds.py`, `analyze_addr.py`).
A cópia original em `C:\Users\fimo\AppData\Local\Temp\opencode\usbtest3\`
pode ser descartada.

## Frames-chave verificáveis

| Frame | Captura | Conteúdo |
|-------|---------|----------|
| 26 / 28 | cmd1 | Device descriptor (0x33C3/0x7792) / Configuration (67 B) |
| 818 / 820 | capture1 | LIVE OUT `55aa0700111701` / ACK IN `55aa080011001801` |
| 824 / 828 | capture1 | início JPEG `a7e40000 ffd8...` / cauda `...ffd9 2bdd` |
| 17124 / 17131 | capture5 | SET LINE CODING 2M8N1 / SET CONTROL LINE STATE DTR=1 |
| 17735 / 17737 | capture5 | sync `ffd9ffd9` / `00000000` |
| 17813 / 17819 | capture5 | GET_INFO OUT / resposta JSON 285 B |
| 17827 | capture5 | cmd `0x15` payload `00 03` |
| 21285 / 21293 | capture5 | cmd `0x26` payload `0a` / ACK |
| 21327 / 21337+21357 | capture5 | cmd `0x03` payload `5f` / ACK (6+2 B) |
| 35009 / 35015 | capture3 | `ffd9ffd9` / cmd `0x14` payload `0000` |

## Referência externa correlacionada

- `JL-PROTOCOL.md` — github.com/emaspa/infopanel-1 (branch `all-changes`),
  driver InfoPanel para a mesma família Hongtai/Jungle Leopard
  (reverse-engineered do mesmo `Jungle Leopard Display.exe` v1.0.52).
  Confirma framing, checksum sum16, GET_INFO/JSON, LIVE+JPEG com envelope
  `[u32 size][JPEG][u16 sum]`, terminador `FF D9 FF D9`, reset
  `FF D9 FF D9 00 00 00 00`, e nomeia os opcodes `0x03` (setLight),
  `0x14`, `0x15`, `0x26`, além de `0x01/0x0C/0x20/0x21/0x23/0x25`
  não observados aqui. Único ponto divergente: o exemplo de keep-alive
  da doc. traz checksum `11 01`; o valor capturado (e correto) é `17 01`.
- `hongtai-panel-main` (hongtai_panel/protocol.py) — cliente Python
  (Linux/pyserial) para VID 33C3:7791. Confirma framing, opcodes,
  códigos de erro e envelope de imagem; acrescenta keepalive 1,5 s,
  chunks de 20 KiB, budgets por modelo e suporte a fw ≤ 2.8 (JPEG cru).
- `JL-LCD-AIO` (jl_lcd.h) — driver C header-only para Windows (960×480).
  Confirma framing, envelope de imagem e keepalive ~1 s; documenta a
  sequência de brilho com EOI + `0x03` + rearme `0x11`/close `0x21`.
- `serial-lcd-panel-client` (docs/PROTOCOL.md) — cliente TS/Electron
  multi-plataforma; testado num 33C3:7792 (o mesmo PID do nosso aparelho).
  Confirma tudo e documenta fw/TXW818, gating de comandos por versão,
  OTA `0x0C` e a ausência de armazenamento on-device nesta geração.

Os quatro documentos convergem com as nossas capturas em todos os pontos
essenciais; nenhuma divergência de protocolo foi encontrada (só a do
checksum do exemplo de keep-alive acima, onde a captura prevalece).

## Verificações por script

- Checksums `sum16` conferidos em 100% dos pacotes `55 AA` das capturas 1–10.
- JPEGs: `[LE32 size][JPEG][LE16 sum]` conferido nas primeiras imagens de cada
  transferência amostrada (cap. 1: 5/5 OK, 58535 B, CHK 0xDD2B).
