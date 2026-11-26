# HyperX Ripple Studio — andamento

- [x] Auditar a pasta de trabalho: REA sem alterações, prévia HTML, captura USB e teste PowerShell independentes.
- [x] Confirmar VID/PID e consultar o teclado físico pelo canal HID observado.
- [x] Decodificar a captura de cores por tecla e registrar os limites das evidências.
- [x] Verificar visualmente o envio sem confirmação de perfil: ciano e magenta enviados, sem mudança visível no teclado.
- [ ] Mapear a ordem dos LEDs físicos e validar um canal de atualização temporária.
- [ ] Medir a maior frequência estável e integrar a saída do motor aos LEDs.
- [ ] Validar o executável com o controlador físico antes de publicar como versão estável.

- [x] Implementar motor Ripple, layout aproximado, efeitos simultâneos, cores e dissipação.
- [x] Criar interface desktop com prévia interativa, controles e CRUD de perfis.
- [x] Implementar Raw Input filtrado pelo MKW100 com supressão de repetição; registro validado no teste de janela.
- [x] Implementar diagnóstico com detecção do conflito com NGENUITY; conflito reproduzido neste Windows.
- [x] Criar analisador USBPcap e testar a contagem/sequência dos relatórios na captura real.
- [ ] Observar entradas Raw Input geradas por pressionamentos físicos e validar mapeamento ABNT2/ANSI no teclado conectado.
- [ ] Implementar e validar saída física contínua quando houver um comando de atualização em tempo real comprovado.
- [x] Verificar os oito detectores HyperXKeyboardController do espelho OpenRGB master; nenhum referencia MKW100 ou 0x0B8F.
- [x] Executar 6 testes automatizados e abrir/fechar a janela com o registro Raw Input ativo no Windows.
- [ ] Testar captura e resposta visível com o NGENUITY e seu helper fechados. A sessão atual ainda tem NGenuity2Helper.
- [x] Validar a cor física estática com o NGENUITY fechado: gradiente original e ciano modificado confirmados visualmente.
- [x] Adicionar aplicação explícita de cor estática pela interface, com confirmação de alteração no perfil.
- [x] Registrar que a sequência parcial interrompeu a digitação; reconectar restaurou o teclado e mostrou o vermelho.
- [ ] Manter suspensos os envios experimentais até haver evidência de outro modo de atualização ao vivo.
