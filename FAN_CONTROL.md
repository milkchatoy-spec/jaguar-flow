# Fan Control — ventoinhas

## Estado: DESCONHECIDO neste controlador (sem evidência)

Evidências negativas (capturas passivas 1–10):
- Nenhum comando serial de ventoinha/PWM/RPM foi observado em nenhuma janela.
- A categoria “Fan Cool” da tela Screen display é filtro de tema do LCD,
  não controle de ventoinhas (clique sem geração de pacotes novos, captura 10).
- O GET_INFO do dispositivo não contém RPM, PWM ou qualquer telemetria de cooler.

Nota de análise estática (não confundir com este hardware):
os arquivos `fanCurve.jsc`/`fanPresets.jsc`/`device_light.jsc` do app contêm
conceitos de curva/preset/duty cycle, mas as capturas mostram que, para o
PID `0x7792`, nada disso é emitido pela serial CDC observada.
Esses módulos provavelmente servem a outros produtos/dispositivos da linha.

Próximo passo para fechar o item: identificar se há outro dispositivo USB
(controlador de ventoinhas) no sistema e repetir a metodologia nele.
