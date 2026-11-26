# Evidências do MKW100

## Identificação no Windows

O dispositivo conectado se identifica como HyperX Alloy MKW100, USB VID 03F0,
PID 0B8F e bcdDevice 0x2102. A MI_00 anuncia relatórios HID de entrada de
9 bytes, saída de 2 bytes e Feature de 65 bytes no Windows. A MI_01 Col04
anuncia Feature de 128 bytes e seu propósito de iluminação não foi confirmado.
A MI_02 anuncia entrada de 16 bytes e nenhum Feature.

## Protocolo observado

O [anexo do OpenRGB](https://gitlab.com/CalcProgrammer1/OpenRGB/-/issues/2759)
PerKeyMode-Multiple_Colors.pcapng contém USBPcap, link type 249.
Para iluminação, a captura usa SET_REPORT Feature no endpoint de controle
com setup 21 09 00 03 00 00 40 00. O valor 0300 representa Feature, Report
ID 0. No Windows, HidD_SetFeature recebe um byte inicial zero seguido
pelos 64 bytes do dispositivo.

O comando de consulta 04 E0 volta como 04 E0 00 01 no teclado conectado.
A consulta também consta na captura. Esta é a única operação transmitida
pelo diagnóstico do aplicativo. O app adia a consulta quando o NGENUITY
ou seu helper está em execução.

A captura contém dois envios iguais. Em cada um, há cinco relatórios antes
da tabela, nove blocos de 16 entradas no formato 80 xx yy zz, um relatório
começando por 80 05 e terminando em AA 55, e um comando 04 02 seguido de
GET_REPORT. Os blocos ocorreram com cerca de 15–16 ms entre envios.
Esse tempo pertence à captura e não é um limite medido do firmware.

O [manual do MKW100](https://d1z8x2chb1ujcd.cloudfront.net/Manuals/Keyboards/MKW100/HyperX_Alloy_MKW100_User_Manual.pdf)
informa que mudanças do NGENUITY são gravadas no perfil interno. A função
exata de cada comando final ainda é uma hipótese. Em testes anteriores,
o Windows confirmou o envio dos nove blocos em ciano e magenta sem os
relatórios finais. A resposta visual não foi observada.

## Pendências

Confirmar cor/ordem dos canais e posições físicas, distinguir preenchimento
dos LEDs reais e comprovar um comando de atualização em RAM. Um Feature
aceito pelo Windows não prova que o firmware aplicou o quadro. A MI_01 Col04
não deve ser escrita sem evidência de sua finalidade. A busca nos anexos
adicionais do OpenRGB recebeu HTTP 429. O ticket de suporte está aberto.

A árvore master do [espelho do OpenRGB](https://github.com/CalcProgrammer1/OpenRGB/tree/master/Controllers/HyperXKeyboardController)
foi consultada e seus oito detectores HyperXKeyboardController foram
verificados. Nenhum referencia MKW100 ou 0x0B8F. Isso descreve o código
consultado, não todas as branches ou ferramentas de terceiros.

## Teste visual no teclado conectado

Com NGENUITY e o helper fechados, foram enviados nove blocos de cor ciano,
seguidos por nove blocos magenta dois segundos depois. Os envios HID
retornaram sucesso no Windows. A observação física do usuário confirmou
que os LEDs ficaram iguais. O teste omitiu os relatórios finais 80 ... AA 55
e 04 02. Isso descarta os blocos isolados como método de exibição imediato
no estado atual do teclado, mas não determina a função de cada comando final.

## Controle físico confirmado

Com NGENUITY fechado, a sequência completa aplicou o gradiente original
da captura. O envio ciano com AA55, mas sem 04 02 e sem a consulta inicial,
não alterou o gradiente. Enviar 04 02 isoladamente depois também não
mudou os LEDs. A sequência completa com a tabela modificada aplicou o
ciano, confirmado visualmente. A resposta final mudou de
00 04 02 00 01 08 49 01 para 00 04 02 00 01 1D FC 00.
A implementação estática reaproveita essa sequência e exige confirmação
antes de sobrepor o perfil. Entradas originalmente pretas ficam pretas
porque a correspondência entre a tabela e os LEDs não foi mapeada.

Foi testado vermelho com a sequência desde a inicialização 04 0A até
o bloco AA55, sem enviar 04 02. Uma leitura a 16 ms devolveu resposta
inesperada e o teste foi interrompido antes da tabela de cor. Na nova
tentativa, a leitura a 25 ms confirmou a inicialização e o Windows
aceitou os blocos de vermelho. Resultado visual pendente.

### Interrupção da digitação durante o teste

Depois do envio do vermelho sem 04 02, o usuário relatou que o teclado
parou de digitar. O Windows continuou enumerando as duas interfaces de
teclado com status OK. Uma tentativa de reinício pelo Windows foi negada
por falta de permissão. Após reconectar o USB, o usuário confirmou que a
digitação voltou e que os LEDs estavam vermelhos. O aparecimento do
vermelho após reconectar indica que a sequência parcial alterou o estado
retido do perfil. Ela não demonstrou atualização ao vivo e não deve ser
repetida para animação.
