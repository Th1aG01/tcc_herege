"""Testes USB 02 com UART simulada, sem ESP32 ou células físicas.

Executar: python -m unittest -v test_usb01.py test_usb02.py
"""
import json
import math
import tempfile
import time
import unittest
from pathlib import Path
from queue import Empty

import comunicacao_usb as usb
from comunicacao_usb import ComunicacaoUSB, permitir_operacao, validar_coeficiente
from perfis_calibracao import BancoPerfis
from test_usb01 import PortaSimulada, SESSAO_B


class PortaCalibracao(PortaSimulada):
    def __init__(self, *, tara_terminal=None, sem_config=False, rejeitar=None, **kw):
        super().__init__(**kw)
        self.configurada = False
        self.coeficiente = 1.0
        self.tara_pronta = False
        self.tara_rodando = False
        self.sensor = True
        self.ensaio_ativo = False
        self.tara_terminal = tara_terminal
        self.sem_config = sem_config
        self.rejeitar = rejeitar
        self.ident_com = 0

    def _mensagem(self, tipo, pedido, **campos):
        return {"protocolo": 2, "tipo": tipo, "sessao": self.session,
                "id": pedido["id"], "comando": pedido["comando"], **campos}

    def _cal(self):
        return {"unidade": "kgf", "coeficiente": self.coeficiente,
                "configurada": self.configurada,
                "pronta_para_uso": self.configurada and self.tara_pronta and self.sensor}

    def _tara(self):
        return {"pronta": self.tara_pronta, "em_andamento": self.tara_rodando,
                "leituras": 10 if self.tara_pronta else 0, "necessarias": 10, "timeout_ms": 3000}

    def write(self, dados):
        if self.fechada:
            raise OSError("Porta removida")
        pedido = json.loads(dados)
        self.tx.append(pedido)
        comando = pedido["comando"]
        if comando == "IDENTIFICAR":
            self.ident_com += 1
            self._emitir(self._mensagem("resposta", pedido, ok=True, fase="concluido",
                                      dispositivo="ESP32-FAKE0000001", firmware="0.17.1", maior_id=self.maior_id))
        elif pedido.get("sessao") != self.session:
            self._emitir(self._mensagem("erro", pedido, ok=False, codigo="SESSAO_INVALIDA",
                                      descricao="Sessão inválida"))
        elif comando == "STATUS":
            self.maior_id = max(self.maior_id, pedido["id"])
            self._emitir(self._mensagem("resposta", pedido, ok=True, fase="concluido",
                                      estado="ADQUIRINDO" if self.ensaio_ativo else "TARANDO" if self.tara_rodando else "OCIOSO",
                                      aquisicao={"ativa": self.ensaio_ativo, "preparando": False},
                                      usb={"maior_id": self.maior_id}, sensor={"respondendo": self.sensor},
                                      tara=self._tara(), calibracao=self._cal()))
        elif comando == "CONFIGURAR_CALIBRACAO":
            if self.rejeitar:
                self._emitir(self._mensagem("erro", pedido, ok=False, codigo=self.rejeitar,
                                          descricao="Operação não permitida"))
            elif not self.sem_config:
                self.configurada = True
                self.coeficiente = pedido["coeficiente"]
                self.tara_pronta = False
                self.maior_id = max(self.maior_id, pedido["id"])
                self._emitir(self._mensagem("resposta", pedido, ok=True, fase="concluido", **{"calibracao": self._cal(), "tara": self._tara()}))
        elif comando == "CONSULTAR_CALIBRACAO":
            self.maior_id = max(self.maior_id, pedido["id"])
            self._emitir(self._mensagem("resposta", pedido, ok=True, fase="concluido",
                                      calibracao=self._cal(), tara=self._tara()))
        elif comando == "TARA":
            self.maior_id = max(self.maior_id, pedido["id"])
            if self.rejeitar:
                self._emitir(self._mensagem("erro", pedido, ok=False, codigo=self.rejeitar,
                                          descricao="Tara rejeitada"))
            else:
                self.tara_rodando = True
                self._emitir(self._mensagem("resposta", pedido, ok=True, fase="aceito",
                                          calibracao=self._cal(), tara=self._tara()))
                if self.tara_terminal:
                    self.terminar_tara(pedido["id"], self.tara_terminal == "concluido")
        return len(dados)

    def terminar_tara(self, id_, sucesso):
        self.tara_rodando = False
        self.tara_pronta = sucesso
        self._emitir({"protocolo": 2, "tipo": "evento", "sessao": self.session, "id": id_,
                     "codigo": "TARA_CONCLUIDA" if sucesso else "TARA_FALHOU",
                     "fase": "concluido" if sucesso else "falhou", "descricao": "Tara finalizada"})


