# CHECKPOINT TCC 11 — USB 04 APROVADA COM RESSALVAS

**Projeto:** Bancada de Medição de Empuxo — BRAVO / UNIVAP  
**Data:** 17/11/2026  
**Situação:** Integração USB 04 v0.1 liberada como base para a próxima etapa de consolidação, com limites explícitos.

## 1. Linhas de referência

- **Firmware congelado:** ESP32 V0.17.1 R1, LittleFS interno, protocolo USB JSON v2, formato de ensaios 3. Não houve alteração no firmware nesta etapa.
- **Interface atual:** `Interface_Bancada_Etapa06_USB04_v01(1).zip`, SHA-256 `13174697ee8bc91f86b55a9c186bbdeca3c97e3e072861aa9f42066ce41f8cf9`.
- **Base anterior:** USB 03 v0.1.1 (Checkpoint 10).
- **Relatórios:** `RELATORIO_TECNICO_TCC_USB04_CATALOGO_RECUPERACAO_2026-11-17` em MD/DOCX e pacote de evidências enviado pelo operador.
- **CSV físico auditado:** `ensaio_778D1746CF2931CC-1.csv`, SHA-256 `57447a9c0771b913187cdadc27ba2e012c02bed78d80f979aea0fcbd5c301222`.

## 2. Escopo implementado

- `ESPACO`, `LISTAR_ENSAIOS`, `CONSULTAR_ENSAIO`, `LER_AMOSTRAS` integrados ao worker USB existente.
- Subaba real de LittleFS: espaço, catálogo, detalhes, recuperação por blocos de até quatro posições, progresso e exportação CSV/JSON.
- Camada `catalogo_usb.py` para validação de índices, blocos, estado e integridade reportada pelo firmware.
- A interface de exemplos demonstrativos segue identificada separadamente; botão de motor permanece indisponível.
- Sem comandos novos de apagamento, formatação ou alteração de arquivos de ensaio.

## 3. Verificação independente nesta coordenação

Ambiente de execução da coordenação: Python em contêiner Linux com interface simulada Xvfb, sem ESP32 conectado.

- `python -m unittest -q test_usb01.py test_usb02.py test_usb03.py test_usb04.py`: **55/55 aprovados**, executados nesta coordenação.
- `xvfb-run -a python -m unittest -q test_gui_usb02.py test_gui_usb03.py test_gui_usb04.py`: **12/12 aprovados**, executados nesta coordenação.
- `python -m compileall -q .`: **sem erros**.
- Integridade do ZIP: verificação de compactação **sem falha**; SHA-256 do ZIP coincide com o relatório.
- Manifesto `SHA256_ARQUIVOS_USB04.txt`: **51/51 entradas** conferidas contra os arquivos extraídos.
- CSV recuperado: **297 linhas**, `indice` de **1 a 297** sem lacuna/duplicação, todos `valida=true`; `tempo_ms` de **0 a 27964**, sem regressão; intervalo médio **94,47 ms**, mínimo **61 ms**, máximo **197 ms**. SHA-256 confere com o relatório.

## 4. Evidências físicas recebidas

- Catálogo de oito registros visível na GUI; espaço LittleFS consultado: 1.441.792 B total, 245.760 B usado, 1.196.032 B livre, reserva de 8.192 B.
- Ensaio `778D1746CF2931CC-1` concluído, formato 3, 297 slots, rodapé presente; exportação CSV real fornecida.
- Na USB 03 foram observadas 295 amostras na GUI e 297 gravadas no ESP32. Na USB 04 foram recuperados os 297 índices, demonstrando que os dois registros não observados ao vivo não faltaram ao arquivo persistido. **Causa da discrepância ao vivo não determinada.**

## 5. Limitações e cuidados

- As leituras usam **coeficiente provisório 1 contagem/kgf**: **não são medições de força metrologicamente calibradas**, mesmo que o campo exportado se chame `empuxo_kgf`.
- Validade/CRC são reportados pelo firmware e conferidos logicamente na interface; **não houve cálculo independente do CRC a partir de dump binário**.
- Exportação JSON está implementada e testada em software, porém não foi documentada execução física.
- Testes com arquivo incompleto/legado real, falha/reconexão durante recuperação, duração longa, pós-reset integral e corte de alimentação permanecem pendentes.
- Flash SPI externa e ignição fora do escopo; manter circuito de ignição fisicamente desconectado.
- Não autorizar motor, não apurar desempenho metrológico e não apagar ensaios automaticamente.

## 6. Decisão e prioridade

**DECISÃO DE COORDENAÇÃO: APROVAR A USB 04 COM RESSALVAS** e preservar a interface USB 04 v0.1 e o firmware ESP32 V0.17.1 R1 no Git.

**Prioridades recomendadas:**
1. Executar uma calibração física preliminar controlada com a célula de 20 kg e massas conhecidas, documentando incertezas e repetibilidade, antes de utilizar resultados quantitativos em kgf.
2. Fazer ensaio de ponta a ponta com a configuração calibrada: tara, iniciar, gráfico, finalizar, recuperar, exportar e comparar registros, sem motor/ignição.
3. Validar exportação JSON real e revisar a discrepância 295 vs. 297 no streaming apenas se recorrente ou necessária para requisitos de tempo real; manter LittleFS como registro autoritativo.
4. Se necessário para o escopo do TCC, implementar exportação XLSX/Excel com gráfico **a partir dos registros recuperados**, sem reescrever fluxos de aquisição e recuperação. Separar essa melhoria em etapa própria.
5. Atualizar TG2 apenas com resultados comprovados; não afirmar calibração metrológica ou ensaio com motor.

**Próximo trabalho de código sugerido:** USB 05 — consolidação de exportações e apresentação de resultados, somente após confirmar quais funcionalidades faltam na interface existente. Preferir Chat normal; novo chat se o contexto atual estiver extenso.

## 7. Nenhum código foi modificado neste checkpoint

Verificações e documentos de coordenação apenas. O firmware e o ZIP recebido da interface permanecem intactos.
