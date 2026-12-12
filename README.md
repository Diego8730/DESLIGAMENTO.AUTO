# Desligamento Automático por Tempo sem Uso

Automação em Python para Windows que desliga o computador quando ele fica muito tempo sem uso — sem cortar um filme, um vídeo ou uma chamada no meio.

> Projeto de portfólio. Código comentado linha por linha, em português, para quem está começando em Python.

## O que ele faz

- Monitora o tempo sem mexer no **mouse ou no teclado**.
- Desliga o PC após **30 minutos sem uso** (padrão, configurável).
- **Não desliga** se detectar que você está assistindo algo em **tela cheia**:
  - Players de vídeo: VLC, MPV, PotPlayer, MPC, Windows Media Player
  - Navegador em tela cheia com YouTube, Netflix, Prime Video, Disney+, HBO ou Twitch no título
  - Chamada em tela cheia: Teams, Zoom, Discord, WhatsApp, Telegram
- Antes de desligar, mostra uma **notificação com contagem de 5 minutos** e 3 botões:
  - **Adiar 30 min** — ganha mais 30 minutos
  - **Não desligar hoje** — encerra o programa
  - **Desligar agora** — desliga na hora
- Se ninguém responder à notificação em 5 minutos, o desligamento acontece.
- Grava tudo em `desligamento.log`, na mesma pasta do script.

## Requisitos

- Windows 10 ou 11
- Python 3.10 ou superior
- Nenhuma biblioteca externa — usa só a biblioteca padrão do Python (`ctypes`, `tkinter`, `argparse`, `subprocess`)

## Como usar

1. Baixe ou clone este repositório.
2. Abra o terminal na pasta do projeto.
3. Rode:

```bash
python desligamento_automatico.py
```

Para mudar o tempo sem uso, use `--ocioso-minutos`. Exemplo, 60 minutos:

```bash
python desligamento_automatico.py --ocioso-minutos 60
```

Para ver todas as opções:

```bash
python desligamento_automatico.py --help
```

### Opções

| Opção | Padrão | Descrição |
| --- | --- | --- |
| `--ocioso-minutos` | `30` | Minutos sem uso antes de mostrar a notificação |
| `--intervalo` | `60` | Intervalo entre verificações, em segundos |
| `--teste` | — | Modo teste: simula tudo sem desligar o PC |

## Como testar sem desligar o PC

```bash
python desligamento_automatico.py --ocioso-minutos 1 --teste
```

Com 1 minuto, ele atinge o limite rápido, e com `--teste` ele só mostra no terminal o que faria, sem desligar nada.

Para testar a janela de verdade, sem risco, rode com 1 minuto e fique perto do PC:

```bash
python desligamento_automatico.py --ocioso-minutos 1
```

Não mexa no mouse por 1 minuto. A notificação vai aparecer — clique em **Adiar 30 min** para ver se funciona.

## Iniciar junto com o Windows

Recomendado: **Agendador de Tarefas**.

1. Descubra o caminho do `pythonw.exe`:
   ```cmd
   where pythonw
   ```
2. Aperte `Win + R`, digite `taskschd.msc` e pressione Enter.
3. Clique em **Criar Tarefa** e dê o nome `Desligamento Automatico`.
4. Marque **Executar com privilégios mais altos**.
5. Na aba **Disparadores**, crie um gatilho **Ao fazer logon**.
6. Na aba **Ações**, crie uma ação **Iniciar um programa**:
   - **Programa/script:** o caminho do `pythonw.exe`
   - **Adicionar argumentos:** `"C:\caminho\para\desligamento_automatico.py" --ocioso-minutos 30`
   - **Iniciar em:** a pasta do script
7. Na aba **Configurações**, desmarque **Parar a tarefa se ela for executada por mais de 3 dias**.
8. Clique em OK.

Use o `pythonw.exe` (e não o `python.exe`) para ele rodar escondido, sem janela de terminal.

Para testar a tarefa, clique com o botão direito nela e escolha **Executar**, depois confira se o `desligamento.log` foi atualizado.

Para remover, exclua a tarefa no Agendador de Tarefas.

## Cancelar um desligamento agendado

No Prompt de Comando:

```cmd
shutdown /a
```

## Como funciona

- **Tempo sem uso:** `GetLastInputInfo` (Windows) informa quando foi a última tecla ou clique. O script compara esse momento com o tempo atual.
- **Detecção de vídeo:** `GetForegroundWindow` + `GetWindowRect` verificam se a janela da frente ocupa a tela toda. `QueryFullProcessImageNameW` descobre qual programa é, e o título da janela ajuda a identificar YouTube, Netflix e outros.
- **Notificação:** janela `tkinter`, sempre por cima das outras, com contagem regressiva e botões de ação.
- **Desligamento:** comando do Windows `shutdown /s /t <segundos>`, cancelável com `shutdown /a`.

## Limitações

- Funciona só no **Windows**. No Linux/macOS, o script avisa e só roda em modo `--teste`.
- A detecção de vídeo é uma **heurística**, não uma certeza: ela depende de tela cheia. Um vídeo numa janela pequena, sem ser tela cheia, não será detectado — nesse caso, a notificação é a proteção.
- Assistir a um filme conta como “sem uso” se você não mexer no mouse/teclado. Se for usar assim, aumente o limite para 60 ou 90 minutos.

## Estrutura do projeto

```
desligamento-automatico/
├── desligamento_automatico.py   # Script principal, comentado linha por linha
├── README.md                    # Este arquivo
└── desligamento.log             # Criado automaticamente ao rodar o script
```

## Licença

MIT — use, modifique e compartilhe livremente.
