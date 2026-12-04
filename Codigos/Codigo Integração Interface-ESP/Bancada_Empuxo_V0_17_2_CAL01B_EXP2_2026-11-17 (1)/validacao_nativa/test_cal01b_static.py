"""Verificacoes ESTATICAS da extensao: nao substituem execucao C++ nem validacao fisica."""
import ast
import hashlib
import json
from pathlib import Path
import re
import unittest
import zipfile

ROOT = Path(__file__).resolve().parent.parent
BASE = Path('/mnt/data/Bancada_Empuxo_V0_17_R1_Correcao_Fechamento_LittleFS(6).zip')
# Para reproduzir fora deste ambiente: informar caminho do ZIP R1.
import os
BASE = Path(os.environ.get('CAL01B_R1_ZIP', str(BASE)))
INO = (ROOT / 'Bancada_Empuxo_V0_17' / 'Bancada_Empuxo_V0_17.ino').read_text()
RUNNER = (ROOT / 'validacao_nativa' / 'run_tests.py').read_text()
NEW = ROOT / 'Bancada_Empuxo_V0_17'


def content_original(nome):
    with zipfile.ZipFile(BASE) as z:
        return z.read(nome)


class EstaticosCAL01B(unittest.TestCase):
    def test_zip_origem_hash_conferido(self):
        h = hashlib.sha256(BASE.read_bytes()).hexdigest()
        self.assertEqual(h, '0c077d4e5c61982fb58cc73fb96214bb412a03a6369b5f125acaa7f404a4b3af')

    def test_cabecalhos_armazenamento_radio_imutaveis(self):
        for fn in ('Armazenamento.h', 'ComandosArmazenamento.h', 'TransferenciaLoRa.h'):
            self.assertEqual((NEW / fn).read_bytes(), content_original('Bancada_Empuxo_V0_17/' + fn))

    def test_protocolo_lora_documento_imutavel(self):
        self.assertEqual((ROOT / 'PROTOCOLO_LORA.md').read_bytes(), content_original('PROTOCOLO_LORA.md'))

    def test_formato_documento_imutavel(self):
        self.assertEqual((ROOT / 'FORMATO_E_RECUPERACAO.md').read_bytes(), content_original('FORMATO_E_RECUPERACAO.md'))

    def test_versao_experimental_e_protocolo(self):
        self.assertIn('0.17.2-CAL01B-EXP2', INO)
        self.assertIn('const int VERSAO_PROTOCOLO = 2;', INO)

    def test_pinos_inalterados(self):
        antigo = content_original('Bancada_Empuxo_V0_17/Bancada_Empuxo_V0_17.ino').decode()
        for nome in ('PINO_DT','PINO_SCK','LORA_CS','LORA_RST','LORA_DIO0','LED_EXEC','LED_LORA'):
            p = rf'const int {nome} = \d+;'
            self.assertEqual(re.findall(p, antigo), re.findall(p, INO))

    def test_comandos_exatamente_os_autorizados(self):
        self.assertIn('COLETAR_HX711_BRUTO', INO)
        self.assertIn('CANCELAR_COLETA_HX711', INO)
        self.assertIn('if (coletaHX.ativo &&', INO)

    def test_quantidade_limites_tempo(self):
        self.assertIn('COLETA_MIN = 5, COLETA_MAX = 32, COLETA_PADRAO = 12;', INO)
        self.assertIn('TIMEOUT_COLETA_MS = 8000;', INO)
        self.assertIn('bruto < -8388608L || bruto > 8388607L', INO)

    def test_apenas_um_ramo_consume_conversao(self):
        original = content_original('Bancada_Empuxo_V0_17/Bancada_Empuxo_V0_17.ino').decode()
        self.assertEqual(INO.count('celula.read()'), original.count('celula.read()') + 1)
        self.assertEqual(INO.count('celula.get_value()'), original.count('celula.get_value()'))
        self.assertIn('if (coletaHX.ativo) {\n      // O mesmo ponto do loop', INO)
        self.assertIn('} else {\n      // get_value ja subtrai OFFSET.', INO)

    def test_sem_persistencia_nas_novas_rotinas(self):
        trecho = INO[INO.index('void concluirColetaHX('):INO.index('void emitirErro(')]
        self.assertNotIn('LittleFS.', trecho)
        self.assertNotIn('arquivoEnsaio.', trecho)
        trecho = INO[INO.index('bool iniciarColetaHX('):INO.index('bool textoValido(')]
        self.assertNotIn('LittleFS.', trecho)
        self.assertNotIn('celula.set_offset(', trecho)

    def test_retentativa_e_identidade(self):
        self.assertIn('coletaHX.terminalAguardando', INO)
        self.assertIn('"quantidade","coleta_id"', INO)
        self.assertIn('registros[r].conclusao', INO)
        self.assertIn('ID_CONFLITO', INO)

    def test_captura_nao_emite_amostra_de_ensaio(self):
        trecho = INO[INO.index('void concluirColetaHX('):INO.index('void emitirErro(')]
        self.assertNotIn('"amostra"', trecho)
        self.assertIn('"evento"', trecho)

    def test_limite_json_ilustrativo(self):
        payload = {'protocolo':2,'tipo':'evento','sessao':'0123456789ABCDEF',
                   'ms':4294967295,'id':4294967295,
                   'codigo':'COLETA_HX711_CONCLUIDA','fase':'concluido',
                   'origem':'HX711','unidade':'contagens',
                   'quantidade':32,'solicitadas':32,'duracao_ms':4294967295,
                   'leituras_brutas':[-8388608]*32,
                   'tempos_ms':[4294967295]*32}
        b = json.dumps(payload, separators=(',',':')).encode()
        self.assertLess(len(b), 1536)
        print('Exemplo JSON Python maximo:', len(b), 'bytes (NAO ArduinoJson)')

    def test_testes_legados_preservados(self):
        codigo = content_original('validacao_nativa/run_tests.py').decode()
        def cases(src):
            arvore = ast.parse(src)
            out=[]
            for x in arvore.body:
                if isinstance(x, ast.Assign) and any(isinstance(y, ast.Name) and y.id=='CASES' for y in x.targets):
                    out=ast.literal_eval(x.value)
                elif isinstance(x, ast.AugAssign) and isinstance(x.target, ast.Name) and x.target.id=='CASES':
                    out += ast.literal_eval(x.value)
            return out
        antes, depois = cases(codigo), cases(RUNNER)
        self.assertEqual(len(antes), 141)
        self.assertTrue(set(antes).issubset(set(depois)))
        self.assertEqual(len(depois), 174)
        self.assertEqual(len(set(depois)), 174)

    def test_protecao_retencao_terminais(self):
        self.assertIn('registros[r].pendente = coletaHX.terminalAguardando;', INO)
        self.assertIn('coletaHX.ativo || coletaHX.terminalAguardando', INO)
        self.assertIn('if (espacoTX() < strlen(registros[r].conclusao) + 1) return;', INO)

if __name__ == '__main__':
    unittest.main(verbosity=2)
