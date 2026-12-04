# USB 03 — Verificação em software e roteiro físico

**Projeto:** BRAVO / UNIVAP — bancada de empuxo.  
**Interface:** Etapa 06 + USB 03 v0.1. **Firmware:** ESP32 V0.17.1 R1, LittleFS interno.  
**Status desta entrega:** IMPLEMENTADO / VALIDADO EM SOFTWARE; **NÃO VALIDADO FISICAMENTE NESTA ETAPA**.

## Execução no Windows (Python 3.10+)

1. Descompacte o ZIP em uma nova pasta, sem sobrescrever a USB 02 aprovada. Abra a pasta `Interface_Bancada_Etapa06_USB03_v01`.
2. Instale dependência `py -3 -m pip install -r requirements-usb03.txt` (somente `pyserial`).
3. Execute `INICIAR.bat` ou `py -3 main.py`.
4. Feche o Monitor Serial/Arduino IDE antes de usar a COM. Conecte o ESP32 e selecione a porta da bancada. A aplicação consulta `IDENTIFICAR` e `STATUS`.
5. **Mantenha circuito de ignição fisicamente desligado/desconectado, sem motor, combustíveis ou carga perigosa.** Utilize somente célula de 20 kg com pequenas cargas benignas de bancada. Não inicie ensaio com coeficiente provisório para produzir medidas quantitativas.

## Testes de software (executados nesta entrega)

Dentro da pasta do Python:

```powershell
py -3 -m unittest -v test_usb01.py test_usb02.py test_usb03.py
py -3 -m unittest -v test_gui_usb02.py test_gui_usb03.py
py -3 -m compileall -q .
```

`test_gui_usb02.py` e `test_gui_usb03.py` exigem tela gráfica; sob Linux os testes foram executados com `xvfb-run -a`.

| Bloco | Resultado observado |
| --- | --- |
| Regressão USB 01 | 11/11 testes aprovados |
| Regressão USB 02 de protocolo/perfis | 16/16 testes aprovados |
| Testes USB 03 de protocolo/modelo | 13/13 testes aprovados |
| Regressão da GUI USB 02 | 3/3 testes aprovados (um teste ajustado devido à remoção do início demonstrativo) |
| Novos testes GUI USB 03 | 3/3 testes aprovados |
| Total | **46/46 testes aprovados** |
| Compilação de sintaxe Python | `compileall` sem erros |

*Os testes são mocks de UART e Tkinter/Xvfb. Não demonstram taxa efetiva, tempo de resposta do hardware, calibração metrológica, gravabilidade física de LittleFS ou robustez da porta COM no Windows.*

## Roteiro físico para o operador (PENDENTE)

- [ ] **01. Preservação:** faça cópia da USB02, mantenha firmware V0.17.1 R1 e ignição desconectada. Verifique, se possível, que nenhum arquivo de ensaio anterior sumiu.
- [ ] **02. Identificação:** conecte COM e confirme dispositivo, sessão, firmware, sensor, LittleFS pronto, STATUS.
- [ ] **03. Pré-requisitos:** configure um perfil conhecido da célula de 20 kg, aplique o coeficiente e realize TARA sem carga (somente se a calibração tiver sido validada por método apropriado para qualquer resultado quantitativo). Verifique `pronta_para_uso` do firmware. Se usar coeficiente provisório, registre explicitamente como **ensaio funcional não calibrado**.
- [ ] **04. Metadados:** preencha nome/data/observações; confira identificação da célula/perfil e limites UTF-8. Clique **Iniciar teste** uma vez; a tela deve indicar PREPARANDO e **não** iniciar tempo/curva antes da confirmação.
- [ ] **05. Primeira amostra:** confirme `AQUISICAO_INICIADA`/STATUS ativo, LED verde (quando instalado) e novo ID; aplique carga leve e segura, observe curva em tempo real e `tempo_ms` convertido para segundos só na exibição.
- [ ] **06. Encerramento:** clique **Parar teste** uma vez, aguarde `ENSAIO_ENCERRADO`, `resultado: CONCLUIDO`, `fechamento_confirmado: true`, contagem/duração. Registre valores `amostras` locais e USB. **Não confunda diferença como arquivo incompleto** sem consulta específica.
- [ ] **07. Sequência:** execute outro ensaio benigno; confira IDs diferentes e que nenhum ensaio anterior foi apagado.
- [ ] **08. Falha de COM:** durante aquisição benigna, desconecte **somente o USB**, mantendo ESP32 alimentado por fonte independente e segura, se existir. Caso o USB também forneça energia, o teste passa a ser um reset e não demonstra autonomia frente à perda de comunicação. Reintroduza a COM e consulte STATUS; verifique se está ativo, concluído ou incompleto; **nunca afirme que o PC parou o ESP32**. Não provocar cortes de energia sem protocolo próprio.
- [ ] **09. Proteção:** não pressionar botão de ignição; não enviar comandos de exclusão; conferir que registros LittleFS originais permanecem.
- [ ] **10. Logs e evidências:** guardar imagens, JSON de STATUS/ENSAIO_ENCERRADO (sem dados pessoais), firmware, configuração, quantidade de amostras e relatos. Anotar qualquer exceção, tempo de espera, divergência, descarte USB.

## Critérios de aceitação física da USB 03

Conexão/estado → calibração/tara → `INICIAR` aceito → `AQUISICAO_INICIADA`/STATUS ativo → amostras reais desenhadas sem duplicação → `FINALIZAR` → fechamento efetivamente confirmado → GUI responsiva; sem apagamentos de registros ou dependência do computador para a escrita do ESP32. Não contabilizar todos os índices via USB como prova de recuperação integral.

## Escopo fora desta etapa

Histórico persistente e recuperação de ensaios por blocos, CSV/Excel, apagar registros, receptor LoRa, migração Flash SPI externa, ignição, validação de célula M&C HZ 2 t, ensaio com motor, análise metrológica e testes de carga prolongada.
