"""USB04: testes de catálogo, blocos CRC, worker e persistência não destrutiva (mock)."""
import csv
import json
import math
import tempfile
import time
import unittest
from pathlib import Path
from queue import Empty
from unittest.mock import patch

from catalogo_usb import CatalogoPaginado, ErroCatalogo, Recuperacao, exportar_csv, exportar_json
from comunicacao_usb import ComunicacaoUSB
from test_usb03 import PortaEnsaio


def detalhe(ident, n=5, condicao="concluido", suportado=True):
    return dict(ensaio_id=ident, formato=3 if suportado else 2, condicao=condicao,
                em_uso=False, bytes=392+n*64+56, nome="Exemplo", amostras_disponiveis=n,
                leitura_suportada=suportado, fechamento_confirmado=condicao == "concluido",
                integridade_amostras="verificada_por_bloco", duracao_ms=n*100 if condicao == "concluido" else None,
                duracao_observada_ms=(n-1)*100 if n else None,
                amostras_confirmadas_no_fim=n if condicao == "concluido" else None,
                coeficiente=1, data="2026-11-17", observacoes="teste provisório", motivo="")


def bloco(ident, inicio, total, *, corruptos=(), limite=4):
    lista=[]
    for i in range(inicio, min(inicio+limite,total+1)):
        lista.append(dict(indice=i, valida=False, codigo="FLASH_AMOSTRA_INVALIDA", origem="Flash",
                          descricao="CRC inválido") if i in corruptos else
                     dict(indice=i, valida=True, tempo_ms=(i-1)*100, empuxo_kgf=float(i)))
    return dict(comando="LER_AMOSTRAS", ok=True, fase="concluido", ensaio_id=ident,
                bloco_id=f"{ident}:{inicio}:{limite}", inicio=inicio, limite=limite,
                condicao="concluido", total_disponivel=total, amostras=lista,
                quantidade=len(lista), proximo=inicio+len(lista), fim=inicio+len(lista)>total,
                erros=sum(not a["valida"] for a in lista))


