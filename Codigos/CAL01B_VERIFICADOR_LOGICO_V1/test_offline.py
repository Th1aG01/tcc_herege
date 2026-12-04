"""Testes puramente simulados; nenhum acesso a ESP32 ou serial fisica."""
import json
import unittest
from verificar_littlefs_r1 import ClienteUSB, executar_auditoria, FalhaValidacao, REFERENCIA

ARQUIVOS = [
    ("164EF9213FE44829-1", "concluido", 122, 8256),
    ("2ED5B103B2B14804-1", "concluido", 29, 2304),
    ("307EBCE0E5C7CE3F-1", "concluido", 117, 7936),
    ("307EBCE0E5C7CE3F-2", "concluido", 21, 1792),
    ("307EBCE0E5C7CE3F-3", "concluido", 75, 5248),
    ("5E283A11B62EEB58-1", "concluido", 162, 10816),
    ("778D1746CF2931CC-1", "concluido", 297, 19456),
    ("94C4592094DFE137-1", "concluido", 610, 39488),
    ("94C4592094DFE137-2", "concluido", 331, 21632),
    ("94C4592094DFE137-3", "concluido", 1320, 84928),
    ("A673A584CE41C5A7-1", "concluido", 278, 18240),
    ("FAA032865CC95E9F-1", "incompleto", 90, 6152),
    ("LEGADO_ENSAIO_BIN", "legado", 0, 11592),
]
assert sum(x[2] for x in ARQUIVOS) == REFERENCIA["amostras"]
assert sum(x[3] for x in ARQUIVOS) == REFERENCIA["bytes"]


class SerialMock:
    def __init__(self, falha_amostra=False):
        self.fila=[]
        self.falha_amostra=falha_amostra
        self.sessao="0123456789ABCDEF"
        self.pedidos=[]
    def write(self, data):
        p=json.loads(data)
        self.pedidos.append(p)
        base={"protocolo":2,"tipo":"resposta", "id":p["id"], "sessao":self.sessao,"ok":True,"fase":"concluido","comando":p["comando"]}
        cmd=p["comando"]
        if cmd=="IDENTIFICAR":
            base.update(firmware="0.17.1",formato_gravacao=3,maior_id=8)
        elif cmd=="STATUS":
            base.update(estado="OCIOSO",aquisicao={"ativa":False,"preparando":False},
                        armazenamento={"pronto":True},radio={"tx":False},catalogo={"ocupado":False})
        elif cmd=="ESPACO":
            base.update(backend="LittleFS_interno", total_bytes=1441792,usado_bytes=413696,catalogo_revisao=1)
        elif cmd=="LISTAR_ENSAIOS":
            apos=p.get("apos","")
            itens=[r for r in ARQUIVOS if r[0]>apos][:4]
            summaries=[{"ensaio_id":eid,"condicao":c,"amostras_disponiveis":n,"bytes":b,
                        "em_uso":False,"formato":0 if c=="legado" else 3,"nome":""} for eid,c,n,b in itens]
            aceite=dict(base, fase="aceito")
            evento={"tipo":"evento","id":p["id"],"sessao":self.sessao,"codigo":"LISTA_ENSAIOS",
                    "fase":"concluido","catalogo_revisao":1,"apos":apos,
                    "mais":bool([r for r in ARQUIVOS if r[0]>(itens[-1][0] if itens else apos)]),
                    "proximo":itens[-1][0] if itens else apos, "ensaios":summaries}
            self.fila.extend([aceite,evento])
            return len(data)
        elif cmd=="CONSULTAR_ENSAIO":
            eid=p["ensaio_id"]
            _,c,n,b=next(x for x in ARQUIVOS if x[0]==eid)
            info={"ensaio_id":eid,"formato":0 if c=="legado" else 3,"condicao":c,
                  "bytes":b,"amostras_disponiveis":n,"em_uso":False,"nome":"",
                  "leitura_suportada": c!="legado", "diagnostico":"SEM_FECHAMENTO_VALIDO" if c=="incompleto" else "OK",
                  "fechamento_confirmado": c=="concluido",
                  "amostras_confirmadas_no_fim": n if c=="concluido" else None}
            base["ensaio"]=info
        elif cmd=="LER_AMOSTRAS":
            eid=p["ensaio_id"]
            _,c,total,_=next(x for x in ARQUIVOS if x[0]==eid)
            inicio=p["inicio"]
            limite=p["limite"]
            amostras=[]
            for idx in range(inicio,min(inicio+limite,total+1)):
                valida=not (self.falha_amostra and eid==REFERENCIA["registro_incompleto"] and idx==5)
                amostras.append({"indice":idx,"valida":valida,"tempo_ms":(idx-1)*94,"empuxo_kgf":41480+idx})
            base.update(ensaio_id=eid,bloco_id=f"{eid}:{inicio}:{limite}", inicio=inicio,
                        condicao=c, total_disponivel=total,amostras=amostras,quantidade=len(amostras),
                        proximo=inicio+len(amostras),fim=inicio+len(amostras)>total,
                        erros=sum(not x["valida"] for x in amostras))
        else:
            raise AssertionError("Nao permitido")
        self.fila.append(base)
        return len(data)
    def readline(self):
        if not self.fila:
            return b""
        return json.dumps(self.fila.pop(0)).encode()+b"\n"
    def flush(self):
        pass


class TestarLeituras(unittest.TestCase):
    def test_incompleto_90(self):
        mock=SerialMock()
        r=executar_auditoria(ClienteUSB(mock),"incompleto")
        self.assertEqual(len(r["detalhes_verificados"]),1)
        self.assertEqual(r["detalhes_verificados"][0]["amostras_verificadas"],90)
        self.assertEqual(r["totais"]["registros"],13)
        self.assertEqual(r["totais"]["amostras"],3452)
    def test_todos_com_legado(self):
        mock=SerialMock()
        r=executar_auditoria(ClienteUSB(mock),"todos")
        self.assertEqual(sum(x["amostras_verificadas"] for x in r["detalhes_verificados"]),3452)
        self.assertEqual(r["detalhes_verificados"][-1]["classificacao"],"NAO_VERIFICAVEL")
    def test_interrompe_crc_invalido(self):
        mock=SerialMock(falha_amostra=True)
        with self.assertRaisesRegex(FalhaValidacao, "erro de leitura/CRC"):
            executar_auditoria(ClienteUSB(mock),"incompleto")
    def test_lista_comandos_permitida(self):
        from verificar_littlefs_r1 import PERMITIDOS
        self.assertEqual(PERMITIDOS,{"IDENTIFICAR","STATUS","ESPACO","LISTAR_ENSAIOS","CONSULTAR_ENSAIO","LER_AMOSTRAS"})


if __name__=="__main__":
    unittest.main()
