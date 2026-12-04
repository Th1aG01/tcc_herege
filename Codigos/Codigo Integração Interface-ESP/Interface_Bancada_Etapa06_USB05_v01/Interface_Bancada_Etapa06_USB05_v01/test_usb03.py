"""USB 03: aquisição real simulada (sem dispositivo, motor ou ignição)."""
import json
import math
import time
import unittest
from queue import Empty
from unittest.mock import patch

from aquisicao_usb import (AmostrasAoVivo, validar_encerramento,
                           validar_metadados, dados_ensaio)
from comunicacao_usb import ComunicacaoUSB, permitir_inicio
from test_usb02 import PortaCalibracao


class PortaEnsaio(PortaCalibracao):
    def __init__(self, *, auto_inicio=True, resultado_ok=True, rejeitar_inicio=False,
                 sem_resposta_inicio=False, omitir_evento_fim=False, **kwargs):
        super().__init__(**kwargs)
        self.configurada = self.tara_pronta = self.sensor = True
        self.auto_inicio = auto_inicio
        self.resultado_ok = resultado_ok
        self.rejeitar_inicio = rejeitar_inicio
        self.sem_resposta_inicio = sem_resposta_inicio
        self.omitir_evento_fim = omitir_evento_fim
        self.ensaio_id = None
        self._contador_ensaios = 0
        self.id_inicio = None
        self.iniciado = False
        self.preparando = False
        self.resultado = "NENHUM"
        self.contagem = 0
        self.duracao = 0
        self.fechamento = False

    def _cal(self):
        estado = super()._cal()
        # Espelha o campo valida presente no firmware real V0.17.1 R1.
        estado["valida"] = (self.configurada and math.isfinite(self.coeficiente)
                             and self.coeficiente != 0)
        return estado

    def resumo(self):
        return {"id": self.ensaio_id, "solicitacao_id": self.id_inicio or 0,
                "coeficiente": self.coeficiente, "iniciado": self.iniciado,
                "resultado": self.resultado, "motivo": "COMANDO_FINALIZAR" if self.resultado == "CONCLUIDO" else "",
                "duracao_ms": self.duracao, "amostras": self.contagem,
                "fechamento_confirmado": self.fechamento}

    def write(self, dados):
        pedido = json.loads(dados)
        comando = pedido["comando"]
        if comando == "STATUS":
            self.tx.append(pedido)
            self.maior_id = max(self.maior_id, pedido["id"])
            self._emitir(self._mensagem("resposta", pedido, ok=True, fase="concluido",
                    estado="ADQUIRINDO" if self.iniciado and self.ensaio_ativo else "PREPARANDO" if self.preparando else "OCIOSO",
                    aquisicao={"ativa": self.ensaio_ativo and self.iniciado, "preparando": self.preparando,
                               "id": self.id_inicio or 0, "amostras": self.contagem},
                    ensaio=self.resumo(), usb={"maior_id": self.maior_id, "amostras_descartadas": 0},
                    sensor={"respondendo": self.sensor}, calibracao=self._cal(), tara=self._tara(),
                    armazenamento={"pronto": True, "tipo": "LittleFS_interno"},
                    radio={"envio_gravado": False}, catalogo={"ocupado": False}))
            return len(dados)
        if comando == "INICIAR":
            self.tx.append(pedido)
            self.maior_id = max(self.maior_id, pedido["id"])
            if self.rejeitar_inicio:
                self._emitir(self._mensagem("erro", pedido, ok=False, codigo="FLASH_SEM_ESPACO", descricao="Sem espaço"))
                return len(dados)
            if not self.ensaio_ativo and not self.preparando and self.resultado not in ("PREPARANDO", "ADQUIRINDO"):
                self._contador_ensaios += 1
                self.id_inicio = pedido["id"]
                self.ensaio_id = f"{self.session}-{self._contador_ensaios}"
                self.iniciado = False
                self.contagem = self.duracao = 0
                self.fechamento = False
                self.preparando = True
                self.resultado = "PREPARANDO"
            if self.sem_resposta_inicio:
                return len(dados)
            self._emitir(self._mensagem("resposta", pedido, ok=True, fase="aceito",
                                       estado="PREPARANDO", ensaio=self.resumo()))
            if self.auto_inicio and not self.iniciado:
                self.confirmar_inicio()
            return len(dados)
        if comando == "FINALIZAR":
            self.tx.append(pedido)
            self.maior_id = max(self.maior_id, pedido["id"])
            self.terminar()
            self._emitir(self._mensagem("resposta", pedido, ok=True, fase="concluido",
                                       ensaio=self.resumo()))
            return len(dados)
        return super().write(dados)

    def confirmar_inicio(self):
        self.preparando = False
        self.ensaio_ativo = self.iniciado = True
        self.resultado = "ADQUIRINDO"
        self._emitir({"protocolo": 2, "tipo": "evento", "sessao": self.session,
                      "id": self.id_inicio, "codigo": "AQUISICAO_INICIADA",
                      "fase": "iniciado", "ensaio": self.resumo()})
        self.amostra(1, 0, 0.1)

    def amostra(self, indice, tempo, valor):
        self.contagem = max(self.contagem, indice)
        self.duracao = max(self.duracao, tempo)
        self._emitir({"protocolo": 2, "tipo": "amostra", "ensaio_id": self.ensaio_id,
                      "indice": indice, "tempo_ms": tempo, "empuxo_kgf": valor})

    def terminar(self):
        self.preparando = False
        self.ensaio_ativo = False
        self.resultado = "CONCLUIDO" if self.resultado_ok and self.iniciado else "FALHOU"
        self.fechamento = self.resultado == "CONCLUIDO"
        if self.omitir_evento_fim:
            return
        self._emitir({"protocolo": 2, "tipo": "evento", "sessao": self.session,
                      "id": self.id_inicio, "causado_por": self.maior_id,
                      "codigo": "ENSAIO_ENCERRADO", "fase": "concluido" if self.fechamento else "falhou",
                      "ensaio": self.resumo()})


