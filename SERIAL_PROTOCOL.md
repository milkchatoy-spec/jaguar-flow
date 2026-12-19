# Serial Protocol — enquadramento CDC

## Abertura da porta (sequência CDC observada na inicialização, captura 5)

1. `GET LINE CODING` ×4 (pedido/resposta de 8/7 bytes em EP0).
2. `SET LINE CODING` (setup `21 20 00 00 00 00 07 00`) com coding de 7 bytes:
   `80 84 1e 00 00 00 08`
   - baud LE32 = 0x001E8480 = **2.000.000**
   - stop bits = 0x00 (1 stop bit), parity = 0x00 (none), data bits = 0x08
3. `SET CONTROL LINE STATE` (setup `21 22 01 00 00 00 00 00`) → **DTR ligado**, RTS desligado.
4. `SET LINE CODING` novamente + `GET LINE CODING`.

CONFIRMADO por frames 17112–17147 da captura de inicialização.

Achado prático (teste ativo autorizado): um único `SetCommState` com DTR via DCB
**não** basta — o firmware não responde ao GET_INFO. É necessário replicar a
abertura estilo node-serialport, incluindo `EscapeCommFunction(SETDTR)` entre
o primeiro `SetCommState` (DTR off) e o segundo (DTR on), com ~0,5 s antes do sync.
Sequência validada em `GET_INFO.md`.

## Envelope de comando

```
55 AA | LEN_L LEN_H | CMD | PAYLOAD... | CHK_L CHK_H
```

- `LEN` = tamanho total do pacote em bytes, **little-endian**, incluindo cabeçalho e checksum.
- `CMD` = 1 byte.
- `CHK` = `(soma de todos os bytes antes do CHK) & 0xFFFF`, little-endian. CONFIRMADO em todos
  os pacotes capturados (comandos e respostas), inclusive no JSON do GET_INFO.

Exemplos validados:
- LIVE: `55 aa 07 00 11 17 01` → soma(prefixo)=0x55+0xAA+0x07+0x00+0x11=0x0117 → `17 01` ✓
- ACK LIVE: `55 aa 08 00 11 00 18 01` → soma=0x0118 ✓
- GET_INFO resposta: `55 aa 1d 01 06 {JSON} 7c 54` → soma(confere)=0x547C ✓

## Pacotes fora do envelope (bulk OUT)

| Bytes | Quando | Confiança/semântica |
|-------|--------|---------------------|
| `ff d9 ff d9` (4 B) | após abrir a serial; também ao fechar (antes do 0x14) | CONFIRMADO os bytes; significado DESCONHECIDO (sync/flush?) |
| `00 00 00 00` (4 B) | logo após o item acima, na abertura | CONFIRMADO os bytes; significado DESCONHECIDO |

## Respostas (bulk IN, EP82)

- ACKs de comando têm o mesmo envelope, `LEN=8`, mesmo CMD, 1 byte de payload (`0x00` = OK presumível).
- A resposta do `0x03` chegou fragmentada em 6+2 bytes numa captura (bulk IN pode fatiar).
- A resposta do GET_INFO (`0x06`) é um pacote único de 285 bytes com JSON ASCII (ver GET_INFO.md).
- Comandos `0x15` e `0x14` não tiveram ACK identificado nas capturas.

## Transferências de imagem

Ver LCD_PROTOCOL.md. Resumo: `[SIZE LE32][JPEG][CHK LE16]`, sem envelope,
enviado em um ou mais URBs bulk OUT logo após um LIVE confirmado.
