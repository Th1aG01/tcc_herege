# RELATÓRIO TÉCNICO DE IMPLEMENTAÇÃO — USB 04 v0.1

**Projeto:** TCC Bancada de Medição de Empuxo BRAVO / UNIVAP  
**Data:** 17/11/2026  
**Firmware:** V0.17.1 R1, **sem alterações** (LittleFS interno, formato 3, JSON v2)  
**Interface de entrada:** Etapa 06 + USB 03 v0.1.1 (Checkpoint 10; SHA-256 `65e72596210b7c1a925a84d8cfe85a30e6bc1b3e7207c253dd23be84eae76034`)  
**Interface entregue:** Etapa 06 + USB 04 v0.1

## Objetivo e alcance

Permitir consulta real de espaço e catálogo LittleFS, leitura de metadados e **recuperação não destrutiva** de todos os slots disponíveis de um ensaio formato 3, independentemente das amostras recebidas ao vivo pela GUI. O fluxo não executa exclusões, formatações, alterações de calibração ou ignição. Os registros demonstrativos antigos continuam em subaba explicitamente separada.

## Análise e contrato preservado

Foram lidos `main.py`, `comunicacao_usb.py`, `aquisicao_usb.py`, `memoria.py`, `dados_memoria.py`, testes existentes, e no firmware real `PROTOCOLO_USB.md`, `FORMATO_E_RECUPERACAO.md`, `ComandosArmazenamento.h` e o `.ino`. Os comandos já existentes no firmware são `ESPACO`, `LISTAR_ENSAIOS`, `CONSULTAR_ENSAIO` e `LER_AMOSTRAS`, com **quatro entradas/amostras por página/bloco** e uma resposta `aceito` seguida do evento `LISTA_ENSAIOS` na listagem. O firmware permanece intocado.

## Modificações e separação de responsabilidades

1. `comunicacao_usb.py`: opera consultas no worker UART já existente (sem bloqueio da thread Tkinter), requisições com sessão/IDs crescentes e retransmissões **idênticas** em timeout. Em catalogação, correlaciona o evento terminal pelo ID original, pagina com `apos` e `catalogo_revisao` e admite um reinício de paginação diante de `CATALOGO_ALTERADO`. Não confunde `aceito` com página concluída. Bloqueia novas consultas quando aquisição local ativa/incerta, STATUS incompatível, LittleFS indisponível ou outra operação em andamento. Interrompe consultas parciais por timeout/perda de sessão/porta, sem concluir indevidamente.
2. `catalogo_usb.py` (novo): valida integralmente resumos, cursor/revisão/ordem, detalhes, `ensaio_id`, `bloco_id`, `inicio`, `limite`, `quantidade`, `proximo`, `fim`, `total_disponivel`, `indice`, `valida`, `erros`. Aceita amostras com `valida:false` como slots preservados, sem preencher valores inexistentes. Distingue arquivos não recuperáveis e incompletos. Exporta JSON integral (metadados e slots) e CSV com metadados por linha, sem recalibrar leituras do ESP32.
3. `memoria_usb.py` (novo): adiciona a consulta real em uma subaba de **Memória de testes**: espaço, catálogo, seleção, detalhes, progresso, tabela e exportação após recuperação completa. Protege responsividade limitando somente a prévia tabular para arquivos grandes; exporta todos os slots. Invalida o catálogo remoto ao reconectar; não armazena dados parciais como completos.
4. `main.py`: conecta os eventos do worker à nova subaba, preservando memória antiga como `Exemplos (demonstração)`; reforça bloqueios e desabilita **Iniciar motor (indisponível)**, que não envia comando.
5. `test_usb04.py` e `test_gui_usb04.py` (novos): testes do modelo, simulador UART e fluxo Tkinter, incluindo regressões específicas de segurança e integridade.
6. Documentação: `USB04_ALTERACOES.md`, `USB04_VALIDACAO.md`, `USB04_TESTES_EXECUTADOS.txt`, diff e manifesto SHA-256.

**Arquivos mantidos:** `memoria.py`, `dados_memoria.py`, `aquisicao_usb.py`, `calibracao.py`, `perfis_calibracao.py`, `grafico.py`, testes 01/02/03, demais módulos e firmware.

## Testes automatizados realmente executados

| Comando | Resultado |
|---|---|
| `python -m unittest -q test_usb01.py test_usb02.py test_usb03.py test_usb04.py` | **55/55 OK** |
| `xvfb-run -a python -m unittest -q test_gui_usb02.py test_gui_usb03.py test_gui_usb04.py` | **12/12 OK** |
| `python -m compileall -q .` | **Sem falhas sintáticas** |

**67/67 testes de software aprovados.** Ambiente: Python instalado no container Linux com porta serial simulada e Xvfb para Tkinter. Casos cobertos: paginação e revisão do catálogo; zero, um, múltiplos e não múltiplos de quatro, inclusive **297 slots simulados**; validação de `bloco_id`, duplicatas, lacunas, CRC informado pelo ESP, finalização, modo incompleto e legado, erro de listagem, falta de espaço lógico, bloqueio durante aquisição, perda de COM, timeout/retransmissão e reconexão. A GUI não enviou comandos de exclusão ou ignição nos testes.

## Evidências físicas prévias, sem extrapolação

Do Checkpoint 10: USB03 v0.1 mostrou ensaio benigno de aproximadamente **28,0 s**, com **297 amostras gravadas no ESP32** (contagem reportada) e **295 recebidas via USB** pela GUI. O sistema mostrou fechamento concluído. Esses dados são evidência da USB03, **não de uma recuperação feita pela USB04**. Não se dispõe de dump completo desses 297 registros nem de verificação CRC independente. Um novo ensaio real não foi executado nesta etapa.

**USB04 no hardware ESP32: PENDENTE.** Deve ser realizada a leitura física do catálogo e, se disponível, a recuperação do ID `778D1746CF2931CC-1` (conferir ID real na lista), com comparação 297 esperadas vs total recuperado e número de slots inválidos. O primeiro teste será exclusivamente leitura; nenhum registro será apagado.

## Limitações e pendências

- O firmware reporta CRC/identidade por bloco; a GUI não recalcula o CRC do arquivo bruto e não comprova integridade física independente.
- A consistência lógica dos blocos não substitui ensaios com Windows/COM real, latência sob carga ou validação metrológica. O coeficiente provisório `1 contagem/kgf` não representa força medida calibrada.
- Sem download resumível entre sessões e sem armazenamento de resultado incompleto; reiniciar recuperação é intencional para evitar declarar contagem integral falsa.
- Arquivos legado/não suportados permanecem listáveis, mas não têm leitura em blocos habilitada.
- CSV/JSON são arquivos criados no **computador**, não alteram nenhum `.ben` no LittleFS.
- Sem Excel, exclusões, receptor LoRa, ignição ou Flash SPI externa neste ciclo.

## Classificação final

- **USB04 — IMPLEMENTADA**: sim, código e interface entregues.
- **USB04 — VALIDADA EM SOFTWARE**: sim, 67 testes aprovados incluindo regressões.
- **USB04 — VALIDADA FISICAMENTE**: **não**, aguarda procedimento com ESP32 pelo operador.
- **Firmware V0.17.1 R1**: inalterado.

**Próximo marco recomendado:** validar o catálogo e a recuperação do ensaio real, registrar contagens e logs, só então solicitar aprovação da USB04 com eventuais ressalvas. Consulte `USB04_VALIDACAO.md` para o roteiro.
