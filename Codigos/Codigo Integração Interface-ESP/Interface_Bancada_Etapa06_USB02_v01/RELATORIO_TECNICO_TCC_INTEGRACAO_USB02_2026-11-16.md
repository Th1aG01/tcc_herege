# RELATÓRIO TÉCNICO — INTEGRAÇÃO ESP32 ↔ PYTHON — USB 02

**Identificação:** RT-TCC-USB02-2026-11-16 · **Revisão:** 1.0  
**Projeto:** Bancada de Medição de Empuxo — BRAVO / UNIVAP  
**Data:** 16/11/2026  
**Situação:** **APROVADA COM RESSALVAS** nos cenários documentados; não constitui homologação metrológica.

## 1. Objetivo e limites

Registrar as alterações e os resultados verificáveis da Etapa USB 02 — Calibração e Tara, construída sobre a interface Python Etapa 06 + USB 01 v0.1 e o firmware ESP32 V0.17.1 R1. O objetivo foi controlar `CONFIGURAR_CALIBRACAO`, `CONSULTAR_CALIBRACAO` e `TARA`, reconciliando o estado operacional com `STATUS`, sem bloquear o Tkinter nem alterar o protocolo do ESP32.

Não houve integração de aquisição real, gráficos, recuperação/exclusão de ensaios, exportações, LoRa receptor ou ignição. O armazenamento autônomo em LittleFS e o firmware de referência foram preservados. Nos testes, manter motor e circuito de ignição fisicamente desconectados.

## 2. Linha-base e rastreabilidade

| Referência | Identificação | SHA-256 do ZIP |
|---|---|---|
| Firmware congelado | `Bancada_Empuxo_V0_17_R1_Correcao_Fechamento_LittleFS(3).zip` | `0c077d4e5c61982fb58cc73fb96214bb412a03a6369b5f125acaa7f404a4b3af` |
| Interface anterior | `Interface_Bancada_Etapa06_USB01_v01.zip` | `1178cc069aab2cfdf1dda0a34adb7ea6ca39cb48d359a229f195c3183dfb34c1` |
| Interface USB 02 entregue | `Interface_Bancada_Etapa06_USB02_v01.zip` | `0ced9935e52f91c00e3f9f42b21e35c03159b72395a2a2d0ca4f3b5c5bfc45c8` |

Hashes recalculados dos três arquivos disponíveis para este relatório. A interface USB 02 foi comparada arquivo a arquivo com a USB 01. Não houve exclusão de arquivos anteriores.

**Contrato USB preservado:** 115200 baud, 8N1, protocolo JSON v2 com LF, sessão identificada por `IDENTIFICAR` e IDs de pedido crescentes. Coeficiente em **contagens/kgf**, finito e não nulo. A tara usa dez leituras do HX711, sendo uma operação assíncrona; `aceito` não significa concluída.

## 3. Modificações executadas

| Arquivo | Natureza | Alterações identificadas |
|---|---|---|
| `comunicacao_usb.py` | Modificado | Adição de `CONFIGURAR_CALIBRACAO`, `CONSULTAR_CALIBRACAO` e `TARA` ao worker USB; uma operação por vez; IDs, sessão, timeouts, retransmissão de mesmo envelope, eventos terminais e reconciliação por `STATUS`. |
| `main.py` | Modificado | Painel USB 02, comandos e confirmações explícitas, atualização de estados reais, restrições operacionais, tratamento de resultados e erros; botão de tara conectado ao ESP32. |
| `calibracao.py` | Modificado | Rótulos e orientação para coeficiente em contagens/kgf; carregamento de perfil continua local. |
| `perfis_calibracao.py` | Modificado | Parser estrito também na leitura de perfis locais, com rejeição de chaves JSON duplicadas e valores não finitos, sem reescrever o arquivo inválido. |
| `test_usb02.py` | Criado | 16 testes adicionais do protocolo, estados, falhas e perfis. |
| `test_gui_usb02.py` | Criado | 3 testes do Tkinter e worker com COM simulada. |
| `USB02_ALTERACOES.md`, `USB02_VALIDACAO.md`, `USB02_DIFF_CODIGO.patch`, `SHA256_ARQUIVOS_USB02.txt`, `requirements-usb02.txt` | Criados | Histórico das modificações, roteiro físico, diff e dependência/manifesto. |
| `LEIA_ME.md`, `VERSAO.txt` | Atualizados | Instalação, operação e identificação da versão. |

