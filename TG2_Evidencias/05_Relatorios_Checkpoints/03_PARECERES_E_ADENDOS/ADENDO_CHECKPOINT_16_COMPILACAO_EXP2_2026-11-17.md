# Adendo ao Checkpoint 16 — Verificação de compilação Arduino IDE da CAL 01B EXP2

**Projeto:** TCC — Bancada de Medição de Empuxo BRAVO/UNIVAP  
**Data:** 17/11/2026  
**Base:** Checkpoint 16 — CAL 01B EXP2 validada em software com ressalvas  
**Firmware oficial:** V0.17.1 R1 (inalterado)  
**Candidato:** V0.17.2-CAL01B-EXP2  
**Situação:** Compilação-alvo **aceita por evidência visual, com ressalvas**; gravação física **não autorizada**.

## Evidência recebida

Fonte: `CAL01B_EXP2_RELATORIO_COMPILACAO_IDE_2026-11-17(1).md`, com análise da captura do operador.

- Arduino IDE **2.3.10**; placa **DOIT ESP32 DEVKIT V1**.
- Código visível com `VERSAO_FIRMWARE = "0.17.2-CAL01B-EXP2"`.
- Programa: **397.176 bytes / 1.310.720 (30%)**.
- Variáveis globais: **63.252 bytes / 327.680 (19%)**.
- Memória informada como disponível: **264.428 bytes**.
- Sem erros de compilação visíveis; não há log integral/linha final de saída na evidência.
- Nenhum upload, leitura física HX711, teste de força ou integração Python real comprovado nesta etapa.

## Conexão com a validação existente

O Checkpoint 16 registra **141/141 regressões e 33/33 cenários específicos CAL 01B** aprovados em execução C++ nativa com ArduinoJson 7.4.3, além dos testes estáticos. Essa evidência não foi reproduzida por esta conferência de imagem. Os tamanhos de JSON testados em simulação nativa foram 1.369 bytes (STATUS durante coleta) e 712 bytes (terminal com 32 amostras) nos respectivos cenários, sem homologação física.

## Ressalvas e condições de liberação futura

1. Registrar a **versão do core ESP32**, o **esquema de partições**, as versões efetivamente resolvidas das bibliotecas e, preferencialmente, o **log final completo de compilação** da EXP2.
2. Antes de qualquer gravação, **inventariar e recuperar/exportar os ensaios LittleFS existentes**. CSV/JSON são cópias úteis dos dados expostos pelo protocolo, mas não equivalem automaticamente a uma imagem binária/restaurável da partição; avaliar backup binário quando a preservação integral do formato original for necessária.
3. Confirmar que não haverá `erase-all`, formatação ou troca de partições e manter cópia verificável da R1 para rollback. A simples opção de upload normalmente não é prova de preservação do filesystem.
4. Motor/ignição fisicamente desconectados; não utilizar a célula de 20 kg suspeita em medição; não executar novos ensaios nesta fase.
5. Solicitar **autorização separada** da coordenação para eventual upload e testes diagnósticos não destrutivos; compilação e testes em mocks não autorizam automaticamente operação em hardware.

## Parecer

**Aceita a compilação da EXP2 com ressalvas documentais.** Considera-se encerrada a etapa atual de validação *em software*, sem alteração do firmware oficial e **sem autorização de gravação**. A próxima ação é consolidar os metadados do ambiente e o plano de preservação/backup LittleFS, para decisão de teste controlado em hardware.
