# Unknown — lacunas e próximos passos

## Desconhecido (sem evidência suficiente)

1. **Semântica do cmd `0x15`** (payload `00 03`, sem ACK): iniciar exibição?
   Palavras/bytes alternativos? Só aparece na inicialização.
2. **Semântica do cmd `0x26`** (payload `0a`, com ACK): valor 10 = ? (timeout,
   volume, modo, qualidade?). Aparece ~3 s após o `0x15` na inicialização.
3. **Semântica exata do cmd `0x03`** (payload `5f`): hipótese forte de
   *set brightness*, mas o slider ao vivo não emite o comando (capturas 6/7)
   e o valor persistido se mantém 95. Falta um teste ativo controlado
   (autorização separada) para cravar a semântica.
4. **Semântica do cmd `0x14`** (payload `00 00`): provável stop/standby ao fechar;
   sem ACK observado.
5. **Função dos syncs** `ff d9 ff d9` e `00 00 00 00` na abertura/fechamento.
6. **PID 0x7788**: nenhum exemplar nesta máquina; whitelists completas do app
   oficial não extraídas do bytecode `.jsc`.
7. **Firmware/IAP**: subsistema existe no app (estático), mas bootloader,
   formato de imagem e valores binários não foram recuperados.
8. **Bomba/ventoinhas/RGB**: nenhum comando no controlador `0x7792`;
   se existirem controles, estão em outro dispositivo/cabeçalho da placa-mãe.

## Decisão de escopo (2026-12-19)

Por decisão do usuário: **bomba e ventoinhas estão fora do escopo**.
O trabalho cobre apenas o envio de dados USB/LCD deste controlador
(frames, imagens, comandos curtos e handshake). `PUMP.md`/`FAN_CONTROL.md`
permanecem como registro de evidência negativa, sem investigação adicional.

Implementação de referência entregue: `jungle_lcd_client.py` (mesma pasta),
com abertura estilo node-serialport, GET_INFO/parse, `0x15`/`0x26`,
sequência de brilho `0x03` no estilo `jl_lcd.h` (flush EOI → `0x03` → rearm
`0x11` ou close `0x21` com brilho 0), loop LIVE+JPEG com **keepalive `0x11`
a cada ~1 s**, encerramento `0x14` e **conversão automática de imagem**
(qualquer formato → 960×480 JPEG com letterbox e qualidade decrescente até
caber nos 80 KB, via System.Drawing; JPEG 960×480 ≤ 80 KB passa intacto).
A conversão foi validada no hardware em 2026-12-19 (PNG 1280×720 exibido
corretamente no LCD, confirmado visualmente pelo usuário).

## Dados novos (testes ativos de opcode)

- **0x15 (revisado em 2026-12-19):** o silêncio **não depende do payload**.
  Com flush EOI antes, `00 03` respondeu ACK `55aa080015001c01` e o `01 05`
  seguinte ficou mudo; sem EOI, foi o inverso. É comportamento de
  estado/timing (o 0x15 imediatamente seguinte a outro tende a não responder).
- **ACKs enfileiram:** o ACK do `0x21` (`55aa080021002801`) chegou atrasado,
  sendo lido quando se esperava o do `0x03 00`; depois o ACK do `0x11` foi
  lido no lugar do `0x03 95`. Por isso o cliente passou a descartar a entrada
  pendente (`PurgeComm PURGE_RXCLEAR`) antes de cada comando com ACK.
- **0x21 close:** ACKa; após close o `0x11` rearma e o painel volta a exibir
  (recuperação CONFIRMADA).
- **30 fps validado:** 300 frames em 10,0 s (30,0 fps efetivos) com keepalive.
- Esses dados foram obtidos em `final_tests.py` (sequência de handshake
  completa antes dos testes).

## Tema e rotação são host-side (confirmado)

- Mudança de tema e rotação da imagem são aplicadas pelo app oficial no host,
  não por comandos USB distintos. A doc. externa JL-PROTOCOL.md não lista opcodes
  para essas funções. O cliente `jungle_lcd_client.py` envia o JPEG já preparado
  pelo usuário; rotação e tema são decididos pela escolha do arquivo JPEG.
- Quando o app oficial está aberto e o usuário interage (troca de tema,
  rotação), o handshake USB (sync+GET_INFO+0x15/0x26/0x03+LIVE+JPEG) continua
  funcional. Não é necessário replicar esses efeitos no nível do protocolo.

## Brilho (resolvido por teste ativo)

- `0x03 00` **apaga** a tela no nosso fw 4.6 (confirmado visualmente) e o valor
  **persiste** no firmware (GET_INFO reporta o último valor).
- Restauração: `0x03 <n>` + `0x11` + frames contínuos, com a porta aberta.
- `0x21` close desliga a tela e **derruba o link CDC** (WriteFile falha até
  reabrir a porta). A tela também fica desligada quando nenhum processo
  mantém a porta aberta.
- A doc. externa ("0x03 sem efeito visível") não se aplica ao nosso exemplar.

## O que falta para “terminar”

1. ~~Teste controlado da implementação independente~~ **FEITO (2026-12-19)**:
   cliente `jungle_lcd_client.py` executado com sucesso na COM3 completa
   (handshake → GET_INFO → `0x15` → `0x26` → `0x03` com EOI → 10 frames com
   keepalive → `0x14`); JPEG exibido corretamente no LCD.
2. ~~Descompilação do bytecode `.jsc`~~ **TENTADO (2026-12-19), com limites**:
   os `.jsc` são bytecode V8 ofuscado (nomes `_0x…`). A varredura de strings
   recuperou nomes semânticos úteis: `pidWhiteList`/`vidWhiteList`
   (`routes\theme.jsc`), `WCH_IAP_VID`/`WCH_IAP_PID` (`device_hid.jsc`),
   `keepAlive` (`constant\appConstant.jsc`), `brightnessLevels`/`VIDEO_FPS`
   (`device_version\base.jsc`), `setMotionBeforeOffScreen`/`closeAndSendShutdown`
   (`themeTool.jsc`), `liveRequests` (`routes\theme.jsc`), manifesto de tema
   com `"pids": ["7788","7814"]`. Valores numéricos das whitelists **não**
   foram recuperáveis de forma confiável (o arquivo embute hashes SHA-256 em
   hex, que geram falsos positivos para qualquer sequência de 4 dígitos hex).
   Um disassembler V8 seria necessário; a questão de PIDs já está coberta pela
   documentação externa (7788 referência, 7791–7810 OEM).
3. ~~Arquivar as capturas `.pcap`~~ **FEITO (2026-12-19)**: copiadas para
   `captures\` nesta pasta (~1,42 GB, 27 arquivos, verificação por tamanho
   0 divergências), junto com os scripts de análise em `captures\scripts\`.
4. (Só se surgir hardware) Se aparecer um exemplar `0x7788`, repetir
   identificação + captura curta.

## Critério de conclusão sugerido

Protocolo considerado fechado quando:
- [x] framing, checksum, LIVE/JPEG e GET_INFO provados por captura;
- [x] sequência de inicialização provada;
- [x] implementação independente executou a sequência completa com leitura
      de ACKs (GET_INFO/0x26/LIVE/0x03 OK; o ACK do `0x03` só chegou quando
      precedido do flush EOI `ffd9ffd9`) e JPEG exibido corretamente
      (validação visual pelo usuário, 2 execuções);
- [x] semântica de `0x15`/`0x26`/`0x14` documentada como opaca, com payloads
      literais reproduzidos byte a byte a partir das capturas.