class TestesUSB03(unittest.TestCase):
    def esperar(self, svc, tipo, timeout=3):
        limite = time.monotonic() + timeout
        while time.monotonic() < limite:
            try:
                evento = svc.eventos.get(timeout=0.05)
            except Empty:
                continue
            if evento["tipo"] == tipo:
                return evento
        self.fail(f"Não recebeu {tipo}")

    def iniciar(self, porta):
        svc = ComunicacaoUSB(serial_factory=lambda **kw: porta)
        self.addCleanup(lambda: (svc.encerrar(), svc.aguardar_termino()))
        svc.conectar("COM77")
        self.esperar(svc, "status")
        return svc

    def test_trava_estrita_do_inicio_por_estado_real(self):
        porta = PortaEnsaio()
        status = {"estado": "OCIOSO", "aquisicao": {"ativa": False, "preparando": False},
                  "sensor": {"respondendo": True}, "calibracao": porta._cal(),
                  "tara": porta._tara(), "armazenamento": {"pronto": True},
                  "radio": {"envio_gravado": False}, "catalogo": {"ocupado": False}}
        self.assertIsNone(permitir_inicio(status))
        for campo, subcampo, valor in (("calibracao", "configurada", False),
                                       ("calibracao", "valida", False),
                                       ("calibracao", "pronta_para_uso", False),
                                       ("tara", "pronta", False),
                                       ("sensor", "respondendo", False),
                                       ("armazenamento", "pronto", False)):
            with self.subTest(campo=campo, subcampo=subcampo):
                alterado = {**status, campo: {**status[campo], subcampo: valor}}
                self.assertIsNotNone(permitir_inicio(alterado))
        sem_validade = {**status, "calibracao": {k: v for k, v in status["calibracao"].items()
                                                   if k != "valida"}}
        self.assertIsNotNone(permitir_inicio(sem_validade))
        self.assertIsNotNone(permitir_inicio(None))

    def test_metadados_limites_utf8_data_e_envelope(self):
        valido = validar_metadados({"nome": "á"*24, "data": "2024-02-29", "observacoes": "linha\ntexto"})
        self.assertEqual(len(valido["nome"].encode()), 48)
        for campos in ({"nome": "á"*25}, {"data":"2026-02-29"},
                       {"data":"01/02/2026"}, {"nome": "\x00"},
                       {"perfil_id":"p"*33}, {"observacoes": "\x01"},
                       {"nome": 123}, {"errado": "x"}):
            with self.subTest(campos=campos), self.assertRaises(ValueError):
                validar_metadados(campos)
        # 48 + 128 + 32 + 32 de texto com muitos escapes pode exceder 512.
        with self.assertRaises(ValueError):
            validar_metadados({"nome": '"'*48, "observacoes": "\\"*128,
                               "celula_id": '"'*32, "perfil_id": '"'*32})

    def test_deduplicacao_integridade_e_tempo(self):
        modelo = AmostrasAoVivo()
        modelo.selecionar("ID-1")
        self.assertTrue(modelo.adicionar({"ensaio_id": "ID-1", "indice": 1, "tempo_ms": 500, "empuxo_kgf": -1.5}))
        self.assertFalse(modelo.adicionar({"ensaio_id": "ID-1", "indice": 1, "tempo_ms": 900, "empuxo_kgf": 20}))
        self.assertFalse(modelo.adicionar({"ensaio_id": "ID-2", "indice": 2, "tempo_ms": 600, "empuxo_kgf": 1}))
        self.assertFalse(modelo.adicionar({"ensaio_id": "ID-1", "indice": 2, "tempo_ms": 600, "empuxo_kgf": math.nan}))
        self.assertEqual(modelo.pontos_para_grafico(), [(0.5, -1.5)])
        modelo.selecionar("ID-2")
        self.assertEqual(modelo.indices, set())

    def test_fechamento_estrito(self):
        base = {"resultado": "CONCLUIDO", "fechamento_confirmado": True,
                "iniciado": True, "amostras": 3, "duracao_ms": 200}
        self.assertTrue(validar_encerramento(base)[0])
        for alteracoes in ({"fechamento_confirmado": False}, {"amostras": None},
                           {"resultado": "FALHOU"}, {"iniciado": False},
                           {"duracao_ms": None}):
            self.assertFalse(validar_encerramento({**base, **alteracoes})[0])

    def test_aceito_nao_inicia_ate_evento(self):
        porta = PortaEnsaio(auto_inicio=False)
        svc = self.iniciar(porta)
        svc.iniciar_ensaio({"nome": "teste", "data": "2026-11-16"})
        self.esperar(svc, "inicio_aceito")
        # STATUS pode reconhecer PREPARANDO, mas não declara ativo.
        self.esperar(svc, "status")
        porta.confirmar_inicio()
        iniciado = self.esperar(svc, "ensaio_iniciado")
        self.assertEqual(iniciado["origem"], "evento")
        amostra = self.esperar(svc, "amostra_usb")
        self.assertEqual(amostra["mensagem"]["tempo_ms"], 0)

    def test_amostras_e_finalizacao_ordem_e_ids(self):
        porta = PortaEnsaio()
        svc = self.iniciar(porta)
        svc.iniciar_ensaio({"nome": "Teste real", "data": "2026-11-16"})
        self.esperar(svc, "inicio_aceito")
        inicio = self.esperar(svc, "ensaio_iniciado")
        self.assertEqual(inicio["ensaio"]["solicitacao_id"], porta.id_inicio)
        self.esperar(svc, "amostra_usb")
        porta.amostra(2, 133, 4.5)
        self.assertEqual(self.esperar(svc, "amostra_usb")["mensagem"]["indice"], 2)
        svc.finalizar_ensaio()
        fim = self.esperar(svc, "ensaio_encerrado")
        self.assertTrue(fim["sucesso"])
        self.assertEqual(fim["ensaio"]["amostras"], 2)
        finais = [p for p in porta.tx if p["comando"] == "FINALIZAR"]
        self.assertEqual(len(finais), 1)
        self.assertNotEqual(finais[0]["id"], porta.id_inicio)

    def test_dois_ensaios_distintos_com_ids_crescentes(self):
        porta = PortaEnsaio()
        svc = self.iniciar(porta)
        identificadores = []
        for _ in range(2):
            svc.iniciar_ensaio({})
            self.esperar(svc, "inicio_aceito")
            evento = self.esperar(svc, "ensaio_iniciado")
            identificadores.append(evento["ensaio"]["id"])
            svc.finalizar_ensaio()
            self.esperar(svc, "ensaio_encerrado")
            self.esperar(svc, "status")
        self.assertEqual(len(set(identificadores)), 2)
        cmds = [p for p in porta.tx if p["comando"] == "INICIAR"]
        self.assertGreater(cmds[1]["id"], cmds[0]["id"])

    def test_finalizacao_falha_nao_aprova(self):
        porta = PortaEnsaio(resultado_ok=False)
        svc = self.iniciar(porta)
        svc.iniciar_ensaio({})
        self.esperar(svc, "inicio_aceito")
        self.esperar(svc, "ensaio_iniciado")
        svc.finalizar_ensaio()
        fim = self.esperar(svc, "ensaio_encerrado")
        self.assertFalse(fim["sucesso"])

    def test_rejeicao_inicio_e_status_posterior(self):
        porta = PortaEnsaio(rejeitar_inicio=True)
        svc = self.iniciar(porta)
        svc.iniciar_ensaio({})
        resultado = self.esperar(svc, "operacao_resultado")
        self.assertEqual(resultado["comando"], "INICIAR")
        self.assertEqual(resultado["resultado"], "rejeitado")
        self.esperar(svc, "status")
        self.assertFalse(porta.ensaio_ativo)

    def test_timeout_inicio_sem_afirmar_parada(self):
        porta = PortaEnsaio(sem_resposta_inicio=True)
        with patch("comunicacao_usb.TIMEOUT_OPERACAO", 0.14), patch("comunicacao_usb.TENTATIVAS_STATUS", 2):
            svc = self.iniciar(porta)
            svc.iniciar_ensaio({})
            incerto = self.esperar(svc, "ensaio_incerto", timeout=2)
            self.assertIn("Timeout", incerto["motivo"])
            # Confirmar que o ESP recebeu pedido mesmo sem devolver ACK.
            ids_inicio = [p["id"] for p in porta.tx if p["comando"] == "INICIAR"]
            self.assertTrue(ids_inicio)
            self.assertEqual(set(ids_inicio), {porta.id_inicio})

    def test_status_recupera_encerramento_sem_evento_terminal(self):
        porta = PortaEnsaio(omitir_evento_fim=True)
        svc = self.iniciar(porta)
        svc.iniciar_ensaio({})
        self.esperar(svc, "inicio_aceito")
        self.esperar(svc, "ensaio_iniciado")
        svc.finalizar_ensaio()
        recuperado = self.esperar(svc, "ensaio_encerrado")
        self.assertEqual(recuperado["origem"], "STATUS")
        self.assertTrue(recuperado["sucesso"])

    def test_falha_antes_da_primeira_amostra_nao_confirma_inicio(self):
        porta = PortaEnsaio(auto_inicio=False)
        svc = self.iniciar(porta)
        svc.iniciar_ensaio({})
        self.esperar(svc, "inicio_aceito")
        porta.terminar()
        fim = self.esperar(svc, "ensaio_encerrado")
        self.assertFalse(fim["sucesso"])
        self.assertFalse(fim["ensaio"]["iniciado"])

    def test_desconexao_preserva_incerto(self):
        porta = PortaEnsaio()
        svc = self.iniciar(porta)
        svc.iniciar_ensaio({})
        self.esperar(svc, "inicio_aceito")
        self.esperar(svc, "ensaio_iniciado")
        porta.fechada = True
        incerto = self.esperar(svc, "ensaio_incerto")
        self.assertIn("removida", incerto["motivo"])

    def test_status_reconcilia_ensaio_em_andamento_apos_reconexao(self):
        porta = PortaEnsaio()
        svc = self.iniciar(porta)
        svc.iniciar_ensaio({})
        self.esperar(svc, "inicio_aceito")
        self.esperar(svc, "ensaio_iniciado")
        svc.desconectar()
        self.esperar(svc, "desconectado")
        porta.fechada = False  # mock conserva boot e arquivo após novo open
        svc.conectar("COM77")
        self.esperar(svc, "status")
        recuperado = self.esperar(svc, "ensaio_iniciado")
        self.assertEqual(recuperado["origem"], "STATUS")


if __name__ == "__main__":
    unittest.main()
