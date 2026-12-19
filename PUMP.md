# Pump — controle/monitoramento da bomba

## Estado: DESCONHECIDO neste controlador (sem evidência)

Evidências negativas (capturas passivas):
- O dispositivo `VID_33C3/PID_7792` expõe **apenas** CDC (EP81/EP01/EP82).
- Todos os pacotes capturados do dispositivo são: LIVE/ACK, JPEGs,
  GET_INFO (JSON de identidade) e os comandos curtos `0x15`, `0x26`, `0x03`, `0x14`.
- Clicar na categoria “Water Cool” na tela Screen display (captura 10)
  **não** gerou nenhum pacote serial novo.
- O usuário confirma que o software oficial só controla o LCD
  (temas/fotos/vídeos/GIFs) e monitora temperaturas do PC para exibição.

Nuance da doc. externa (InfoPanel): o opcode `0x25` (*setMotor*, payload
`[0|1]`) alterna o motor da bomba **somente** para dispositivos com
region `sulcs`. A nossa região (`colinbao55_v2`) é outra; nenhum `0x25`
foi observado nem se espera que seja aplicável. Ou seja, mesmo na família
ampla, o controle de bomba por este protocolo é específico de certos SKUs.

Hipótese de trabalho (não comprovada): bomba/ventoinhas/RGB são controlados
por cabeçalhos da placa-mãe/BIOS ou por outro controlador, fora deste USB.

Próximos passos para fechar o item:
- Inventariar outros dispositivos USB/headers da máquina (placa-mãe, hub interno).
- Se existir app separado para bomba/ventoinhas, repetir o mesmo método
  (análise estática + captura passiva) nesse outro alvo.
