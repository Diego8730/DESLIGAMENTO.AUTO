#!/usr/bin/env python3
# -*- coding: utf-8 -*-  # Diz ao Python que o arquivo usa acentos (UTF-8).
"""Desligamento automático por tempo sem uso (Windows)."""  # Descrição curta do programa, aparece na ajuda.
"""Não desliga se você estiver assistindo algo em tela cheia e avisa antes, com botões."""  # Segunda linha da descrição do programa.
"""Uso: python desligamento_automatico.py [--ocioso-minutos 30] [--teste]"""  # Exemplo de como rodar o programa no terminal.

import argparse  # Importa o módulo que lê argumentos do terminal, como --ocioso-minutos e --teste.
import ctypes  # Importa o módulo que permite chamar funções do Windows.
import datetime  # Importa o módulo de datas e horas, usado no log.
import os  # Importa funções do sistema operacional, como o caminho do arquivo.
import subprocess  # Importa o módulo que executa comandos do Windows, como o shutdown.
import sys  # Importa informações do próprio Python, como o sistema operacional.
import time  # Importa funções de tempo, como esperar (sleep) entre as verificações.

# --- Configurações: mude só aqui para mudar o comportamento ---  # Título da seção de configurações.
OCIOSO_MINUTOS_PADRAO = 30  # Tempo sem uso, em minutos, antes de desligar (padrão: 30 minutos).
ADIAR_MINUTOS = 30  # Quanto tempo o botão "Adiar" ganha: 30 minutos sem desligar.
INTERVALO_VERIFICACAO_SEGUNDOS = 60  # De quanto em quanto tempo verifica: 60 segundos = 1 minuto.
AVISO_SEGUNDOS = 300  # Tempo da notificação antes de desligar: 300 segundos = 5 minutos.
ARQUIVO_LOG = "desligamento.log"  # Nome do arquivo de log, criado na mesma pasta do script.
APPS_MIDIA = ["vlc.exe", "mpv.exe", "potplayer.exe", "mpc-hc.exe", "mpc-be.exe", "wmplayer.exe", "films.exe"]  # Programas de vídeo: se um deles estiver em tela cheia, é provável que você esteja assistindo.
APPS_NAVEGADOR = ["chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe"]  # Navegadores: em tela cheia, podem ser YouTube, Netflix ou outro vídeo.
APPS_CHAMADA = ["teams.exe", "zoom.exe", "discord.exe", "whatsapp.exe", "telegram.exe"]  # Apps de chamada: se estiverem em tela cheia, você pode estar numa reunião ou ligação.


class UltimaEntrada(ctypes.Structure):  # Cria uma estrutura igual à que o Windows espera para saber a última tecla/clique.
    """Estrutura do Windows (LASTINPUTINFO) com o momento da última entrada."""  # Explica o que essa estrutura representa.
    _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]  # Define os dois campos: tamanho da estrutura e o tempo da última entrada, em milissegundos.


class Retangulo(ctypes.Structure):  # Cria uma estrutura igual à que o Windows usa para o tamanho de uma janela.
    """Estrutura do Windows (RECT) com esquerda, topo, direita e baixo da janela."""  # Explica o que essa estrutura representa.
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long), ("right", ctypes.c_long), ("bottom", ctypes.c_long)]  # Define os quatro lados do retângulo da janela.


def obter_tempo_ocioso_segundos():  # Define a função que descobre há quanto tempo ninguém mexe no mouse/teclado.
    """Retorna o tempo sem uso em segundos, ou None se não conseguir medir."""  # Explica o que a função devolve.
    try:  # Tenta executar o código abaixo e, se der erro, vai para o except.
        info = UltimaEntrada()  # Cria uma estrutura vazia para receber a resposta do Windows.
        info.cbSize = ctypes.sizeof(UltimaEntrada)  # Preenche o tamanho da estrutura, porque o Windows exige isso.
        ok = ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info))  # Pergunta ao Windows quando foi a última tecla ou clique do mouse.
        if not ok:  # Se o Windows responder que não conseguiu, entra aqui.
            return None  # Devolve None para avisar que não foi possível medir o tempo sem uso.
        agora_ms = ctypes.windll.kernel32.GetTickCount()  # Pega o tempo atual do Windows, em milissegundos desde que o PC ligou.
        ocioso_ms = (agora_ms - info.dwTime) & 0xFFFFFFFF  # Subtrai o tempo da última entrada do tempo atual: é o tempo sem uso, em milissegundos.
        return ocioso_ms / 1000  # Divide por 1000 para transformar milissegundos em segundos e devolve o resultado.
    except Exception:  # Se qualquer erro acontecer (por exemplo, não estar no Windows), cai aqui.
        return None  # Devolve None para avisar que não foi possível medir o tempo sem uso.