class PortaCatalogo(PortaEnsaio):
    def __init__(self, n=9, corruptos=(), **kw):
        super().__init__(**kw)
        self.ids=[f"ENS-{i:02d}" for i in range(1, n+1)]
        self.registros={k: detalhe(k, 5 if i%2==0 else 4) for i,k in enumerate(self.ids)}
        self.corruptos=set(corruptos)
        self.revisao=15
        self.omitir_catalogo=False
        self.legado=False
        self.rejeitar_bloco=False
        self.revisao_mudar=False
        self.bloqueio=False
        self.falha_listagem=False
        self.sem_bloco=False
        self.enviados=[]

    def write(self, dados):
        pedido=json.loads(dados)
        cmd=pedido["comando"]
        if cmd not in {"ESPACO","LISTAR_ENSAIOS","CONSULTAR_ENSAIO","LER_AMOSTRAS"}:
            return super().write(dados)
        self.tx.append(pedido)
        self.maior_id=max(self.maior_id,pedido['id'])
        if pedido.get("sessao") != self.session:
            self._emitir(self._mensagem("erro", pedido, ok=False, codigo="SESSAO_INVALIDA", descricao="Sessão inválida"))
            return len(dados)
        if cmd == "ESPACO":
            self._emitir(self._mensagem("resposta",pedido,ok=True,fase="concluido",backend="LittleFS_interno",
                         total_bytes=2097152,usado_bytes=15000,livre_bytes=2082152,reserva_bytes=8192,catalogo_revisao=self.revisao))
        elif cmd == "LISTAR_ENSAIOS":
            if self.omitir_catalogo:
                return len(dados)
            if self.revisao_mudar and pedido.get("revisao"):
                self.revisao_mudar=False
                self.revisao+=1
            if pedido.get('revisao') and pedido['revisao'] != self.revisao:
                self._emitir(self._mensagem("erro",pedido,codigo="CATALOGO_ALTERADO",descricao="Alterado"))
                return len(dados)
            self._emitir(self._mensagem("resposta",pedido,ok=True,fase="aceito"))
            if self.falha_listagem:
                self._emitir(dict(protocolo=2,tipo="evento",sessao=self.session,id=pedido['id'],fase="falhou",codigo="FLASH_LISTAGEM",descricao="Falha"))
                return len(dados)
            apos=pedido.get('apos','')
            pagina=[k for k in self.ids if k > apos][:4]
            self._emitir(dict(protocolo=2,tipo="evento",sessao=self.session,id=pedido['id'],fase="concluido",
                              codigo="LISTA_ENSAIOS", catalogo_revisao=self.revisao,apos=apos,proximo=pagina[-1] if pagina else apos,
                              mais=len([k for k in self.ids if k>apos])>len(pagina),
                              ensaios=[{k:v for k,v in self.registros[i].items() if k in
                                          ('ensaio_id','formato','condicao','em_uso','bytes','nome','amostras_disponiveis')} for i in pagina]))
        elif cmd == "CONSULTAR_ENSAIO":
            ident=pedido["ensaio_id"]
            if ident not in self.registros:
                self._emitir(self._mensagem("erro",pedido,codigo="ENSAIO_INDISPONIVEL",descricao="Não encontrado"))
            else:
                self._emitir(self._mensagem("resposta",pedido,ok=True,fase="concluido",ensaio=self.registros[ident]))
        elif cmd == "LER_AMOSTRAS":
            if self.sem_bloco:
                return len(dados)
            if self.rejeitar_bloco:
                self._emitir(self._mensagem("erro",pedido,codigo="ENSAIO_PROTEGIDO",descricao="Em uso"))
            else:
                ident=pedido['ensaio_id']
                d=self.registros[ident]
                b=bloco(ident, pedido['inicio'],d['amostras_disponiveis'],corruptos=self.corruptos)
                b.pop('limite',None)
                self._emitir(self._mensagem("resposta",pedido,**{k:v for k,v in b.items() if k!='comando'}))
        return len(dados)


