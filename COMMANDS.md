# Commands — catálogo

Envelope: `55 AA | LEN LE16 | CMD | payload | CHK LE16(sum16)`.

| CMD | Nome prov. | Req. (OUT) | Resp. (IN) | Confiança | Evidência |
|-----|------------|------------|------------|-----------|-----------|
| 0x06 | GET_INFO | `55aa0700060c01` (7 B) | 285 B JSON (cmd 06) | **CONFIRMADO** | caps. 5 e 8 (inicialização) |
| 0x11 | LIVE | `55aa0700111701` (7 B) | `55aa080011001801` (8 B, payload 00) | **CONFIRMADO** | todas as capturas (33–56× por janela) |
| 0x15 | setMotionTimeout `[mode, secs]` | `55aa09001500032001` (9 B, payload `00 03`) | ACK `55aa080015001c01` quando e o primeiro 0x15 da sessao (com flush EOI antes, `00 03` respondeu); o 0x15 imediatamente seguinte pode ficar sem resposta, independente do payload (ACKs enfileirados) | bytes CONFIRMADO; semantica PROVAVEL (doc. externa) | caps. 5 e 8; testes ativos |
| 0x26 | setRealTimePlayTimeout `[secs]` | `55aa0800260a3701` (8 B, payload `0a`=10) | `55aa080026002d01` (ACK) | bytes CONFIRMADO; semântica PROVÁVEL (doc. externa) | caps. 5 e 8, ~3 s após o 0x15 |
| 0x03 | setLight `[brightness 0..100]` | `55aa0800035f6901` (8 B, payload `5f`=95) | ACK `55aa08000300 0a01` (pode vir 6+2 B). Nas tentativas ativas sem EOI: ausente; **com flush EOI `ffd9ffd9` antes (estilo jl_lcd.h, teste final): ACK recebido OK** | bytes/semântica CONFIRMADO (doc. externa + payload); **0x03 00 apaga a tela** e o valor persiste no fw (teste ativo final) | caps. 5 e 8, logo após o 0x26 |
| 0x01 | restart | `55aa0700010701` (7 B, sem payload) | nenhuma observada | INFERIDO (ref. externa); teste ativo: sem ACK e sem reenumeracao observavel, estado identico depois | teste final 2026-12-19 |
| 0x21 | close/standby | `55aa0700212701` (7 B) | ACK `55aa080021002801` (pode chegar atrasado na fila) | INFERIDO (ref. externa); ACK CONFIRMADO em teste ativo; **desliga a tela e derruba o link CDC** (recuperar reabrindo a porta) | teste final 2026-12-19 |
| 0x14 | setMotionBeforeOffScreen `[mode, secs]` | `55aa09001400001c01` (9 B, payload `00 00`) | nenhuma observada | bytes CONFIRMADO; semântica PROVÁVEL (doc. externa) | cap. 3, ao fechar o app |

## Opcodes da família (doc. externa InfoPanel/JL-PROTOCOL — não observados aqui)

Fonte: `JL-PROTOCOL.md` (github.com/emaspa/infopanel-1, branch `all-changes`),
reverse-engineered do mesmo `Jungle Leopard Display.exe` v1.0.52. Útil como
referência cruzada; **nenhum destes foi enviado nem capturado** nesta investigação:

| CMD | Ação | Payload | Nota |
|-----|------|---------|------|
| 0x01 | restart | — | reboot suave do MCU do painel |
| 0x0C | OTA begin | `[F2 FF, size LE32, 0,0,0,0]` (10 B) | seguido da escrita crua do `.bin` |
| 0x20 | setRegion | string UTF-8 | seleciona preset de firmware |
| 0x21 | close | — | shutdown gracioso (fw ≥ 3.1); o app oficial usou `0x14` no fechamento capturado |
| 0x23 | setSerialNum | string UTF-8 | seguido de restart `0x01` |
| 0x25 | setMotor | `[0\|1]` | liga/desliga bomba **somente** para region `sulcs` (a nossa é `colinbao55_v2`) |

