"""USB04: ciclo da GUI com porta simulada; nenhum motor/ignição conectado."""
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import main
from comunicacao_usb import ComunicacaoUSB
from test_usb04 import PortaCatalogo


class TestesGuiUSB04(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.p=PortaCatalogo(9)
        self.worker=ComunicacaoUSB(serial_factory=lambda **kw:self.p)
        self.addCleanup(lambda:(self.worker.encerrar(),self.worker.aguardar_termino()))
        for nome, substituto in (("ComunicacaoUSB",lambda:self.worker),
                                 ("listar_portas",lambda:[('COM55','Simulada')])):
            q=patch.object(main,nome,substituto);q.start();self.addCleanup(q.stop)
        self.app=main.BancadaApp(caminho_perfis=Path(t.name)/'perfis.json', caminho_log=Path(t.name)/'erros.jsonl')
        self.addCleanup(lambda:self.app._encerrar() if self.app.winfo_exists() else None)
        self.r=self.app.aba_memoria_real

    def aguardar(self, pred,timeout=4):
        fim=time.monotonic()+timeout
        while time.monotonic()<fim:
            self.app.update()
            if pred():return
            time.sleep(.01)
        self.fail(f'GUI sem evento: {self.r.estado.get()}')

    def conectar(self):
        self.app._conectar_usb()
        self.aguardar(lambda:self.app.usb_pronto)

    def test_catalogo_real_detalhes_recuperacao_tema_exportacao(self):
        self.conectar()
        self.assertIn('disabled',self.app.botao_motor.state())
        self.app.abrir_memoria()
        self.assertEqual(self.app.abas.select(),str(self.app.memoria_container))
        self.assertEqual(self.app.subabas_memoria.select(),str(self.r))
        self.r.listar()
        self.aguardar(lambda:len(self.r.itens)==9 and not self.r.busy)
        self.r.tabela.selection_set('ENS-01')
        self.app.update()
        self.r.consultar_detalhes()
        self.aguardar(lambda:self.r.detalhe is not None and not self.r.busy)
        self.assertEqual(self.r.detalhe['ensaio_id'],'ENS-01')
        self.r.recuperar()
        self.aguardar(lambda:self.r.recuperacao is not None and not self.r.busy)
        self.assertEqual(len(self.r.recuperacao.registros),5)
        self.assertEqual(len(self.r.amostras.get_children()),5)
        self.assertNotIn('disabled',self.r.botao_csv.state())
        self.app.tema.set('claro');self.app.aplicar_tema()
        self.r.consultar_espaco()
        self.aguardar(lambda:'2097152' in self.r.espaco.get() and not self.r.busy)
        comandos=[x['comando'] for x in self.p.tx]
        self.assertIn('LISTAR_ENSAIOS',comandos)
        self.assertIn('LER_AMOSTRAS',comandos)
        self.assertNotIn('EXCLUIR_ENSAIOS',comandos)
        self.assertNotIn('EXCLUIR_TODOS',comandos)

    def test_bloqueio_sem_conexao_e_apos_reconectar(self):
        self.r.listar()
        self.app.update()
        self.assertFalse(self.r.itens)
        self.conectar()
        self.r.listar()
        self.aguardar(lambda:len(self.r.itens)==9 and not self.r.busy)
        self.app._desconectar_usb()
        self.aguardar(lambda:not self.app.usb_pronto)
        self.assertFalse(self.r.itens)
        self.assertIn('disabled',self.r.botao_listar.state())
        self.p.fechada=False
        self.p.session='0A0B0C0D0E0F0001'
        self.app._conectar_usb()
        self.aguardar(lambda:self.app.usb_pronto)
        self.r.listar()
        self.aguardar(lambda:len(self.r.itens)==9 and not self.r.busy)
        self.assertIn('0A0B0C0D0E0F0001',self.app.usb_informacoes.get())

    def test_gui_sem_operacao_motor_e_mantem_demonstracao(self):
        self.conectar()
        self.app._solicitar_inicio_motor()
        self.assertIn('indisponível',self.app.feedback.get())
        self.assertFalse(any(p['comando'].startswith('IGN') for p in self.p.tx))
        self.assertTrue(self.app.aba_memoria.banco.listar())
        self.assertIn('disabled', self.r.botao_recuperar.state())


if __name__=='__main__':unittest.main()