Os arquivos USB 01, entre eles `test_usb01.py`, foram preservados. O firmware não foi recompilado nem modificado neste relatório.

### 3.1. Sequência operacional implementada

1. A GUI lê e seleciona um perfil local sem enviá-lo automaticamente ao ESP32.
2. A aplicação exige confirmação antes de transmitir o coeficiente por `CONFIGURAR_CALIBRACAO`, que invalida a tara anterior.
3. As respostas do firmware e o `STATUS` posterior alimentam as informações exibidas; nenhum sucesso é inferido apenas do clique.
4. O botão `Tara / zerar leitura` exige confirmação de célula sem carga. Após `TARA`, a camada serial aguarda o evento terminal esperado e reconcilia com `STATUS`.
5. Erros de sessão, porta e timeout interrompem a operação pendente sem reenviar automaticamente uma configuração em nova sessão.
6. A GUI bloqueia operações inadequadas durante processamento pendente, sensor indisponível e estados não permitidos.

## 4. Testes de software — reexecutados para este relatório

**Ambiente:** Linux, Python 3.13.5, porta serial simulada e Xvfb para interface gráfica. Os testes abaixo foram executados novamente sobre a entrega USB 02.

| Comando / conjunto | Resultado |
|---|---|
| `python -m unittest -q test_usb01.py test_usb02.py` | 27 testes executados; 27 aprovados (2,336 s) |
| `xvfb-run -a python -m unittest -q test_gui_usb02.py` | 3 testes executados; 3 aprovados (1,225 s) |
| `python -m compileall -q .` | Sem erros de sintaxe |
| **Total automatizado** | **30/30 aprovados** |

Os 16 testes USB 02 abrangem configuração e consulta, invalidação de tara, aceitação sem conclusão prematura, conclusão/falha de tara, erro HX711, rejeições, coeficientes inválidos, bloqueios, timeouts, retransmissão de mesmo ID, desconexão, sessão inválida e leitura segura de perfis com JSON ambíguo. Os 3 testes da GUI cobrem configuração/tara/consulta, perda da COM durante tara e bloqueios em ensaio demonstrativo. Os 11 testes USB 01 continuam aprovados.

**Limitação:** são testes controlados com mocks; não medem a latência, taxa ou confiabilidade prolongada da COM real, nem substituem os ensaios físicos com HX711.

## 5. Validação física — capturas e relato do operador

**Ambiente observado:** aplicativo Etapa 06 / USB 02, ESP32 identificado como `ESP32-C84F57F924F0`, firmware `0.17.1`, porta `COM3`, célula de carga de testes de 20 kg. Coeficiente aplicado: `1 contagem/kgf`, deliberadamente provisório e sem validade metrológica. As capturas são de 16/11/2026; não foram anexados logs JSON brutos da serial.

