# HyperX Ripple Studio

Aplicativo Windows em Python 3.13 e Tkinter para estudar e configurar
uma onda luminosa reativa no HyperX Alloy MKW100.

Abra **Abrir Ripple Studio.cmd**. O Python 3.13 com Tkinter precisa estar
instalado. Neste computador, a versão 3.13.17 já está instalada.

A janela tem controles de velocidade, brilho, dissipação, largura,
duração, sensibilidade, paleta e gerenciamento de perfis. A prévia reage
a cliques e aos eventos Raw Input do MKW100. O aplicativo não registra
o texto digitado. Os arquivos de perfil armazenam somente as configurações
dos efeitos em %LOCALAPPDATA%\HyperX Ripple Studio\profiles.json.

## Estado do hardware

O botão Aplicar cor estática grava a cor primária no perfil do teclado após confirmação. O efeito Ripple ainda está ligado à prévia. A janela identifica o
teclado, detecta a execução do NGENUITY e pode fazer uma consulta HID
quando o canal está livre. O suporte aos LEDs físicos em tempo real
depende da validação do protocolo descrito abaixo.

## Desenvolvimento

```powershell
py -3.13 -m unittest discover -s tests -v
py -3.13 app.py --teste-janela
py -3.13 app.py --diagnostico
py -3.13 tools/capture_analyzer.py ../PerKeyMode-Multiple_Colors.pcapng
```

- engine.py — layout baseado em scancodes Windows e composição de quadros
  RGB por distância, com sobreposição e dissipação. A geometria é uma
  aproximação visual e está separada da ordem física ainda desconhecida.
- windows.py — eventos Raw Input filtrados pelo VID/PID, supressão de
  repetição por dispositivo e diagnóstico HID em segundo plano.
- app.py — interface e integração da prévia, controles e perfis.
- profiles.py — persistência dos perfis em JSON.
- tools/capture_analyzer.py — análise local dos Feature Reports em USBPcap.

Leia [o protocolo e as evidências](docs/HARDWARE_PROTOCOL.md) e
[o andamento](TASKS.md).