def obter_janela_em_primeiro_plano():  # Define a função que descobre qual janela está na frente e se ela ocupa a tela toda.
    """Retorna (nome_do_programa, titulo, tela_cheia) da janela ativa, ou (None, '', False)."""  # Explica o que a função devolve.
    try:  # Tenta executar o código abaixo e, se der erro, vai para o except.
        janela = ctypes.windll.user32.GetForegroundWindow()  # Pega o identificador da janela que está na frente.
        if not janela:  # Se não houver janela na frente, entra aqui.
            return None, "", False  # Devolve vazio e diz que não está em tela cheia.
        ret = Retangulo()  # Cria um retângulo vazio para receber o tamanho da janela.
        ctypes.windll.user32.GetWindowRect(janela, ctypes.byref(ret))  # Pergunta ao Windows o tamanho e a posição da janela.
        largura_tela = ctypes.windll.user32.GetSystemMetrics(0)  # Pega a largura da tela, em pixels.
        altura_tela = ctypes.windll.user32.GetSystemMetrics(1)  # Pega a altura da tela, em pixels.
        largura_janela = ret.right - ret.left  # Calcula a largura da janela subtraindo a esquerda da direita.
        altura_janela = ret.bottom - ret.top  # Calcula a altura da janela subtraindo o topo de baixo.
        tela_cheia = largura_janela >= largura_tela and altura_janela >= altura_tela  # Diz que é tela cheia se a janela cobre toda a tela.
        titulo = ctypes.create_unicode_buffer(512)  # Cria um espaço para receber o título da janela.
        ctypes.windll.user32.GetWindowTextW(janela, titulo, 512)  # Pega o título da janela, por exemplo "YouTube - Google Chrome".
        pid = ctypes.c_ulong(0)  # Cria um número vazio para receber o ID do processo dono da janela.
        ctypes.windll.user32.GetWindowThreadProcessId(janela, ctypes.byref(pid))  # Pergunta qual processo é o dono da janela.
        processo = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid.value)  # Abre o processo só para leitura, para descobrir o nome do programa.
        exe = ""  # Começa com o nome do programa vazio.
        if processo:  # Se conseguiu abrir o processo, entra aqui.
            caminho = ctypes.create_unicode_buffer(512)  # Cria um espaço para receber o caminho do programa.
            tamanho = ctypes.c_ulong(512)  # Diz ao Windows o tamanho desse espaço.
            ctypes.windll.kernel32.QueryFullProcessImageNameW(processo, 0, caminho, ctypes.byref(tamanho))  # Pega o caminho completo, por exemplo "C:\...\chrome.exe".
            ctypes.windll.kernel32.CloseHandle(processo)  # Fecha o processo, para não deixar nada aberto à toa.
            exe = os.path.basename(caminho.value).lower()  # Pega só o nome do arquivo e deixa em minúsculo, por exemplo "chrome.exe".
        return exe, titulo.value, tela_cheia  # Devolve o nome do programa, o título e se está em tela cheia.
    except Exception:  # Se qualquer erro acontecer, cai aqui.
        return None, "", False  # Devolve vazio e diz que não está em tela cheia.


