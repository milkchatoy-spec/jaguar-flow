# Hardware — Jungle Leopard Pro Flow 240 (controlador LCD)

## Identificação

| Item | Valor | Confiança |
|------|-------|-----------|
| Produto (no app) | Jungle Leopard Display / Screen display | CONFIRMADO |
| VID | 0x33C3 | CONFIRMADO |
| PID presente nesta máquina | 0x7792 | CONFIRMADO |
| PID adicional citado no código do JAGUAR-App | 0x7788 | DESCONHECIDO nesta máquina |
| Porta Windows | COM3 — "Dispositivo Serial USB" | CONFIRMADO |
| Instance ID | `USB\VID_33C3&PID_7792\A247503XX000000` | CONFIRMADO |
| Hub pai | Genesys `VID_05E3&PID_0608`, `Port_#0003.Hub_#0004`, endereço 3 | CONFIRMADO |

## Firmware (via GET_INFO, ver GET_INFO.md)

| Campo | Valor |
|-------|-------|
| model | `TXW818-ST7701S-5.5inch-hor-clb` |
| version | `4.6` |
| region | `colinbao55_v2` |
| shape | `0BB1` |
| uid | `817579039244` |
| width / height | 960 / 480 |
| brightness | 95 |
| angle | 0 |
| i_blocks / i_block_size / i_block_free | 4096 / 2048 / 63944 |
| i_path | (vazio) |
| diplay_on | true (grafado assim no firmware) |

Interpretação: controlador TXW818 com painel ST7701S de 5.5" montado horizontalmente,
resolução 960×480. O campo `i_blocks*` parece descrever um armazenamento interno
de blocos de 2048 bytes (superfície interna do firmware; sem uso nesta análise).

## Software oficial analisado

| Item | Valor |
|------|-------|
| Nome | Jungle Leopard Display |
| Caminho | `C:\Program Files\Jungle Leopard Display\Jungle Leopard Display.exe` |
| Tecnologia | Electron (string `Electron/39.8.5`), V8/8520 e V8/7848 |
| Unidades | `app.asar` (JS empacotado) + `app.asar.unpacked` (módulos nativos) |
| Bibliotecas de comunicação | `node-serialport`, `node-hid`, `usb` (libusb) |
| SDKs incluídos | `ingenic_display_driver`, `ch375_driver`, HWiNFO (sensores do PC) |

## Observação de escopo

O app oficial, neste dispositivo, **somente**:
- envia temas/fotos/vídeos/GIFs para o LCD;
- exibe no LCD widgets com dados do PC (temperaturas/utilização lidas no host).

CONFIRMADO por: ausência de qualquer pacote de comando novo ao interagir com
brilho, rotação, temas e categorias Water Cool/Fan Cool nas capturas dedicadas,
e pela presença de apenas interfaces CDC no dispositivo (ver USB_PROTOCOL.md).
