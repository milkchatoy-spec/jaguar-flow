# Sensors — sensores e telemetria

## Neste controlador (VID_33C3/PID_7792): nenhum sensor exposto

O JSON do GET_INFO contém somente identidade/visualização/armazenamento:
`uid, width, height, diplay_on, brightness, i_blocks, i_block_size, i_block_free,
i_path, model, version, shape, region, angle`.

Não há temperatura de líquido, RPM de bomba/ventoinha, tensão ou qualquer
telemetria térmica no protocolo capturado. CONFIRMADO por inspeção integral
da resposta (285 bytes) e pela ausência de respostas periódicas além do ACK.

## Temperaturas exibidas no LCD: são do PC (host-side)

O app oficial lê sensores do computador (ex.: HWiNFO incluído no SDK,
`HWiNFO32.dll`/`HWiNFO64.dll`) e **renderiza** os valores (ex.: CPU 11%,
35 °C nos widgets da captura de tela) dentro do JPEG enviado ao painel.
Ou seja: a origem dos dados é o host, não o cooler.

## Implicação para a implementação independente

Para reproduzir o comportamento visual, a implementação deve:
1. ler CPU/GPU/etc. no host (WMI/LHM/HWiNFO/equivalente);
2. compor os widgets no JPEG 960×480;
3. transmitir via LIVE + JPEG (ver LCD_PROTOCOL.md).