| Procedimento | Evidência disponível | Avaliação |
|---|---|---|
| Conectar / consultar estado inicial | COM3 conectada, sessão exibida, `OCIOSO`, sensor responde, coeficiente padrão `1`, calibração não configurada | Confirmado por captura |
| Criar/carregar perfil de teste | Tela de cadastro e diálogo posterior citando `TESTE_USB02_PROVISORIO`, coeficiente `1` | Confirmado por captura; seleção local não transmite por si só |
| Aplicar coeficiente | Diálogo de confirmação e feedback `CONFIGURAR_CALIBRACAO confirmado ... estado atualizado por STATUS`; calibração `recebida`, tara `pendente` | Aprovado, estado posterior visível |
| Solicitar tara sem carga | Diálogo pergunta se a célula está sem carga e informa dez leituras HX711 | Confirmado por captura |
| Conclusão da tara | Após a operação, `STATUS` mostra `Tara: pronta`, `Calibração: pronta`, `Pronto operacionalmente: sim` | Aprovado pelo estado final; evento serial bruto não capturado |
| Desconectar/reconectar | Sessão muda de `6731072B1575B20C` para `D5F808C0D7D3515E`; nova tela mostra calibração `não configurada`/`não pronta`, estado `OCIOSO`, tara `pronta` e prontidão `não` | Aprovado, sincronização de estado após reconexão |

A sessão diferente é consistente com reinicialização do ESP32, mas as imagens não permitem provar isoladamente a causa da troca. O estado `Tara: pronta` após a reconexão também **não prova persistência da tara anterior**: pode decorrer da rotina de inicialização. A interface deixou de tratar o coeficiente anterior como configurado.

### 5.1. Ressalvas e pendências

- **R-01 — Evento terminal da tara:** o `STATUS` posterior confirma tara pronta, mas o JSON bruto de `TARA_CONCLUIDA` com ID do pedido não foi capturado. O tratamento do evento possui testes automatizados.
- **R-02 — Falhas físicas não testadas:** não há evidência física específica de timeout, `TARA_FALHOU`, sessão inválida durante operação ou remoção do USB durante as dez leituras; os cenários correspondentes foram cobertos por simulação.
- **R-03 — Calibração não metrológica:** coeficiente `1` é provisório; `pronta_para_uso`/`Calibração: pronta` significam prontidão de software, **não precisão de força em kgf**.
- **R-04 — Alcance da reconexão:** as capturas comprovam novo identificador de sessão e estado atualizado; não documentam todas as transições internas da porta Windows.
- **R-05 — USB 01:** aviso isolado `Tipo de mensagem USB desconhecido` permanece registrado como ocorrência anterior, sem evidência de reincidência nesta etapa; não alterar protocolo por suposição.

## 6. Conclusão e recomendação

A **USB 02 está IMPLEMENTADA, VALIDADA EM SOFTWARE e VALIDADA FISICAMENTE nos fluxos básicos demonstrados**, podendo ser classificada como **APROVADA COM RESSALVAS** para continuidade. A conclusão restringe-se aos comandos de configuração, consulta e tara, à leitura do estado e à reconexão. Não representa calibração metrológica, homologação da bancada ou validação da aquisição real.

Recomenda-se versionar e congelar o ZIP USB 02 v0.1 e este relatório no Git; preservar o firmware V0.17.1 R1; manter pendentes os testes físicos de falha e a calibração com cargas de referência; e iniciar a **USB 03 — Aquisição real** somente em nova etapa isolada, com motor e ignição fisicamente desconectados.

## 7. Referências e evidências

- `CHECKPOINT_TCC_08_INTEGRACAO_USB01_APROVADA_2026-11-16(1).md`.
- `PROMPT_CHAT_USB02_CALIBRACAO_TARA_2026-11-16(1).md`.
- `PROTOCOLO_USB.md`, incluído no ZIP do firmware V0.17.1 R1.
- Arquivos Python, testes e `USB02_DIFF_CODIGO.patch` do pacote USB 02 v0.1.
- Capturas fornecidas em 16/11/2026: `image(20261116-232939).png` (configuração), `image(20261116-233110).png` (confirmação da tara), `image(20261116-233204).png` (estado final), `image(20261116-233601).png` (reconexão). As quatro estão reproduzidas no DOCX.

**Registro:** nenhuma medição experimental válida de empuxo foi apresentada ou produzida para este relatório.
