"""USB 03: validação do contrato de aquisição e dados exibidos ao vivo.

Não acessa hardware ou Tkinter. O ESP32 é a fonte de verdade; amostras USB
não são cópia íntegra garantida do armazenamento persistente no LittleFS.
"""

import json
import math
from datetime import date

LIMITES = {"nome": 48, "data": 10, "observacoes": 128,
           "celula_id": 32, "perfil_id": 32}


def validar_metadados(metadados):
    """Valida bytes decodificados e envelope serial JSON <= 512 bytes."""
    if not isinstance(metadados, dict) or any(k not in LIMITES for k in metadados):
        raise ValueError("Campos de início inválidos")
    dados = {}
    for chave, limite in LIMITES.items():
        valor = metadados.get(chave, "")
        if not isinstance(valor, str):
            raise ValueError(f"{chave}: texto obrigatório")
        try:
            bruto = valor.encode("utf-8")
        except UnicodeError as erro:
            raise ValueError(f"{chave}: UTF-8 inválido") from erro
        if len(bruto) > limite:
            raise ValueError(f"{chave}: máximo {limite} bytes UTF-8 (recebidos {len(bruto)})")
        if any(ord(c) == 0 or (ord(c) < 32 and (chave != "observacoes" or c not in "\t\r\n")) for c in valor):
            raise ValueError(f"{chave}: contém caracteres de controle proibidos")
        if chave == "data" and valor:
            try:
                if date.fromisoformat(valor).isoformat() != valor:
                    raise ValueError()
            except ValueError as erro:
                raise ValueError("data: informe YYYY-MM-DD válido") from erro
        dados[chave] = valor
    envelope = {"protocolo": 2, "tipo": "comando", "sessao": "0123456789ABCDEF",
                "id": 4294967295, "comando": "INICIAR", **dados}
    if len(json.dumps(envelope, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) > 512:
        raise ValueError("INICIAR excederia 512 bytes na linha serial")
    return dados


def dados_ensaio(status):
    """Extrai retrato consistente de um STATUS real do firmware."""
    if not isinstance(status, dict):
        return None
    aquisicao = status.get("aquisicao")
    ensaio = status.get("ensaio")
    if not isinstance(aquisicao, dict) or not isinstance(ensaio, dict):
        return None
    ident = ensaio.get("id")
    if not isinstance(ident, str) or not ident:
        return None
    if aquisicao.get("ativa") is True and ensaio.get("iniciado") is True:
        return "ativo", ensaio
    if aquisicao.get("preparando") is True:
        return "preparando", ensaio
    if not aquisicao.get("ativa") and not aquisicao.get("preparando") and ensaio.get("resultado") in ("CONCLUIDO", "FALHOU"):
        return "encerrado", ensaio
    return None


def validar_encerramento(ensaio):
    if not isinstance(ensaio, dict):
        return False, "ENSAIO_ENCERRADO sem resumo de ensaio"
    if ensaio.get("resultado") != "CONCLUIDO" or ensaio.get("fechamento_confirmado") is not True:
        return False, f"Resultado={ensaio.get('resultado')}; fechamento={ensaio.get('fechamento_confirmado')}"
    if ensaio.get("iniciado") is not True:
        return False, "Ensaio sem AQUISICAO_INICIADA confirmada"
    if type(ensaio.get("amostras")) is not int or not 1 <= ensaio["amostras"] <= 4294967295:
        return False, "Quantidade de amostras gravadas inválida"
    if type(ensaio.get("duracao_ms")) is not int or not 0 <= ensaio["duracao_ms"] <= 4294967295:
        return False, "Duração do firmware inválida"
    return True, "Fechamento confirmado pelo ESP32"


class AmostrasAoVivo:
    """Deduplica dados de um único ensaio; mantém índices e tempos originais."""

    def __init__(self):
        self.ensaio_id = None
        self.registros = []
        self.indices = set()
        self.ultimo_tempo_ms = 0

    def selecionar(self, ensaio_id):
        if not isinstance(ensaio_id, str) or not ensaio_id:
            raise ValueError("Identificador de ensaio inválido")
        if self.ensaio_id != ensaio_id:
            self.ensaio_id = ensaio_id
            self.registros.clear()
            self.indices.clear()
            self.ultimo_tempo_ms = 0

    def adicionar(self, msg):
        if not isinstance(msg, dict) or msg.get("ensaio_id") != self.ensaio_id:
            return False
        indice, tempo, valor = msg.get("indice"), msg.get("tempo_ms"), msg.get("empuxo_kgf")
        if type(indice) is not int or not 1 <= indice <= 4294967295:
            return False
        if type(tempo) is not int or not 0 <= tempo <= 4294967295:
            return False
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            return False
        try:
            valor = float(valor)
        except (ValueError, OverflowError):
            return False
        if not math.isfinite(valor):
            return False
        if indice in self.indices:
            return False
        self.indices.add(indice)
        self.registros.append((indice, tempo, float(valor)))
        self.ultimo_tempo_ms = max(self.ultimo_tempo_ms, tempo)
        return True

    def pontos_para_grafico(self, max_pontos=1000):
        # Limita o desenho sem alterar as amostras recebidas, nem inventar pontos.
        pontos = sorted(self.registros, key=lambda t: t[0])
        if len(pontos) > max_pontos:
            passo = math.ceil(len(pontos) / max_pontos)
            pontos = pontos[::passo]
            if pontos[-1] != self.registros[-1]:
                pontos.append(self.registros[-1])
        return [(tempo / 1000.0, valor) for _, tempo, valor in pontos]
