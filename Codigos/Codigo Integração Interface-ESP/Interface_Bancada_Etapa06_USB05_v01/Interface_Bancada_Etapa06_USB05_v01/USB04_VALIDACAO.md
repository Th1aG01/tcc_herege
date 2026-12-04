# USB 04 — Roteiro de validação física (somente leitura)

**Versão:** Interface Etapa 06 + USB 04 v0.1 (17/11/2026). **Firmware de referência:** V0.17.1 R1, sem modificação.
**Estado:** implementada e validada em software; **pendente de validação física específica USB 04**.

## Preparação

1. Utilize o ESP32 de bancada com LittleFS contendo ensaios anteriores. **Motor e circuito de ignição devem estar fisicamente desconectados.** Não realize qualquer ensaio com motor.
2. Faça backup da versão USB 03 v0.1.1. Extraia a USB 04 em pasta nova. Não substitua nem exclua arquivos `.ben` do ESP32.
3. No Windows, com Python instalado, execute `py -m pip install -r requirements-usb04.txt` e, em seguida, `INICIAR.bat` (ou `py main.py`). Feche o Monitor Serial da IDE Arduino.
4. Conecte a COM utilizada pelo ESP32 (antes era COM3; confirme na sua máquina). Aguarde IDENTIFICAR e STATUS.

## Teste USB04-01 — Espaço e catálogo

1. Abra **Memória de testes** → **ESP32 · LittleFS real**.
2. Clique **Consultar espaço**. Registre total, usado, livre e reserva (em bytes). O backend deve informar `LittleFS_interno`.
3. Clique **Atualizar catálogo**; aguarde o fim. A lista deve mostrar *todos* os ensaios presentes, sem desaparecerem os concluídos, incompletos ou legados. Registre revisão e total.
4. Se houver mais de quatro arquivos, confira que todas as páginas foram carregadas. Não desconecte durante este primeiro teste.
5. Abra a subaba **Exemplos (demonstração)** e confirme que ela está separada do catálogo real; suas opções de exclusão nunca enviam exclusão ao firmware.

## Teste USB04-02 — Recuperação do ensaio de 297 slots (se ainda presente)

1. Localize o ensaio identificado anteriormente na GUI como `778D1746CF2931CC-1` (a identidade deve ser **conferida na lista**, não presumida). Se não existir, selecione outro ensaio concluído e anote a contagem real.
2. Selecione o ensaio e clique **Ver detalhes**. Anote `condicao`, `amostras_disponiveis`, `fechamento_confirmado`, `coeficiente`, `motivo` e metadados.
3. Clique **Recuperar amostras**, sem executar nova aquisição. A interface buscará blocos de até **quatro** registros, informará o progresso e não alterará o arquivo.
4. Registre: quantidade de slots esperados, slots recuperados, inválidos por CRC e resultado. Para o ensaio da USB 03, espera-se **297 slots**, conforme a captura anterior; isso é uma expectativa **a ser confirmada** e não um resultado de USB 04.
5. Exporte **JSON** e **CSV** com nomes distintos. Compare índices, o número de slots e se o JSON contém metadados e todos os registros. Se todos os 297 slots estiverem válidos, a diferença de duas amostras ao vivo (295 na GUI anterior) foi apenas na recepção ao vivo, não na quantidade armazenada. **Ainda assim, sem dump independente e verificação própria de CRC, não declarar integridade física comprovada além da validação informada pelo firmware.**
6. Consulte o catálogo novamente: o ensaio deve permanecer no ESP32.

## Teste USB04-03 — Arquivo incompleto/legado (se disponível)

1. Abra detalhes de um arquivo `incompleto` e veja se a leitura é suportada. Se for, recupere os slots sem declarar conclusão normal.
2. Para `legado`, `nao_suportado`, `indisponivel` ou `em_andamento`, o botão **Recuperar amostras** deve permanecer bloqueado quando identificado na lista; o arquivo deve continuar listado e preservado.
3. Nenhuma ação de excluir ou formatar deve existir na subaba real. **Não crie artificialmente um arquivo incompleto por corte de energia neste teste.**

## Teste USB04-04 — Robustez (opcional, sem aquisição)

1. Durante uma recuperação grande, remova o cabo USB; verifique erro, congelamento evitado e indicação de resultado parcial descartado.
2. Reconecte, aguarde nova identificação/sessão e **atualize o catálogo**. Não reutilize a lista de sessão anterior.
3. A perda de conexão **não deve apagar ou encerrar arquivos do ESP32**. Após recuperar novamente, compare as contagens.

## Evidências a salvar

Captura de **ESPACO**, **lista completa** com condição de arquivos, **detalhes**, **recuperação com contagem/erros**, **dados exportados**, mensagem de falha/reconexão (caso testada), e log do programa. Registrar data, versão, hash do ZIP e ID do ensaio. Não encaminhar resultados de mocks como se fossem medições físicas.

## Limitações

- A leitura valida no Python a estrutura JSON, bloco e índices; **CRC de amostras é verificado/reportado pelo firmware**, não recalculado de um dump binário.
- Coeficiente provisório `1 contagem/kgf` não equivale a calibração metrológica; valores históricos mantêm a unidade declarada pelo ESP32, mas não comprovam força real.
- Recuperação parcial após queda de USB deve ser refeita; a aplicação **não grava automaticamente** registros parciais no computador.
- CSV e JSON são exportados apenas **após recuperação completa** de todos os slots, incluindo slots inválidos marcados sem força/tempo.
- Arquivos originais são preservados; a interface não possui comandos de exclusão USB 04.