class TestesValidacaoUSB04(unittest.TestCase):
    def test_blocos_varios_tamanhos_sem_lacunas(self):
        for n in (0,1,4,5,8,9,297):
            with self.subTest(n=n):
                r=Recuperacao(detalhe('E-1',n))
                while not r.concluida:
                    r.incorporar(bloco('E-1',r.proximo,n))
                self.assertEqual([i['indice'] for i in r.registros],list(range(1,n+1)))
                self.assertEqual(r.dados()['slots_recuperados'],n)

    def test_crc_falho_e_exportacao_preservam_slot(self):
        r=Recuperacao(detalhe('E-1',5))
        r.incorporar(bloco('E-1',1,5,corruptos=(2,5)))
        r.incorporar(bloco('E-1',5,5,corruptos=(2,5)))
        self.assertEqual(r.invalidos,2)
        self.assertNotIn('empuxo_kgf',r.registros[1])
        with tempfile.TemporaryDirectory() as tmp:
            j=Path(tmp)/'hist.json';c=Path(tmp)/'hist.csv'
            exportar_json(r,j);exportar_csv(r,c)
            d=json.loads(j.read_text(encoding='utf8'))
            self.assertEqual(d['slots_invalidos'],2)
            self.assertIsNone(d['amostras'][1].get('tempo_ms'))
            with c.open(encoding='utf-8-sig',newline='') as f:
                linhas=list(csv.DictReader(f,delimiter=';'))
            self.assertEqual(len(linhas),5)
            self.assertEqual(linhas[1]['empuxo_kgf'],'')

    def test_rejeitar_blocos_inconsistentes(self):
        exemplos=[lambda b: b.update(bloco_id='errado'),
                  lambda b: b['amostras'][0].update(indice=2),
                  lambda b: b.update(proximo=6),
                  lambda b: b.update(erros=1),
                  lambda b: b.update(total_disponivel=40),
                  lambda b: b.update(quantidade=3),
                  lambda b: b.update(fim=True),
                  lambda b: b['amostras'][1].update(empuxo_kgf=math.nan),
                  lambda b: b['amostras'].append(b['amostras'][-1])]
        for mudar in exemplos:
            with self.subTest(alteracao=mudar):
                r=Recuperacao(detalhe('E-1',5))
                b=bloco('E-1',1,5);mudar(b)
                with self.assertRaises(ErroCatalogo):r.incorporar(b)
                self.assertEqual(r.registros,[])

    def test_incompleto_recupera_sem_inventar_fechamento(self):
        d=detalhe('E-1',2,condicao='incompleto')
        r=Recuperacao(d)
        b=bloco('E-1',1,2);b['condicao']='incompleto'
        r.incorporar(b)
        self.assertFalse(r.dados()['metadados']['fechamento_confirmado'])

    def test_legado_nao_suportado_e_arquivo_ativo_nao_abrir(self):
        for cond in ('legado','nao_suportado','em_andamento','indisponivel'):
            with self.assertRaises(ErroCatalogo):Recuperacao(detalhe('E-1',10,condicao=cond,suportado=False))

    def test_paginas_revisao_ordenacao_duplicatas(self):
        c=CatalogoPaginado()
        def ev(apos,ids,rev=5,mais=True):
            return dict(codigo='LISTA_ENSAIOS',fase='concluido',apos=apos,proximo=ids[-1] if ids else apos,
                        catalogo_revisao=rev,mais=mais,ensaios=[{k:v for k,v in detalhe(i,1).items() if k in
                          ('ensaio_id','formato','condicao','em_uso','bytes','nome','amostras_disponiveis')} for i in ids])
        self.assertTrue(c.incorporar(ev('', ['E-1','E-2'])))
        with self.assertRaises(ErroCatalogo):c.incorporar(ev('E-2',['E-3'],rev=6))
        with self.assertRaises(ErroCatalogo):c.incorporar(ev('E-2',['E-2']))
        self.assertFalse(c.incorporar(ev('E-2',['E-3'],mais=False)))
        self.assertEqual(len(c.itens),3)


