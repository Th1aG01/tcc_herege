# CHECKPOINT TCC 12 — USB 05 v0.1.2 VALIDADA EM SOFTWARE

**Projeto:** Bancada de Medição de Empuxo — BRAVO / UNIVAP  
**Data:** 17/11/2026  
**Situação:** APROVADA COM RESSALVAS para consolidação e início da auditoria USB 06; aceite operacional da revisão v0.1.2 no Windows ainda pendente.

## 1. Linha-base congelada

- **Firmware:** ESP32 V0.17.1 R1; armazenamento LittleFS interno; protocolo USB JSON v2; arquivo de ensaio formato 3. **Não modificado** nesta etapa, conforme registro e composição do pacote entregue.
- **Interface aprovada em software:** `Interface_Bancada_Etapa06_USB05_v012(1).zip`.
- **SHA-256 do ZIP conferido nesta revisão:** `7e4f397d18c5f2f1ef4f25471fd1b5ab97a5a8340a8892e1cc5af32fb18fe758`.
- **Referência anterior:** Checkpoint 11 / USB 04 v0.1, aprovado com ressalvas.
- **Relatório recebido:** `RELATORIO_TECNICO_CONSOLIDADO_USB05_v012_2026-11-17(1).docx`.

## 2. Alterações da USB 05 descritas e verificadas

1. **v0.1:** exportação local Excel `.xlsx` com informações de ensaio, amostras e gráfico XY editável; preservação de CSV/JSON e dos registros recuperados.
2. **v0.1.1:** ajustes de legibilidade do arquivo Excel e correção estrutural do gráfico: eixo X inferior, eixo Y esquerdo e cache numérico dos pontos.
3. **v0.1.2:** navegação da memória real LittleFS em páginas distintas de **Catálogo**, **Amostras** e **Detalhes e espaço**, busca local, rolagens, preservação da seleção e exportação integral mesmo quando há prévia limitada na GUI.

Os novos recursos ficam no **Python**, principalmente `exportacao_excel.py`, `memoria_usb.py`, com alterações pontuais de integração em `main.py`. O botão de motor permanece indisponível; não há novo comando de apagamento ou formatação.

## 3. Verificação independente nesta revisão de coordenação

Executada sobre a extração do ZIP recebido no ambiente Linux, sem placa ESP32:

| Verificação | Resultado |
|---|---|
| `python -m unittest -q test_usb01.py test_usb02.py test_usb03.py test_usb04.py test_usb05.py test_usb05_grafico.py` | **66/66 aprovados** |
| `xvfb-run -a python -m unittest -q test_gui_usb02.py test_gui_usb03.py test_gui_usb04.py test_gui_usb05.py test_gui_usb05_layout.py` | **19/19 aprovados** |
| **Total automatizado** | **85/85 aprovados** |
| `python -m compileall -q .` | **Sem erros** |
| Teste de integridade do ZIP | **Sem corrupção** |
| Manifesto `SHA256_ARQUIVOS_USB05_2.txt` | **69/69 correspondências** |
| Hash SHA-256 do ZIP | **Igual ao informado no relatório** |

### CSV e Excel históricos fornecidos

- CSV: `ensaio_778D1746CF2931CC-1(3).csv` — SHA-256 `57447a9c0771b913187cdadc27ba2e012c02bed78d80f979aea0fcbd5c301222`.
- XLSX: `ensaio_778D1746CF2931CC-1(2).xlsx` — SHA-256 `f8131ac9a38a1412e598cafd5c79b721f2a664bf5edbea3d76ed35f177b0cf42`.
- **297/297** registros do XLSX coincidem com o CSV em índice, validade, tempo e leitura; índices contínuos de 1 a 297; tempos de 0 a 27.964 ms.
- O XLSX tem as três planilhas esperadas e gráfico com eixos posicionados X inferior/Y esquerdo, 297 pontos em cada cache X/Y; isto verifica a **estrutura**, não a aparência visual em Microsoft Excel.
- **Atenção:** o XLSX fornecido identifica **USB 05 v0.1.1**, não uma exportação operacional executada na GUI v0.1.2.

## 4. Estado de validação

- **IMPLEMENTADO:** Excel, correções do gráfico, layout navegável LittleFS, preservação CSV/JSON e código de proteção dos registros.
- **VALIDADO EM SOFTWARE:** regressões 85/85, integridade do pacote, estrutura XLSX, comparação de dados e testes de interface simulada.
- **VALIDADO FISICAMENTE nesta USB 05:** **não**; não foram realizados novos testes físicos. Evidências de USB 04 permanecem válidas apenas para seu próprio escopo.
- **PENDENTE:** teste rápido da interface v0.1.2 no Windows, com ESP32 ligado **somente para consultas e recuperação**, e visualização do gráfico no Microsoft Excel.

## 5. Teste mínimo de aceite no Windows (sem novo ensaio)

1. Executar o `main.py` da USB 05 v0.1.2 e confirmar o título/versão.
2. Na aba **Memória de testes → ESP32 · LittleFS real**, confirmar Catálogo, Amostras e Detalhes/espaço, pesquisa local, seleção e navegação em resolução usual do notebook.
3. Recuperar, **sem excluir ou sobrescrever a memória do ESP32**, o ensaio `778D1746CF2931CC-1`; confirmar 297 registros.
4. Exportar novo XLSX na v0.1.2, abri-lo no Excel Windows e inspecionar o gráfico e a sinalização de **leituras não calibradas**. Guardar uma captura e o arquivo para rastreabilidade.
5. Não iniciar novo ensaio, nem conectar motor/ignição; a célula de 20 kg sob suspeita de falha não deve ser usada para obter medições.

## 6. Riscos e pendências remanescentes

- Célula de carga de 20 kg possivelmente com defeito; calibração com cargas conhecidas **adiada**, sem validade metrológica das leituras históricas (`coeficiente=1 contagem/kgf`).
- Validação em Microsoft Excel Windows, funcionamento real do novo layout e tratamento de falhas físicas de USB/recuperação ainda não documentados nesta revisão.
- LoRa ponta a ponta, célula definitiva de 2000 kgf, sistema de ignição, Flash externa, PCB e alimentação independente estão fora do escopo desta etapa e **não** podem ser declarados concluídos.
- Proposta de assistente de calibração semiautomática registrada como **melhoria futura**, não parte das USB 05/06.

## 7. Decisão de coordenação e continuidade

**APROVAR USB 05 v0.1.2 COM RESSALVAS, LIMITADA À VALIDAÇÃO DE SOFTWARE.** Preservar o ZIP como nova linha-base. O aceite Windows descrito na seção 5 deve ser anexado ao histórico antes do congelamento final.

**Próximo passo autorizado:** USB 06 — Auditoria de consolidação final: inventariar controles reais/demonstrativos, revisar regressões e segurança operacional, corrigir somente defeitos efetivos, preparar linha-base/documentação TG2. Não modificar firmware, não ampliar escopo automaticamente e não iniciar sistema de ignição.

**Regra de aprovação final:** não declarar bancada calibrada, homologada, ou apta a ensaio de motor sem ensaios físicos e segurança apropriados.