def esta_assistindo_algo():  # Define a função que tenta descobrir se você está assistindo algo.
    """Retorna True se a janela da frente for vídeo/chamada em tela cheia."""  # Explica o que a função devolve.
    exe, titulo, tela_cheia = obter_janela_em_primeiro_plano()  # Descobre qual janela está na frente e se ela ocupa a tela toda.
    if not tela_cheia:  # Se não estiver em tela cheia, entra aqui.
        return False  # Devolve False: não parece que você está assistindo algo em tela cheia.
    if exe in APPS_MIDIA:  # Se o programa for um player de vídeo, entra aqui.
        return True  # Devolve True: provavelmente você está assistindo um vídeo.
    if exe in APPS_CHAMADA:  # Se o programa for de chamada, entra aqui.
        return True  # Devolve True: provavelmente você está numa reunião ou ligação.
    if exe in APPS_NAVEGADOR:  # Se o programa for um navegador em tela cheia, entra aqui.
        titulo_baixo = titulo.lower()  # Deixa o título da janela em minúsculo para comparar.
        for palavra in ["youtube", "netflix", "prime video", "disney", "hbo", "twitch", "vídeo", "video"]:  # Lista de palavras que indicam vídeo no título.
            if palavra in titulo_baixo:  # Se alguma dessas palavras estiver no título, entra aqui.
                return True  # Devolve True: provavelmente você está assistindo um vídeo no navegador.
        return True  # Se for navegador em tela cheia e não achou palavra de vídeo, ainda devolve True por segurança.
    return False  # Se não for nenhum desses casos, devolve False.


def formatar_duracao(segundos):  # Define a função que transforma segundos em texto "25min" ou "1h 5min".
    """Transforma segundos em texto legível, como '25min' ou '1h 5min'."""  # Explica o que a função faz.
    segundos = int(segundos)  # Converte o valor para número inteiro, sem casas decimais.
    horas = segundos // 3600  # Divide por 3600 (segundos de 1 hora) e pega só a parte inteira: as horas.
    minutos = (segundos % 3600) // 60  # Pega o resto da divisão por 3600 e divide por 60: os minutos.
    if horas == 0:  # Se ainda não passou de 1 hora, entra aqui.
        return f"{minutos}min"  # Devolve só os minutos, por exemplo "25min".
    return f"{horas}h {minutos}min"  # Se já passou de 1 hora, devolve horas e minutos, por exemplo "1h 5min".


def registrar(mensagem, caminho_log):  # Define a função que grava uma mensagem no log e na tela.
    """Escreve a mensagem na tela e no arquivo de log, com data e hora."""  # Explica o que a função faz.
    agora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")  # Pega a data e a hora atuais e formata como "2026-12-10 15:00:00".
    linha = f"[{agora}] {mensagem}"  # Monta a linha do log, com a data entre colchetes e a mensagem.
    print(linha, flush=True)  # Mostra a linha na tela e força a exibição imediata (flush=True).
    try:  # Tenta gravar no arquivo de log.
        with open(caminho_log, "a", encoding="utf-8") as arquivo:  # Abre o log em modo "a" (adicionar, sem apagar o que já existe).
            arquivo.write(linha + "\n")  # Escreve a linha no arquivo e pula para a próxima linha.
    except OSError:  # Se não conseguir escrever no arquivo (pasta sem permissão, por exemplo), cai aqui.
        pass  # Ignora o erro do log, porque a mensagem já apareceu na tela.


def agendar_desligamento(segundos_aviso, motivo, modo_teste):  # Define a função que agenda o desligamento do Windows.
    """Agenda o desligamento com aviso; no modo teste, só mostra o comando."""  # Explica o que a função faz.
    comando = ["shutdown", "/s", "/t", str(segundos_aviso), "/c", motivo]  # Monta o comando: desligar (/s), em X segundos (/t), com a mensagem (/c).
    if modo_teste:  # Se o modo teste estiver ligado, entra aqui.
        print("[TESTE] Não vou desligar de verdade. Comando seria:", " ".join(comando))  # Mostra o comando, mas não executa.
        return True  # Devolve True para dizer que a simulação deu certo.
    resultado = subprocess.run(comando, capture_output=True, text=True)  # Executa o comando do Windows e guarda a saída e os erros.
    return resultado.returncode == 0  # Devolve True se o comando terminou sem erro (código 0), e False se falhou.