class TestesWorkerUSB04(unittest.TestCase):
    def esperar(self,svc,tipo,timeout=3):
        fim=time.monotonic()+timeout
        while time.monotonic()<fim:
            try:e=svc.eventos.get(timeout=.05)
            except Empty:continue
            if e['tipo']==tipo:return e
        self.fail(f'Não chegou {tipo}')

    def criar(self,porta):
        svc=ComunicacaoUSB(serial_factory=lambda **kw:porta)
        self.addCleanup(lambda: (svc.encerrar(),svc.aguardar_termino()))
        svc.conectar('COM55');self.esperar(svc,'status')
        return svc

    def test_catalogo_paginas_espaco_id_crescente_sem_exclusao(self):
        p=PortaCatalogo(9);svc=self.criar(p)
        svc.listar_ensaios()
        result=self.esperar(svc,'catalogo_lista')
        self.assertEqual(len(result['itens']),9)
        self.assertEqual([x['ensaio_id'] for x in result['itens']],p.ids)
        consultas=[x for x in p.tx if x['comando']=='LISTAR_ENSAIOS']
        self.assertEqual(len(consultas),3)
        self.assertEqual(consultas[1]['apos'],p.ids[3])
        self.assertEqual(consultas[1]['revisao'],15)
        svc.consultar_espaco()
        self.assertEqual(self.esperar(svc,'catalogo_espaco')['espaco']['total_bytes'],2097152)
        pedidos=[x for x in p.tx if x['comando'] != 'IDENTIFICAR']
        self.assertEqual([v['id'] for v in pedidos], sorted({v['id'] for v in pedidos}))
        self.assertFalse(any(x['comando'].startswith('EXCLUIR') for x in p.tx))

    def test_worker_recupera_blocos_e_preserva_crc_reportado(self):
        p=PortaCatalogo(1,corruptos=(3,));svc=self.criar(p)
        svc.recuperar_ensaio('ENS-01')
        e=self.esperar(svc,'recuperacao_concluida')
        r=e['recuperacao']
        self.assertTrue(r.concluida)
        self.assertEqual(len(r.registros),5)
        self.assertEqual(r.invalidos,1)
        leitura=[x for x in p.tx if x['comando']=='LER_AMOSTRAS']
        self.assertEqual([x['inicio'] for x in leitura],[1,5])
        self.assertEqual([x['limite'] for x in leitura],[4,4])

    def test_revisao_alterada_reinicia_paginas_uma_vez(self):
        p=PortaCatalogo(6);p.revisao_mudar=True;svc=self.criar(p)
        svc.listar_ensaios()
        result=self.esperar(svc,'catalogo_lista')
        self.assertEqual(len(result['itens']),6)
        self.assertEqual(result['revisao'],16)
        self.assertGreaterEqual(len([x for x in p.tx if x['comando']=='LISTAR_ENSAIOS']),4)

    def test_erro_catalogo_e_legado_preservado(self):
        p=PortaCatalogo(1);p.registros['ENS-01']=detalhe('ENS-01',4,condicao='legado',suportado=False)
        svc=self.criar(p);svc.recuperar_ensaio('ENS-01')
        erro=self.esperar(svc,'catalogo_falha')
        self.assertIn('leitura',erro['motivo'])
        self.assertFalse(any(x['comando']=='LER_AMOSTRAS' for x in p.tx))

    def test_falha_listagem_nao_publica_catalogo_parcial(self):
        p=PortaCatalogo(5);p.falha_listagem=True
        svc=self.criar(p);svc.listar_ensaios()
        self.esperar(svc,'catalogo_falha')
        self.assertFalse(any(x['tipo']=='catalogo_lista' for x in self.eventos_restantes(svc)))

    def eventos_restantes(self, svc):
        arr=[]
        while not svc.eventos.empty():arr.append(svc.eventos.get_nowait())
        return arr

    def test_timeout_retransmite_mesmo_id_e_cancela_recuperacao(self):
        p=PortaCatalogo(1);p.sem_bloco=True
        with patch('comunicacao_usb.TIMEOUT_CATALOGO',.12):
            svc=self.criar(p);svc.recuperar_ensaio('ENS-01')
            e=self.esperar(svc,'catalogo_falha',timeout=3)
            self.assertIn('Timeout',e['motivo'])
            b=[x for x in p.tx if x['comando']=='LER_AMOSTRAS']
            self.assertEqual(len(b),2)
            self.assertEqual(b[0],b[1])

    def test_perda_usb_interrompe_recuperacao_sem_excluir(self):
        p=PortaCatalogo(1);p.sem_bloco=True
        svc=self.criar(p);svc.recuperar_ensaio('ENS-01')
        self.esperar(svc,'catalogo_detalhes')
        svc.desconectar()
        e=self.esperar(svc,'catalogo_falha')
        self.assertIn('interrompida',e['motivo'].lower())
        self.assertFalse(any(x['comando'].startswith('EXCLUIR') for x in p.tx))

    def test_esp_busy_durante_aquisicao_recusa_catalogo(self):
        p=PortaCatalogo(1);p.ensaio_ativo=True;p.iniciado=True
        svc=self.criar(p);svc.listar_ensaios()
        e=self.esperar(svc,'catalogo_falha')
        self.assertIn('ocioso',e['motivo'].lower())
        self.assertFalse(any(x['comando']=='LISTAR_ENSAIOS' for x in p.tx))


if __name__=='__main__':unittest.main()