class TestesUSB02(unittest.TestCase):
    def esperar(self, svc, tipo, timeout=2):
        limite = time.monotonic() + timeout
        while time.monotonic() < limite:
            try:
                evento = svc.eventos.get(timeout=0.05)
            except Empty:
                continue
            if evento["tipo"] == tipo:
                return evento
        self.fail(f"Evento {tipo!r} não recebido")

    def criar_servico(self, falsa):
        svc = ComunicacaoUSB(serial_factory=lambda **kwargs: falsa)
        self.addCleanup(lambda: (svc.encerrar(), svc.aguardar_termino()))
        svc.conectar("COM88")
        self.esperar(svc, "status")
        return svc

    def test_configurar_invalida_tara_e_consulta_status(self):
        falsa = PortaCalibracao(maior_id=60)
        falsa.tara_pronta = True
        svc = self.criar_servico(falsa)
        svc.configurar_calibracao(1200.5)
        inicio = self.esperar(svc, "operacao_iniciada")
        self.assertEqual(inicio["comando"], "CONFIGURAR_CALIBRACAO")
        self.esperar(svc, "operacao_resultado")
        reconciliada = self.esperar(svc, "operacao_reconciliada")
        self.assertEqual(reconciliada["resultado"], "concluido")
        self.assertFalse(reconciliada["status"]["tara"]["pronta"])
        self.assertEqual(reconciliada["status"]["calibracao"]["coeficiente"], 1200.5)
        envios = [m for m in falsa.tx if m["comando"] != "IDENTIFICAR"]
        self.assertEqual([m["comando"] for m in envios],
                         ["STATUS", "CONFIGURAR_CALIBRACAO", "STATUS"])
        self.assertEqual([m["id"] for m in envios], [61, 62, 63])

    def test_consultar_calibracao_reconcilia(self):
        falsa = PortaCalibracao()
        svc = self.criar_servico(falsa)
        svc.consultar_calibracao()
        evt = self.esperar(svc, "calibracao_consultada")
        self.assertEqual(evt["calibracao"]["unidade"], "kgf")
        self.assertEqual(self.esperar(svc, "operacao_reconciliada")["comando"], "CONSULTAR_CALIBRACAO")

    def test_tara_aceita_nao_conclui_sem_evento_terminal(self):
        falsa = PortaCalibracao()
        falsa.configurada = True
        svc = self.criar_servico(falsa)
        svc.executar_tara()
        self.esperar(svc, "tara_aceita")
        self.assertFalse(falsa.tara_pronta)
        self.assertFalse(any(m["comando"] == "STATUS" for m in falsa.tx[2:]))
        self.assertEqual(falsa.tx[-1]["comando"], "TARA")
        falsa.terminar_tara(falsa.tx[-1]["id"], True)
        resultado = self.esperar(svc, "operacao_resultado")
        self.assertEqual(resultado["resultado"], "concluido")
        reconciliada = self.esperar(svc, "operacao_reconciliada")
        self.assertTrue(reconciliada["status"]["tara"]["pronta"])

    def test_tara_falha_terminal(self):
        falsa = PortaCalibracao(tara_terminal="falhou")
        falsa.configurada = True
        svc = self.criar_servico(falsa)
        svc.executar_tara()
        self.assertEqual(self.esperar(svc, "operacao_resultado")["resultado"], "falhou")
        evt = self.esperar(svc, "operacao_reconciliada")
        self.assertFalse(evt["status"]["tara"]["pronta"])

    def test_tara_erro_hx711_antes_do_evento_terminal(self):
        falsa = PortaCalibracao()
        falsa.configurada = True
        svc = self.criar_servico(falsa)
        svc.executar_tara()
        self.esperar(svc, "tara_aceita")
        pedido = falsa.tx[-1]
        falsa._emitir(falsa._mensagem("erro", pedido, codigo="HX711_TARA_TIMEOUT", ok=False,
                                    descricao="Leituras insuficientes"))
        self.esperar(svc, "erro_esp")
        falsa.terminar_tara(pedido["id"], False)
        self.assertEqual(self.esperar(svc, "operacao_resultado")["resultado"], "falhou")
        self.assertEqual(self.esperar(svc, "operacao_reconciliada")["comando"], "TARA")

    def test_rejeicao_do_firmware(self):
        falsa = PortaCalibracao(rejeitar="TARA_EM_ANDAMENTO")
        svc = self.criar_servico(falsa)
        svc.configurar_calibracao(5.0)
        self.esperar(svc, "erro_esp")
        evt = self.esperar(svc, "operacao_resultado")
        self.assertEqual(evt["resultado"], "rejeitado")
        self.esperar(svc, "operacao_reconciliada")
        self.assertFalse(falsa.configurada)

    def test_invalidos_nao_enviados(self):
        falsa = PortaCalibracao()
        svc = self.criar_servico(falsa)
        total = len(falsa.tx)
        for c in [0, -0.0, math.inf, -math.inf, math.nan, "1", None, True]:
            with self.subTest(c=c), self.assertRaises(ValueError):
                svc.configurar_calibracao(c)
        self.assertEqual(len(falsa.tx), total)

    def test_bloqueios_operacionais(self):
        basico = {"estado": "OCIOSO", "calibracao": {"configurada": True},
                  "sensor": {"respondendo": True}, "tara": {"em_andamento": False},
                  "aquisicao": {"ativa": False, "preparando": False}}
        self.assertIsNone(permitir_operacao(basico, "TARA"))
        for mudança in ({"estado": "ADQUIRINDO"}, {"tara": {"em_andamento": True}},
                        {"sensor": {"respondendo": False}}, {"calibracao": {"configurada": False}}):
            status = {**basico, **mudança}
            self.assertIsNotNone(permitir_operacao(status, "TARA"))
        falsa = PortaCalibracao()
        falsa.ensaio_ativo = True
        svc = self.criar_servico(falsa)
        svc.configurar_calibracao(1.0)
        self.assertEqual(self.esperar(svc, "operacao_bloqueada")["comando"], "CONFIGURAR_CALIBRACAO")
        self.assertFalse(any(m["comando"] == "CONFIGURAR_CALIBRACAO" for m in falsa.tx))

    def test_timeout_config_preserva_mesmo_id_e_reconcilia(self):
        velha, velha_tentativas = usb.TIMEOUT_OPERACAO, usb.TENTATIVAS_STATUS
        usb.TIMEOUT_OPERACAO = 0.12
        usb.TENTATIVAS_STATUS = 2
        self.addCleanup(setattr, usb, "TIMEOUT_OPERACAO", velha)
        self.addCleanup(setattr, usb, "TENTATIVAS_STATUS", velha_tentativas)
        falsa = PortaCalibracao(sem_config=True)
        svc = self.criar_servico(falsa)
        svc.configurar_calibracao(2.0)
        self.assertEqual(self.esperar(svc, "operacao_resultado")["resultado"], "timeout")
        self.esperar(svc, "operacao_reconciliada")
        enviados = [m for m in falsa.tx if m["comando"] == "CONFIGURAR_CALIBRACAO"]
        self.assertEqual(enviados, [enviados[0]] * 2)
        self.assertFalse(falsa.configurada)

    def test_timeout_tara_aceita_nao_simula_sucesso(self):
        antigo = usb.TIMEOUT_TARA_TERMINAL
        usb.TIMEOUT_TARA_TERMINAL = 0.12
        self.addCleanup(setattr, usb, "TIMEOUT_TARA_TERMINAL", antigo)
        falsa = PortaCalibracao()
        falsa.configurada = True
        svc = self.criar_servico(falsa)
        svc.executar_tara()
        self.esperar(svc, "tara_aceita")
        self.assertEqual(self.esperar(svc, "operacao_resultado")["resultado"], "timeout")
        self.assertEqual(self.esperar(svc, "operacao_reconciliada")["resultado"], "timeout")
        enviados = [m for m in falsa.tx if m["comando"] == "TARA"]
        self.assertEqual(enviados, [enviados[0]] * 2)

    def test_desconectar_durante_tara_e_reconexao(self):
        falsa = PortaCalibracao()
        falsa.configurada = True
        svc = self.criar_servico(falsa)
        svc.executar_tara()
        self.esperar(svc, "tara_aceita")
        falsa.fechada = True
        evt = self.esperar(svc, "operacao_interrompida")
        self.assertEqual(evt["comando"], "TARA")
        self.esperar(svc, "falha")
        self.esperar(svc, "desconectado")
        nova = PortaCalibracao(session=SESSAO_B, maior_id=0)
        svc._serial_factory = lambda **kw: nova  # somente no mock, depois da queda
        svc.conectar("COM88")
        status = self.esperar(svc, "status")
        self.assertEqual(status["identidade"]["sessao"], SESSAO_B)
        self.assertFalse(status["status"]["calibracao"]["configurada"])

    def test_sessao_invalida_reidentifica_sem_reenviar_config(self):
        falsa = PortaCalibracao()
        svc = self.criar_servico(falsa)
        falsa.session = SESSAO_B
        falsa.maior_id = 0
        svc.configurar_calibracao(9.0)
        self.esperar(svc, "erro_esp")
        self.esperar(svc, "operacao_interrompida")
        status = self.esperar(svc, "status")
        self.assertEqual(status["identidade"]["sessao"], SESSAO_B)
        self.assertEqual([m["comando"] for m in falsa.tx].count("CONFIGURAR_CALIBRACAO"), 1)
        self.assertFalse(falsa.configurada)


