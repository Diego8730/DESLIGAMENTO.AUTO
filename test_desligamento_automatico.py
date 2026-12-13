# Testes automatizados do desligamento automático.
# Rode com: python -m unittest test_desligamento_automatico -v
# Não precisa instalar nada: unittest já vem com o Python.

import json
import os
import tempfile
import unittest

import desligamento_automatico as app


class TestFormatarDuracao(unittest.TestCase):
    def test_menos_de_uma_hora(self):
        self.assertEqual(app.formatar_duracao(25 * 60), "25min")

    def test_mais_de_uma_hora(self):
        self.assertEqual(app.formatar_duracao(65 * 60), "1h 5min")

    def test_zero(self):
        self.assertEqual(app.formatar_duracao(0), "0min")


class TestConfiguracao(unittest.TestCase):
    def _escrever_config(self, conteudo):
        arquivo = tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        )
        arquivo.write(conteudo)
        arquivo.close()
        self.addCleanup(os.unlink, arquivo.name)
        return arquivo.name

    def test_sem_arquivo_usa_padrao(self):
        config = app.carregar_configuracao("arquivo-que-nao-existe.json")
        self.assertEqual(config["ocioso_minutos"], 30)
        self.assertEqual(config["aviso_segundos"], 300)

    def test_le_valores_do_arquivo(self):
        caminho = self._escrever_config(json.dumps({"ocioso_minutos": 45}))
        config = app.carregar_configuracao(caminho)
        self.assertEqual(config["ocioso_minutos"], 45)
        # O que não está no arquivo continua no padrão.
        self.assertEqual(config["adiar_minutos"], 30)

    def test_valor_invalido_volta_ao_padrao(self):
        caminho = self._escrever_config(
            json.dumps({"ocioso_minutos": -5, "aviso_segundos": "abc"})
        )
        config = app.carregar_configuracao(caminho)
        self.assertEqual(config["ocioso_minutos"], 30)
        self.assertEqual(config["aviso_segundos"], 300)

    def test_json_quebrado_nao_trava(self):
        caminho = self._escrever_config("{ isso nao e json")
        config = app.carregar_configuracao(caminho)
        self.assertEqual(config, app.CONFIG_PADRAO)


class TestDecidirAssistindo(unittest.TestCase):
    def test_player_em_tela_cheia(self):
        self.assertTrue(app.decidir_assistindo("vlc.exe", "filme.mp4", True))

    def test_navegador_em_tela_cheia(self):
        self.assertTrue(app.decidir_assistindo("chrome.exe", "YouTube", True))

    def test_chamada_em_tela_cheia(self):
        self.assertTrue(app.decidir_assistindo("teams.exe", "Reunião", True))

    def test_sem_tela_cheia_nao_conta(self):
        self.assertFalse(app.decidir_assistindo("vlc.exe", "filme.mp4", False))

    def test_outro_programa_em_tela_cheia(self):
        self.assertFalse(app.decidir_assistindo("notepad.exe", "notas", True))


class TestModoTeste(unittest.TestCase):
    def test_agendar_em_modo_teste_nao_desliga(self):
        self.assertTrue(app.agendar_desligamento(300, "teste", modo_teste=True))

    def test_cancelar_em_modo_teste(self):
        self.assertTrue(app.cancelar_desligamento(modo_teste=True))

    def test_notificacao_em_modo_teste(self):
        escolha = app.mostrar_notificacao(300, 1800, modo_teste=True)
        self.assertEqual(escolha, "tempo_esgotado")


if __name__ == "__main__":
    unittest.main()
