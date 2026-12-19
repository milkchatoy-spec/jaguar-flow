# GET_INFO (CMD 0x06)

## Pedido (host → dispositivo, EP01 OUT, 7 bytes)

```
55 aa 07 00 06 0c 01
```

CONFIRMADO no tráfego oficial (capturas de inicialização 5 e 8).
Checksum: 0x55+0xAA+0x07+0x00+0x06 = 0x010C → `0c 01` ✓

## Resposta (dispositivo → host, EP82 IN, 285 bytes)

Envelope `55 aa 1d 01 06` (LEN total 0x011D = 285, CMD 0x06), seguido do JSON ASCII:

```json
{"cmd":"info","data":{"uid":"817579039244","width":960,"height":480,"diplay_on":true,"brightness":95,"i_blocks":4096,"i_block_size":2048,"i_block_free":63944,"i_path":"","model":"TXW818-ST7701S-5.5inch-hor-clb","version":"4.6","shape":"0BB1","region":"colinbao55_v2","angle":0}}
```

seguido do checksum LE16 `7c 54` (= 0x547C, confere com sum16 de todos os bytes anteriores do pacote).

Observações:
- A chave está grafada `"diplay_on"` no firmware (sic).
- `brightness` reflete o valor persistido no dispositivo (95), não o slider da UI (50 nas capturas 6–8).
- Não há no JSON temperaturas, RPM, bomba ou qualquer telemetria do cooler:
  somente identidade/visualização/armazenamento interno.

## Histórico dos testes ativos (autorizados)

1. **Missão 2, Etapa 2:** `55 aa 07 00 06 0c 01` isolado a 2 Mbps/DTR, timeout 2 s → 0 bytes.
2. **Teste de implementação (após as capturas):** sequência com sync (`ff d9 ff d9`, `00000000`),
   esperas de 50/200 ms e, numa segunda tentativa, 600 ms após `SetCommState`
   (espelhando os ~513 ms observados no app oficial) → GET_INFO sem resposta (0 bytes em 3 s)
   nas **duas** tentativas; nenhuma imagem foi enviada (aborto no GET_INFO).

Conclusão: o comando está confirmado no tráfego oficial. A reprodução mínima
via Win32 com um único `SetCommState` (DTR via DCB) **não** elicita resposta,
mas a sequência completa estilo node-serialport **sim** (tentativa 3, autorizada):

```
CreateFileW
GetCommState
SetCommState(baud=2M, 8N1, fDtrControl=0/DTR off, fRtsControl=0)
GetCommState
EscapeCommFunction(SETDTR=5)
SetCommState(fDtrControl=2/DTR on)
GetCommState
SetCommTimeouts + PurgeComm(0x000C)
sleep ~550ms
sync ffd9ffd9 ; sync 00000000 ; sleep 200ms
GET_INFO -> resposta 285B (JSON identico ao capturado)
```

Na mesma sessão: `0x26`→ACK OK, LIVE→ACK OK, JPEG de teste enviado e
**exibido corretamente no LCD** (quadro azul 960×480 confirmado visualmente
pelo usuário, inclusive numa segunda execução com 5 s de exibição).
O ACK do `0x03` não foi recebido nas tentativas ativas sem EOI (nas capturas
oficiais ele chegou, inclusive fragmentado 6+2 B); no teste final do cliente
completo, **precedendo o `0x03` do flush EOI `ffd9ffd9`** (como no `jl_lcd.h`),
o ACK chegou normalmente. Conclusão: o firmware precisa do EOI para voltar ao
modo comando durante um stream de JPEG.