Respostas de erro (payload de status 1 byte, doc. externa): `01`=falha,
`02`=OOM, `03`=storage cheio, `04`=SD cheio, `05`=arquivo não encontrado,
`06`=falha ao abrir, `07`=falha ao escrever. Nossos ACKs trouxeram `00`
(presumível sucesso, não listado na tabela externa).

Divergência menor na doc. externa: o exemplo de keep-alive traz checksum
`11 01` (diz sum=`0x111`), mas o valor correto — e o capturado — é `17 01`
(sum=0x0117). Prevalece a captura.

## Confirmações cruzadas por implementações independentes (2026-12-19)

Três projetos de terceiros, analisados localmente, corroboram este catálogo:

| Fonte | Confirma | Acrescenta |
|-------|----------|------------|
| `serial-lcd-panel-client` (TS, PROTOCOL.md) | framing, checksum, GET_INFO JSON `{cmd,data}`, LIVE+JPEG `[u32][JPEG][u16]`, clear `ffd9ffd9`+`00000000`, erro `01`–`07`, PID 7792 | ACK do `0x11` no fw 4.6 = `55aa080011001801` (igual ao nosso); `0x21` gated em fw ≥ 3.1; `0x26` gated em fw ≥ 4.1; OTA `0x0C` = `F2 FF` + size LE32 + 4 zeros; `0x03` **sem efeito visível** no backlight (brilho é dimming de software do frame!) |
| `hongtai-panel-main` (py, protocol.py) | tudo acima | keepalive `0x11` a cada ~1,5 s (sem ele o firmware sai do modo live); fw ≤ 2.8 aceita JPEG **cru**; upload em chunks de 20 KiB; budget por modelo (o nosso: **80 KB**, ~30 fps); SPI-class aceita RGB565 |
| `JL-LCD-AIO` (C, jl_lcd.h) | tudo acima | keepalive `0x11` a cada ~1 s; sequência de brilho: EOI `ffd9ffd9` → 30 ms → `0x03` → 50 ms → se >0 re-armar `0x11`, se 0 → `0x21` close `55aa0700212701`; `jl_show(false)` envia EOI `ffd9` (2 B); chunks de 20480 B; buffer máx. 256 KB |

Implicação: o brilho do slider no app oficial provavelmente **também** é
dimming no host (o `0x03` seta o valor persistido, mas o backlight físico
pode não mudar) — coerente com "nenhum comando serial novo" nas capturas 6/7.

## Pacotes sem envelope

| Pacote | Direção | Quando | Confiança |
|--------|---------|--------|-----------|
| `ff d9 ff d9` (4 B) | OUT | abertura (antes do GET_INFO); fechamento (antes do 0x14) | bytes CONFIRMADO; função DESCONHECIDA |
| `00 00 00 00` (4 B) | OUT | abertura, após o item acima | bytes CONFIRMADO; função DESCONHECIDA |
| `[SIZE LE32][JPEG][CHK LE16]` | OUT | após LIVE; repetido a ~30 FPS | **CONFIRMADO** (checksum validado por script) |

## Negativos observados (importante)

- Nenhum outro comando pequeno apareceu nas capturas 1–3 (streaming ocioso),
  6–7 (brilho 95→50→0→50), 9 (Rotate Left) e 10 (categoria Water Cool).
- Slider de brilho, rotação e temas: efeito host-side no JPEG; sem pacote serial novo.
- Não há comandos de bomba/ventoinha/RGB neste controlador nas interações testadas.

## Sequência típica de inicialização (resumo)

```
CDC: GET/SET LINE CODING (2M 8N1), SET CONTROL LINE STATE (DTR=1)
OUT ffd9ffd9 ; OUT 00000000
OUT 55aa0700060c01                -> IN 55aa1d01 06 {json} chk
OUT 55aa09001500032001            (0x15, payload 00 03)
... primeiras imagens JPEG ...
OUT 55aa0800260a3701 (0x26, 0x0a) -> ACK 55aa080026002d01
OUT 55aa0800035f6901 (0x03, 95)   -> ACK 55aa08000300 0a01
loop: OUT 55aa0700111701 -> IN ACK ; OUT [imagem JPEG]
fechamento: OUT ffd9ffd9 ; OUT 55aa09001400001c01 ; (porta fecha; dispositivo reenumera)
```