class TestePerfisEstritos(unittest.TestCase):
    def test_arquivo_local_chave_duplicada_fica_inalterado(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "perfis.json"
            conteudo = b'{"versao":1,"perfis":[],"perfis":[{"coeficiente":200}]}\n'
            caminho.write_bytes(conteudo)
            banco = BancoPerfis(caminho)
            self.assertIn("repete o campo perfis", banco.erro_leitura)
            self.assertEqual(banco.listar(), [])
            self.assertEqual(caminho.read_bytes(), conteudo)
            with self.assertRaises(Exception):
                banco.salvar({"nome": "teste", "coeficiente": "1000"})
            self.assertEqual(caminho.read_bytes(), conteudo)
            self.assertEqual(list(Path(pasta).iterdir()), [caminho])

    def test_arquivo_local_chave_aninhada_duplicada_preservado(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "perfis.json"
            texto = '{"versao":1,"perfis":[{"nome":"A","coeficiente":1,"coeficiente":2}]}\n'
            caminho.write_text(texto, encoding="utf-8")
            banco = BancoPerfis(caminho)
            self.assertIn("repete o campo coeficiente", banco.erro_leitura)
            self.assertEqual(caminho.read_text(encoding="utf-8"), texto)

    def test_arquivo_local_valido_pode_salvar_sem_alterar_outros_campos(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "perfis.json"
            banco = BancoPerfis(caminho)
            perfil = banco.salvar({"nome": "HX711 de teste", "coeficiente": "123,5", "unidade": "kgf"})
            novo = BancoPerfis(caminho)
            self.assertEqual(novo.obter(perfil.identificador).coeficiente, 123.5)
            self.assertIsNone(novo.erro_leitura)

    def test_importacao_duplicate_rejeitada_sem_gravacao(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "perfis.json"
            origem = Path(pasta) / "entrada.json"
            banco = BancoPerfis(caminho)
            p = banco.salvar({"nome": "Original", "coeficiente": 100})
            antes = caminho.read_bytes()
            origem.write_text('{"nome":"X","coeficiente":2,"coeficiente":3}', encoding="utf-8")
            with self.assertRaises(ValueError):
                banco.importar(origem)
            self.assertEqual(caminho.read_bytes(), antes)
            self.assertEqual(banco.obter(p.identificador).nome, "Original")


if __name__ == "__main__":
    unittest.main()
