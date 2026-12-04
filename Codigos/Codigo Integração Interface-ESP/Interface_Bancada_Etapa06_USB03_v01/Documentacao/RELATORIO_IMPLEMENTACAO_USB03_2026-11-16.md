# RELATÓRIO — USB 03: Aquisição real (implementação e testes)

Projeto: TCC Bancada de Empuxo BRAVO / UNIVAP  
Data: 16/11/2026  
Versão: Interface Etapa 06 + USB 03 v0.1  
Estado: **IMPLEMENTADO, VALIDADO EM SOFTWARE, VALIDAÇÃO FÍSICA PENDENTE**.

## Referências e integridade

- Firmware: ESP32 V0.17.1 R1 (LittleFS interno, USB JSON v2), **inalterado**; ZIP SHA-256 `0c077d4e5c61982fb58cc73fb96214bb412a03a6369b5f125acaa7f404a4b3af`.
- Interface-base: USB 02 v0.1, a partir do ZIP anexado `(2)` SHA-256 `2d79b23809b957b975eb12d9162c416e971fff0948341fb5f4f610a4e18a35de`. Os módulos `.py` foram comparados também ao ZIP de entrega USB02 anterior e coincidem; a diferença dos ZIPs vem de reempacotamento/documentos adicionais. Não afirmar equivalência binária dos ZIPs.
- Checkpoint 09 aprova USB02 com ressalvas; esta nova USB03 **não** foi submetida a hardware real nesta rodada.

## Alterações efetuadas

- Arquivos de código existentes modificados: `comunicacao_usb.py`, `main.py`, `test_gui_usb02.py`.
- Criado `aquisicao_usb.py` com validação dos metadados (48/10/128/32/32 bytes UTF-8 e envelope <=512 bytes), coleta/deduplicação por `(ensaio_id, indice)`, e validação do fechamento.
- Criado `test_usb03.py` e `test_gui_usb03.py`. Mantidos `test_usb01.py`/`test_usb02.py` idênticos. Ajustado um teste da `test_gui_usb02.py` para a remoção do antigo início demonstrativo.
- `comunicacao_usb.py`: preservada thread serial + fila Tk, adicionados `INICIAR`, `FINALIZAR`, confirmação por evento original ou STATUS, amostras v2 espontâneas sem sessão, tratamento de timeout/reconexão/sessão.
- `main.py`: Iniciar/Parar enviam comandos reais; cronômetro usa `tempo_ms` do ESP e `duracao_ms` final; Canvas usa amostras USB, sem novos pacotes gráficos; botões bloqueados em estados não confirmados, indicação não calibrada e contagem USB distinta da gravação.
- Documentos e versão atualizados, diff e manifesto SHA-256 atuais incorporados à distribuição. Os manifestos USB01/USB02 permanecem apenas como documentos históricos, não descrevem os bytes alterados desta nova versão.

## Testes automatizados executados

| Bateria | Resultado |
| --- | --- |
| USB 01 existente | 11/11 aprovados |
| USB 02 existente (protocolo e perfis) | 16/16 aprovados |
| USB 03 nova (protocolo, modelo e falhas) | 13/13 aprovados |
| GUI USB 02, premissa de demonstração adaptada | 3/3 aprovados |
| GUI USB 03 nova | 3/3 aprovados |
| **Total** | **46/46 aprovados** |
| `python -m compileall -q .` | sem erros |

Ambiente: Python 3.13.5, Linux, `xvfb-run` para Tkinter; testes com UART simulada. Evidências textuais em `USB03_TESTES_EXECUTADOS.txt`. Não se verificou UART física, firmware recompilado ou testes metrológicos.

## Funcionamento e limites

- `INICIAR` com `aceito` fica PREPARANDO; só `AQUISICAO_INICIADA` ou STATUS com `aquisicao.ativa=true` altera a GUI para adquirindo.
- `FINALIZAR` pode produzir `ENSAIO_ENCERRADO` antes de sua própria resposta; a finalização depende do evento ligado ao ID do `INICIAR` e do fechamento confirmado (ou STATUS equivalente), não da simples aceitação de comando.
- Os índices e tempos originais são preservados na memória do Python; a visualização usa segundos e amostras deduplicadas. Nenhuma conversão adicional de calibração em Python.
- O protocolo não garante entregar todas as amostras espontâneas pela USB; o arquivo original continua no ESP32. Não há recuperação completa no PC nesta etapa.
- Se o cabo USB também alimenta o ESP32, a retirada desliga a placa: **não confundir teste de alimentação com independência de comunicação**. Operação autônoma com alimentação independente ainda requer teste físico apropriado.
- Valores com coeficiente provisório 1 contagem/kgf não são medições calibradas, apesar do campo `empuxo_kgf` do firmware.
- Ignição sem qualquer integração e fisicamente desabilitada; memória LittleFS não formatada/apagada. Sem exportação/histórico real, Flash SPI externa, receptor LoRa ou teste com motor.

## Aprovação e pendências

A USB 03 **não está aprovada fisicamente**. Recomenda-se executar o roteiro em `USB03_VALIDACAO.md` com célula de 20 kg e cargas benignas antes de criar checkpoint de aprovação e prosseguir à USB04. Conservar o ZIP USB02 aprovado em Git e registrar esta nova versão separadamente.
