"""Regras da GUI e do worker para os retratos BT/1 publicados pela R1."""
import re

ATIVOS = {"VALIDANDO", "PREPARANDO", "AGENDADA", "TRANSMITINDO",
          "AGUARDANDO_ACK", "AGUARDANDO_CONFIRMACAO_FINAL"}
TERMINAIS = {"ENVIO_CONFIRMADO", "ENVIO_SEM_CONFIRMACAO", "ENVIO_CANCELADO",
             "ENVIO_INTERROMPIDO", "ENVIO_PRAZO_TOTAL", "FLASH_AMOSTRA_INVALIDA",
             "FLASH_LEITURA", "LORA_ENVIO"}


def radio_livre(status):
    radio = (status or {}).get("radio", {})
    return (isinstance(radio, dict) and (status or {}).get("estado") == "OCIOSO" and radio.get("pronto") is True
            and radio.get("envio_gravado") is False and radio.get("tx") is False)


def elegivel(item):
    return (item is not None and item.get("formato") == 3
            and item.get("condicao") == "concluido" and item.get("em_uso") is False)


def retrato_valido(t, sessao):
    if not isinstance(t, dict):
        return False
    estado = t.get("estado")
    if not isinstance(estado, str) or estado not in ATIVOS | TERMINAIS:
        return False
    if not re.fullmatch(re.escape(sessao) + r"-T[1-9][0-9]{0,9}", str(t.get("id", ""))):
        return False
    if not isinstance(t.get("ensaio_id"), str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,31}", t["ensaio_id"]):
        return False
    for campo in ("solicitacao_id", "amostras_total", "amostras_em_blocos_ack",
                  "blocos_ack", "blocos_total", "quadros_tx", "retransmissoes"):
        if type(t.get(campo)) is not int or not 0 <= t[campo] <= 0xffffffff:
            return False
    if not (t["solicitacao_id"] and 0 < t["blocos_total"] and t["blocos_ack"] <= t["blocos_total"]
            and t["amostras_em_blocos_ack"] <= t["amostras_total"]):
        return False
    if (t.get("ativa") is not (estado in ATIVOS)
            or type(t.get("envio_local_concluido")) is not bool
            or t.get("recebimento_confirmado") is not (estado == "ENVIO_CONFIRMADO")):
        return False
    return (not t["recebimento_confirmado"] or
            (t["envio_local_concluido"] and t["blocos_ack"] == t["blocos_total"]))


def texto_transferencia(t):
    estado = t["estado"]
    if estado == "ENVIO_CONFIRMADO":
        descricao = "Recepção integral confirmada pelo receptor"
    elif estado == "ENVIO_SEM_CONFIRMACAO":
        descricao = "Recepção integral sem confirmação"
    elif t["envio_local_concluido"] and t["ativa"]:
        descricao = "Envio local concluído · aguardando confirmação integral"
    else:
        descricao = estado
    return (f"{t['ensaio_id']} · {descricao} · {t['blocos_ack']}/{t['blocos_total']} blocos ACK"
            f" · {t['amostras_em_blocos_ack']}/{t['amostras_total']} amostras em blocos ACK")
