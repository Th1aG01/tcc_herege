"""Executa simulacoes nativas; nao usa uma placa ESP32 ou portas seriais."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
CASES = ['identidade', 'fragmentos', 'antigos', 'malformados', 'lixo_apos_json', 'duplicadas', 'timeout_rx', 'limite_rx', 'nul_controle', 'crlf_burst', 'sessao_errada', 'esquema', 'dedup_inicio', 'conflito', 'expirado', 'pendente_retido', 'dedup_alternar', 'dedup_erro', 'status_snapshot', 'envio_conclusao', 'cancelamento', 'falha_envio', 'timeout_radio', 'falha_sensor', 'falha_flash', 'sem_lora', 'sem_flash', 'sem_hx', 'boot_responsivo', 'backpressure', 'controle_congestionado', 'amostra', 'configuracao', 'permutacao', 'fuzz', 'cal_padrao','cal_configurar','cal_um_explicito','cal_sinais_formula','cal_invalidos','cal_extremos_finitos','cal_offset_unidade','cal_dedup_parametro','cal_bloqueio_aquisicao','cal_tara_assincrona','cal_tara_repetida','cal_tara_sem_duplo_zero','cal_tara_ausente','cal_tara_parcial','cal_tara_bloqueia_config','cal_recuperar_sensor','cal_envio_tara','cal_fragmentos','cal_boot_ausente','cal_status_tamanho']

CASES += ['aq_inicio_real', 'aq_ids_distintos', 'aq_mesma_medicao', 'aq_frequencias_independentes', 'aq_nao_reenvia_ultima', 'aq_finalizacao', 'aq_espera_timeout', 'aq_cancelar_preparacao', 'aq_flash_sem_espaco', 'aq_cabecalho_falha', 'aq_amostra_parcial', 'aq_rodape_falha', 'aq_flush_falha', 'aq_sensor_registro_falho', 'aq_reconectar', 'aq_recuperacao_boot', 'aq_arquivo_antigo', 'aq_espaco_esgota', 'aq_corrupcao_amostra', 'aq_limites_json']

CASES += ['aq_radio_falha_continua','aq_falha_reabertura','aq_sensor_antigo_inicio']

CASES += ['ar_multiplos', 'ar_metadados', 'ar_campos_invalidos', 'ar_dedup_metadados', 'ar_paginacao', 'ar_pagina_revisao', 'ar_listar_adquirindo', 'ar_blocos', 'ar_blocos_dedup', 'ar_recuperar_incompleto', 'ar_crc_amostra', 'ar_crc_cabecalho', 'ar_crc_rodape', 'ar_excluir_selecionados', 'ar_protecao_gravacao', 'ar_protecao_transmissao', 'ar_excluir_todos', 'ar_excluir_todos_protegido', 'ar_excluir_todos_sem_confirmar', 'ar_exclusao_falha', 'ar_espaco', 'ar_sem_espaco_preserva', 'ar_falha_novo_preserva', 'ar_montagem_sem_formatar', 'ar_legado', 'ar_formato_futuro', 'ar_ids_inseguros', 'ar_catalogo_backpressure', 'ar_metadados_maximos', 'ar_colisao_ids', 'ar_reboot_gravar', 'ar_reboot_ler']

CASES += ['ar_falha_listagem','ar_falha_abrir_detalhes','ar_diretorio_falha','ar_limites_parametros','ar_limites_respostas']

CASES += ['ar_protecao_ultimo_pacote','ar_protecao_pacote_ao_vivo']

CASES += ['ar_nomes_paginados']

CASES += ['lr_formato_integridade', 'lr_local_nao_confirmado', 'lr_sem_receptor', 'lr_reenvio_timeout', 'lr_pedir_atual', 'lr_reparo_metadados_dados', 'lr_controles_invalidos', 'lr_cancelar_fases', 'lr_consultar_ids_dedup', 'lr_ids_obrigatorios', 'lr_operacoes_concorrentes', 'lr_radio_ocupado', 'lr_corrupcao_previa', 'lr_falhas_preparo_tx', 'lr_limites_tempo_reparos', 'lr_usb_ausente', 'lr_tamanho_status', 'lr_confirmacao_antiga', 'lr_dedup_parametros']

CASES += ['lr_fragmento_final','lr_reenvio_dados','lr_falha_leitura_dados','lr_ruido_nao_estende_prazo']

# CAL 01B: serie sintetica de leituras e fluxos USB sem hardware fisico.
CASES += ['hx_5', 'hx_12', 'hx_32', 'hx_padrao', 'hx_assinados', 'hx_limites_adc', 'hx_saturacao', 'hx_preserva_tara', 'hx_leitura_unica', 'hx_rejeita_ensaio', 'hx_rejeita_tara', 'hx_rejeita_radio', 'hx_rejeita_catalogo', 'hx_rejeita_tx', 'hx_bloqueia_operacoes', 'hx_consultas', 'hx_cancelar', 'hx_cancelar_errado', 'hx_cancelar_inativa', 'hx_timeout', 'hx_sensor_timeout', 'hx_sensor_indisponivel', 'hx_replay', 'hx_id_conflito', 'hx_expirado', 'hx_parametros', 'hx_sessao', 'hx_status_tamanho', 'hx_terminal_tamanho', 'hx_fila_bloqueada', 'hx_sem_flash', 'hx_duas_coletas', 'hx_erro_parametro_id']

env = os.environ.copy()
disk = tempfile.TemporaryDirectory(prefix="bancada_v017_")
env["TESTE_DISCO"] = str(Path(disk.name) / "littlefs.bin")
# O ambiente de execucao usa ptrace, que impede o LeakSanitizer.
# AddressSanitizer e UndefinedBehaviorSanitizer continuam ativos.
env['ASAN_OPTIONS'] = 'detect_leaks=0:halt_on_error=1'
env['UBSAN_OPTIONS'] = 'halt_on_error=1'
reports = []
for case in CASES:
    result = subprocess.run([str(ROOT / 'test_firmware'), case],
                            capture_output=True, text=True, env=env)
    reports.append({'cenario': case, 'exit_code': result.returncode,
                    'saida': result.stderr.strip()})
    print(case, 'OK' if result.returncode == 0 else result.stderr)
    (ROOT / (case + '.jsonl')).write_text(result.stdout, encoding='utf-8')
(ROOT / 'resultados.json').write_text(
    json.dumps(reports, ensure_ascii=False, indent=2), encoding='utf-8')
passed = sum(report['exit_code'] == 0 for report in reports)
print(f'TOTAL {passed}/{len(reports)}')
raise SystemExit(0 if passed == len(reports) else 1)
