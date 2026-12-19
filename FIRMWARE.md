# Firmware

## Versão identificada (runtime, CONFIRMADO)

| Campo | Valor |
|-------|-------|
| version | `4.6` (GET_INFO e UI "Firmware version: 4.6") |
| model | `TXW818-ST7701S-5.5inch-hor-clb` |
| region | `colinbao55_v2` |
| shape | `0BB1` |

## Atualização de firmware no software (estático, não executado)

Encontrado na análise estática do app oficial (não observado em captura passiva;
nenhum OTA/IAP foi acionado nesta investigação):

- `wchIap.jsc`: comandos `CMD_IAP_PROM`, `CMD_IAP_ERASE`, `CMD_IAP_VERIFY`,
  `CMD_IAP_END`, função `iapChecksum`, `sendCmd`, `flashFirmware`.
- `wchCh375.jsc`: transporte `Ch375IapTransport` via CH375 (`CH375DLL64.dll`),
  com `WriteEndP`/`ReadEndP`, `writeUInt32LE`/`readUInt32LE`.
- `wchOtaRunner.jsc`: `runWchOtaFlow`, `DEFAULT_ENTER_IAP_CMD`,
  `HID_ENTER_IAP_CMD`, `getOtaTargetVersion`, `buildWchOtaModel`.
- `device_hid.jsc`: `buildUartFrame`/`parseUartStatus` reaproveitados no fluxo IAP.

Conclusão: existe um subsistema de atualização IAP/OTA no app, voltado a
dispositivos WCH/CH375 da linha. Valores binários, bootloader e formatação
de imagem **não** foram recuperados nesta missão (exigem descompilação
aprofundada e/ou captura de um fluxo de atualização real).

## Arquitetura do controlador (fonte externa independente)

Segundo `serial-lcd-panel-client` (docs/PROTOCOL.md, seção de análise do fw 4.6):
o controlador é o **TXW818 da TaiXin Semiconductor** (núcleo **C-SKY CK803**).
A imagem OTA distribuída pela CDN da fabricante é um container proprietário
Hongtai (magic `iZ`, cabeçalho de 3072 B) envolvendo a imagem crua TXW818
mapeada em `0x18000000`. A string de modelo do nosso exemplar
(`TXW818-ST7701S-...`) é consistente com isso: TXW818 = MCU, ST7701S = controlador
do LCD. O subsistema WCH/CH375 do app oficial coexiste como transporte alternativo
(IAP) para outros modelos da linha.

A mesma fonte documenta que a persistência de mídia no dispositivo (temas,
vídeos) **não é alcançável** nesta geração de app/firmware: as funções
`upload`/`runTheme`/`setStartUpMedia` etc. do app 1.0.79 são corpos vazios,
e temas/vídeos são na verdade stream LIVE de JPEG (janela oculta do Electron
renderiza o vídeo e envia frames). O console `AT+` do SDK TXW818 existe no
firmware, mas não é exposto pelo USB-serial (ping `AT\r\n` sem resposta).

## Restrições respeitadas

Nenhuma atualização, gravação ou comando IAP foi emitido. Nenhum firmware
foi alterado.
