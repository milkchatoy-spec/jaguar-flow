# LCD Protocol

## LIVE (0x11)

Antes das imagens, o host envia (EP01 OUT):

```
55 aa 07 00 11 17 01
```

O dispositivo responde (EP82 IN, ~2–10 ms depois):

```
55 aa 08 00 11 00 18 01
```

LEN=8, CMD=0x11, payload=`00` (presumivelmente status OK), CHK=0x0118 ✓.
CONFIRMADO em dezenas de pares por captura. O LIVE é reenviado periodicamente
(~1,5 s, às vezes 3,0/4,5 s) durante o streaming; entre um LIVE e outro,
o host pode enviar muitas imagens (~30 FPS nas capturas).

## Transferência de imagem (sem envelope)

```
[SIZE: LE32][JPEG: SIZE bytes][CHK: LE16]
CHK = sum(SIZE bytes + JPEG) & 0xFFFF
```

- Verificado por script em todas as imagens amostradas (ex.: SIZE=58535,
  JPEG `FF D8 ... FF D9`, CHK=0xDD2B confere).
- O tamanho no wire é SIZE+6 (ex.: 58541 = 40960 + 17581).
- A fragmentação em URBs (p.ex. 40960 + resto) é do stack USB do host,
  não do protocolo: o dispositivo recebe o fluxo contínuo no EP01.
- Resolução nativa: 960×480. Formatos de entrada aceitos pelo app oficial
  (fotos/vídeos/GIFs/temas) são convertidos host-side para JPEG antes do envio.

## Comportamentos host-side (sem pacote serial)

Observado em capturas dedicadas (com app oficial fechado):
- **Brilho (slider):** nenhum `0x03` chegou nas janelas das capturas 6/7
  (interações 50→0→50 relatadas pelo usuário; pode ter havido desencontro
  de timing). A doc. externa (InfoPanel) indica que o driver deles envia o
  `0x03` ao mover o slider e no connect; no app oficial, o `0x03` foi
  capturado **somente na inicialização**, com o valor persistido (95).

### Brilho: teste ativo final (2026-12-19, app fechado)

- `0x03 00` (com EOI antes) → **a tela apagou** (CONFIRMADO visualmente).
  Contraria a doc. externa ("sem efeito visível") para o nosso firmware 4.6:
  o brilho 0 desliga a tela. O valor **persiste** no firmware (GET_INFO
  reportou `brightness: 0` após reabrir).
- `0x21` close → tela desligada e o **link CDC caiu** (WriteFile falhou até
  reabrir a porta). Sem o app/porta aberto, a tela fica desligada.
- Recuperação: reabrir a porta + `0x03 95` + `0x11` + frames → imagem volta
  (CONFIRMADO visualmente, mantida durante 20 s de porta aberta).
- ACKs enfileiram: o cliente descarta a entrada pendente antes de cada
  comando com ACK (`PurgeComm`), o que corrigiu ACKs defasados.

- **Rotação (Rotate Left/Right):** nenhum comando USB; o app oficial roda o
  JPEG no host. O cliente `jungle_lcd_client.py` envia o JPEG já orientado.
- **Troca de tema:** nenhum comando USB; o app oficial troca o JPEG temático no
  host. O cliente transmite o JPEG fornecido pelo usuário.

**Estado com app aberto:** quando o app oficial está rodando e o usuário muda
tema/rotacao, esses são efeitos aplicados pelo próprio app no host/lcd, não
comandos que o nosso cliente precise replicar. O handshake (sync+GET_INFO)
e o envio de LIVE+JPEG continuam válidos independentemente do estado do app.

## Limites práticos observados

| Item | Observado |
|------|-----------|
| Tamanho típico do JPEG | ~58,5 KB (58535 B na imagem repetida da cap. 1); cap. 2 variou ~17,4 KB de cauda em fluxos animados |
| Budget por modelo | **80 KB** para o nosso (960×480, fw > 2.8) segundo `hongtai-panel-main`; o `jl_lcd.h` usa 80 KB default e 256 KB máximo |
| Taxa de imagens | até ~30 FPS (mesma imagem reenviada); as referências usam 30–60 fps por modelo |
| ACK por imagem | **não** há ACK por JPEG; só o ACK do LIVE |
| Fila de ACKs | ACKs podem chegar defasados (o do `0x21` foi lido quando se esperava o do `0x03`); o cliente descarta a entrada pendente antes de cada comando com ACK |
| Taxa máxima validada | 30,0 fps efetivos (300 frames em 10,0 s) no teste final de 2026-12-19 |
| Keepalive | obrigatório: `0x11` a cada ~1–1,5 s, senão o firmware sai do modo live |
| Chunks de escrita | 20 KiB (20480 B) por `WriteFile`, com backpressure entre chunks |

## Streaming ao vivo vs. armazenamento (fonte externa corroborada)

- Temas/vídeos/GIFs no app oficial são **stream LIVE de JPEG**, não playback no
  dispositivo: o Electron renderiza o vídeo numa janela oculta e envia frames.
  Nosso cliente faz o mesmo ao repetir o JPEG no loop com keepalive.
- Não há armazenamento de mídia no dispositivo nesta geração: parar o host
  para a animação. (O único uso confirmado da escrita em chunks é o OTA `0x0C`.)
- fw ≤ 2.8 aceitaria JPEG cru sem envelope `[u32][JPEG][u16]` (não testado aqui;
  o nosso é 4.6).

## Inicialização / encerramento do LCD

- Abertura: sequência CDC + sync (`ffd9ffd9`, `00000000`) + GET_INFO + `0x15`
  (payload `00 03`, sem ACK) + primeiros JPEGs + `0x26`/`0x03` com ACK.
- Fechamento: `ffd9ffd9` + `0x14` (payload `00 00`, sem ACK), fechamento da porta;
  o dispositivo reenumera no barramento USB segundos depois.