def cancelar_desligamento(modo_teste):  # Define a função que cancela um desligamento já agendado.
    """Cancela o desligamento com 'shutdown /a'; no modo teste, só mostra o comando."""  # Explica o que a função faz.
    if modo_teste:  # Se o modo teste estiver ligado, entra aqui.
        print("[TESTE] Não vou cancelar de verdade. Comando seria: shutdown /a")  # Mostra o comando, mas não executa.
        return True  # Devolve True para dizer que a simulação deu certo.
    resultado = subprocess.run(["shutdown", "/a"], capture_output=True, text=True)  # Executa o comando do Windows que cancela o desligamento.
    return resultado.returncode == 0  # Devolve True se o comando terminou sem erro (código 0), e False se falhou.


def mostrar_notificacao(segundos_aviso, tempo_ocioso, modo_teste):  # Define a função que mostra a janela de aviso com botões.
    """Mostra a notificação e devolve 'adiar', 'desativar', 'desligar' ou 'tempo_esgotado'."""  # Explica o que a função devolve.
    if modo_teste:  # Se o modo teste estiver ligado, entra aqui.
        print(f"[TESTE] Notificação seria exibida: {formatar_duracao(tempo_ocioso)} sem uso, {segundos_aviso}s para desligar.")  # Mostra o que apareceria, sem abrir a janela.
        print("[TESTE] Botões: 'Adiar 30 min' | 'Não desligar hoje' | 'Desligar agora'")  # Mostra quais botões apareceriam.
        return "tempo_esgotado"  # Devolve "tempo_esgotado" para simular que ninguém clicou.
    try:  # Tenta abrir a janela com o tkinter, que já vem com o Python.
        import tkinter as tk  # Importa o módulo de janelas do Python, só aqui para não pesar o resto do programa.
    except Exception:  # Se o tkinter não estiver disponível, cai aqui.
        return "tempo_esgotado"  # Devolve "tempo_esgotado" para o programa seguir com o desligamento normal.
    escolha = {"valor": "tempo_esgotado"}  # Cria um dicionário para guardar a escolha, porque a função do botão precisa mudar esse valor.
    restante = {"segundos": segundos_aviso}  # Cria um dicionário para guardar quantos segundos faltam para desligar.
    janela = tk.Tk()  # Cria a janela principal da notificação.
    janela.title("Desligamento automático")  # Coloca o título na barra da janela.
    janela.geometry("440x240")  # Define o tamanho da janela: 440 de largura por 240 de altura.
    janela.attributes("-topmost", True)  # Faz a janela ficar sempre por cima das outras, para você ver mesmo assistindo algo.
    texto = tk.Label(janela, text=f"Seu PC está sem uso há {formatar_duracao(tempo_ocioso)}.\nEle vai desligar em breve para economizar energia.", font=("Segoe UI", 11), justify="center")  # Cria o texto principal da janela, com o tempo sem uso.
    texto.pack(pady=20)  # Coloca o texto na janela, com um espaço de 20 em cima e embaixo.
    contador = tk.Label(janela, text=f"Desligando em {restante['segundos']}s...", font=("Segoe UI", 12, "bold"))  # Cria o texto da contagem regressiva, em negrito.
    contador.pack(pady=5)  # Coloca a contagem na janela, com um espaço de 5.
    def escolher(valor):  # Define uma função interna que guarda a escolha e fecha a janela.
        escolha["valor"] = valor  # Guarda a escolha clicada, por exemplo "adiar".
        janela.destroy()  # Fecha a janela.
    botoes = tk.Frame(janela)  # Cria uma área só para os botões, para eles ficarem lado a lado.
    botoes.pack(pady=15)  # Coloca a área dos botões na janela, com um espaço de 15.
    tk.Button(botoes, text=f"Adiar {ADIAR_MINUTOS} min", width=14, command=lambda: escolher("adiar")).pack(side="left", padx=5)  # Cria o botão Adiar, que ganha mais 30 minutos.
    tk.Button(botoes, text="Não desligar hoje", width=16, command=lambda: escolher("desativar")).pack(side="left", padx=5)  # Cria o botão de desativar, que para o programa hoje.
    tk.Button(botoes, text="Desligar agora", width=14, command=lambda: escolher("desligar")).pack(side="left", padx=5)  # Cria o botão de desligar agora, sem esperar o aviso.
    def atualizar_contagem():  # Define uma função interna que atualiza a contagem a cada segundo.
        restante["segundos"] -= 1  # Tira 1 segundo do tempo que falta.
        if restante["segundos"] <= 0:  # Se o tempo acabou, entra aqui.
            janela.destroy()  # Fecha a janela, para o programa desligar o PC.
            return  # Sai da função, porque não precisa mais atualizar.
        contador.config(text=f"Desligando em {restante['segundos']}s...")  # Atualiza o texto da contagem com o novo valor.
        janela.after(1000, atualizar_contagem)  # Agenda a próxima atualização para daqui a 1000 milissegundos, ou seja, 1 segundo.
    janela.after(1000, atualizar_contagem)  # Agenda a primeira atualização da contagem para daqui a 1 segundo.
    janela.mainloop()  # Abre a janela e espera você clicar em um botão ou o tempo acabar.
    return escolha["valor"]  # Devolve a escolha: "adiar", "desativar", "desligar" ou "tempo_esgotado".


