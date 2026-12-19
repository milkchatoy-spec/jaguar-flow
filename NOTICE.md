# NOTICE — avisos legais e atribuições

Este projeto é uma investigação independente de interoperabilidade sobre um
dispositivo USB que você possui (ou está autorizado a analisar). Ele **não é
afiliado, endossado ou patrocinado** pela Jungle Leopard, Hongtai, TaiXin
Semiconductor ou qualquer outra fabricante.

## O que este repositório contém

- Documentação técnica escrita de forma independente, descrevendo **fatos
  funcionais** do protocolo de comunicação (enquadramento de bytes, códigos de
  comando, checksums, comportamento observado).
- Um cliente Python (`jungle_lcd_client.py`) escrito do zero (`clean-room`)
  para interoperar com o hardware, sem reutilizar código da fabricante.
- Capturas passivas de tráfego USB feitas localmente com USBPcap (ver ressalva
  sobre elas abaixo).

## O que este repositório NÃO contém

- Nenhum binário, executável, DLL, instalador ou firmware da fabricante.
- Nenhum código-fonte descompilado ou extraído do software oficial.
- Nenhum código, arte ou marca da fabricante.

## Direitos autorais

Fatos e interfaces de comunicação (layouts de bytes, opcodes, timing) são fatos
sobre como o hardware se comunica e não são expressão criativa protegida; é com
base nisso que projetos de interoperabilidade (drivers de impressora, acessórios
de video-game, dispositivos USB) operam. O código e a documentação deste
projeto são originais e licenciados sob MIT (ver `LICENSE`).

Nomes de produtos e marcas ("Jungle Leopard", "Hongtai", "TaiXin", "TXW818",
"ST7701S" etc.) pertencem aos seus respectivos donos e são usados aqui apenas
de forma nominativa/descritiva.

## Ressalva sobre as capturas (`captures/`)

Os arquivos `.pcap` são registros locais de análise da comunicação
dispositivo↔host. Eles contêm, entre o tráfego do protocolo, **frames JPEG de
temas renderizados pelo software oficial da fabricante** (conteúdo gráfico
criado pela fabricante). Por isso:

- **Não redistribua a pasta `captures/`** nem publique esses arquivos. Ela é um
  artefato local de análise e está excluída por padrão no `.gitignore`.
- Para publicar o projeto, distribua apenas a documentação (`.md`) e o
  cliente Python.
- Os `.log` de captura e o `frame17819_hex.txt` (resposta JSON do GET_INFO)
  também estão dentro de `captures/` e seguem a mesma regra.

## Uso pretendido

Use apenas em hardware que você possui ou tem autorização para analisar.
O projeto não contém nem incentiva qualquer forma de bypass de DRM, licença
ou autenticação, e não desativa defesas de segurança. A manutenção do
dispositivo com firmware/atualizações é de responsabilidade do seu dono.

## Atribuições (referências externas citadas na documentação)

Nenhum código desses projetos foi copiado; eles são citados como referência
cruzada de protocolo:

- `JL-PROTOCOL.md` — github.com/emaspa/infopanel-1 (driver InfoPanel)
- `hongtai-panel` (hongtai_panel/protocol.py) — cliente Python da família
- `JL-LCD-AIO` (jl_lcd.h) — github.com/yughias/JL-LCD-AIO, licença MIT
- `serial-lcd-panel-client` — cliente TypeScript/Electron multi-plataforma,
  licença MIT

## Marcadores de confiança na documentação

CONFIRMADO = observado/comprovado diretamente; INFERIDO = conclusão
sustentada por evidência indireta; DESCONHECIDO = não comprovado. A
documentação nunca trata hipótese como fato.

---

*Este NOTICE é um resumo informativo e não é aconselhamento jurídico.
Consulte um profissional para casos de publicação ou uso comercial.*
