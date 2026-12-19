# RGB — iluminação

## Estado: DESCONHECIDO neste controlador (sem evidência)

Evidências negativas (capturas passivas 1–10):
- Nenhum comando de cor/efeito/brilho de LED foi observado na serial CDC.
- As telas do app oficial para este dispositivo tratam apenas do conteúdo
  do LCD (Screen display) e de widgets de monitoramento do PC.
- Funções `setLight`/`lampEffect*` existem no código JS analisado, mas
  pertencem aparentemente a outros dispositivos da fabricante (teclados/
  ventiladores addressable), não ao controlador `0x7792` capturado.

Conclusão prática: o RGB do conjunto (se houver) não é controlado por este
endpoint USB. Verificar headers ARGB da placa-mãe/software da placa-mãe
em missão separada, se necessário.