def main():  # Define a função principal, que é o coração do programa.
    """Lê as opções, verifica o tempo sem uso em loop e desliga ao passar do limite."""  # Explica o que a função principal faz.
    parser = argparse.ArgumentParser(description="Desliga o PC após muito tempo sem uso, sem cortar vídeo em tela cheia.")  # Cria o leitor de argumentos do terminal, com a descrição do programa.
    parser.add_argument("--ocioso-minutos", type=float, default=OCIOSO_MINUTOS_PADRAO, help="Tempo sem uso em minutos antes de desligar (padrão: 30).")  # Cria a opção --ocioso-minutos, que aceita número, com valor padrão 30.
    parser.add_argument("--intervalo", type=int, default=INTERVALO_VERIFICACAO_SEGUNDOS, help="Intervalo entre verificações em segundos (padrão: 60).")  # Cria a opção --intervalo, em segundos, com valor padrão 60.
    parser.add_argument("--teste", action="store_true", help="Modo teste: simula tudo sem desligar o PC.")  # Cria a opção --teste, que é só ligar ou desligar (sem valor).
    args = parser.parse_args()  # Lê de fato os argumentos digitados no terminal e guarda em args.
    if sys.platform != "win32" and not args.teste:  # Se o sistema não for Windows e não for modo teste, entra aqui.
        print("Este script foi feito para Windows. Use --teste para simular em outro sistema.")  # Avisa que o programa é para Windows.
        return 1  # Encerra o programa devolvendo 1, que significa erro.
    limite_segundos = args.ocioso_minutos * 60  # Converte o limite de minutos para segundos (1 minuto = 60 segundos).
    pasta_script = os.path.dirname(os.path.abspath(__file__))  # Descobre a pasta onde está o arquivo .py, para salvar o log no lugar certo.
    caminho_log = os.path.join(pasta_script, ARQUIVO_LOG)  # Junta a pasta do script com o nome do log, formando o caminho completo.
    registrar(f"Iniciando monitoramento. Desliga após {args.ocioso_minutos}min sem uso, exceto vídeo/chamada em tela cheia.", caminho_log)  # Grava no log que o monitoramento começou.
    registrar("Na notificação você pode Adiar 30 min, Não desligar hoje ou Desligar agora.", caminho_log)  # Grava no log quais botões a notificação tem.
    adiado_ate = 0  # Cria uma variável para guardar até quando o desligamento foi adiado (começa em zero, ou seja, sem adiamento).
    try:  # Tenta rodar o loop de monitoramento; se o usuário apertar Ctrl+C, vai para o except KeyboardInterrupt.
        while True:  # Começa um loop infinito: repete para sempre até desligar ou o usuário parar.
            ocioso = obter_tempo_ocioso_segundos()  # Pergunta ao Windows há quanto tempo ninguém mexe no mouse/teclado.
            if ocioso is None:  # Se não conseguiu medir o tempo sem uso, entra aqui.
                registrar("Não consegui medir o tempo sem uso. Tentando de novo em breve.", caminho_log)  # Registra o erro no log.
            elif time.time() < adiado_ate:  # Se ainda estiver dentro do tempo adiado, entra aqui.
                registrar(f"Desligamento adiado até {datetime.datetime.fromtimestamp(adiado_ate).strftime('%H:%M')}.", caminho_log)  # Registra no log até que horas está adiado.
            elif ocioso < limite_segundos:  # Se ainda não passou do limite, entra aqui.
                restante = limite_segundos - ocioso  # Calcula quanto tempo ainda falta para o limite.
                registrar(f"Sem uso há {formatar_duracao(ocioso)}. Falta {formatar_duracao(restante)} para o limite.", caminho_log)  # Registra o tempo sem uso e o que falta.
            elif esta_assistindo_algo():  # Se já passou do limite, mas parece que você está assistindo algo, entra aqui.
                exe, titulo, _ = obter_janela_em_primeiro_plano()  # Descobre de novo qual programa está na frente, para registrar no log.
                registrar(f"Parece que você está assistindo algo ({exe} - {titulo}). Não vou desligar agora.", caminho_log)  # Registra no log que o desligamento foi adiado por causa do vídeo.
            else:  # Se passou do limite e não está assistindo nada, entra aqui.
                motivo = f"PC sem uso por {formatar_duracao(ocioso)}. Desligando para economizar energia."  # Monta a mensagem que vai aparecer na tela de aviso do Windows.
                registrar(f"Limite atingido: {formatar_duracao(ocioso)} sem uso. Mostrando notificação.", caminho_log)  # Registra no log que vai mostrar a notificação.
                escolha = mostrar_notificacao(AVISO_SEGUNDOS, ocioso, args.teste)  # Mostra a janela com os botões e espera a sua escolha.
                if escolha == "adiar":  # Se você clicou em Adiar, entra aqui.
                    adiado_ate = time.time() + ADIAR_MINUTOS * 60  # Guarda até quando está adiado: agora mais 30 minutos.
                    registrar(f"Você adiou o desligamento por {ADIAR_MINUTOS} minutos.", caminho_log)  # Registra no log que você adiou.
                elif escolha == "desativar":  # Se você clicou em Não desligar hoje, entra aqui.
                    registrar("Você desativou o desligamento de hoje. Encerrando o programa.", caminho_log)  # Registra no log que você desativou.
                    return 0  # Encerra o programa devolvendo 0, que significa que terminou sem erro.
                elif escolha == "desligar":  # Se você clicou em Desligar agora, entra aqui.
                    registrar("Você escolheu desligar agora.", caminho_log)  # Registra no log a sua escolha.
                    agendar_desligamento(0, motivo, args.teste)  # Agenda o desligamento para agora, sem esperar os 5 minutos.
                    break  # Sai do loop infinito, porque o trabalho já foi feito.
                else:  # Se ninguém clicou e o tempo da notificação acabou, entra aqui.
                    registrar("Ninguém respondeu à notificação. Agendando desligamento.", caminho_log)  # Registra no log que ninguém respondeu.
                    agendar_desligamento(AVISO_SEGUNDOS, motivo, args.teste)  # Agenda o desligamento para daqui a 5 minutos.
                    break  # Sai do loop infinito, porque o trabalho já foi feito.
            time.sleep(args.intervalo)  # Espera o intervalo configurado antes de verificar de novo.
    except KeyboardInterrupt:  # Se o usuário apertar Ctrl+C para parar o programa, entra aqui.
        registrar("Monitoramento interrompido pelo usuário (Ctrl+C).", caminho_log)  # Registra que o usuário parou o programa.
        return 0  # Encerra o programa devolvendo 0, que significa que terminou sem erro.
    return 0  # Encerra o programa devolvendo 0, que significa que terminou sem erro.


if __name__ == "__main__":  # Só executa o código abaixo quando o arquivo é rodado diretamente, e não quando é importado.
    sys.exit(main())  # Chama a função main() e usa o número que ela devolve como código de saída do programa.
